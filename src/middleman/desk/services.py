from __future__ import annotations

import hashlib
import hmac
import json
import logging
import secrets
import threading
import time
from dataclasses import dataclass

from middleman.adapters.factory import AdapterBundle
from middleman.config import Config
from middleman.domain.conditions import MODES
from middleman.security.signatures import invite_hash, verify_body
from middleman.security.tickets import make_ticket

from .bundle import room_files
from .repository import Repository, RoomRow

EXPIRY_SECONDS = 30 * 60
CREATE_LIMIT = 5
CREATE_WINDOW_SECONDS = 60
VALID_OUTCOMES = frozenset({'overlap', 'no_overlap', 'mutual', 'not_this_time'})
DESTROY_CONFIRM_TIMEOUT_SECONDS = 30
DESTROY_CONFIRM_POLL_SECONDS = 1
_log = logging.getLogger(__name__)


class ServiceError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


@dataclass
class CreatedRoom:
    id: str
    sprite_url: str
    status: str
    invite: str


class DeskService:
    def __init__(self, config: Config, adapters: AdapterBundle, repo: Repository) -> None:
        self.config = config
        self.adapters = adapters
        self.repo = repo
        self.invites: dict[tuple[str, str], str] = {}
        self._receipt_lock = threading.Lock()
        self._create_lock = threading.Lock()
        self._create_events: dict[str, list[float]] = {}
        self._destroy_locks_guard = threading.Lock()
        self._destroy_locks: dict[str, threading.Lock] = {}
        self._sweeper_stop = threading.Event()
        self._sweeper_thread: threading.Thread | None = None

    def _destroy_lock_for(self, room_id: str) -> threading.Lock:
        with self._destroy_locks_guard:
            lock = self._destroy_locks.get(room_id)
            if lock is None:
                lock = threading.Lock()
                self._destroy_locks[room_id] = lock
            return lock

    def _prune_invites(self, room_id: str) -> None:
        for key in tuple(self.invites):
            if key[0] == room_id:
                self.invites.pop(key, None)

    def start_sweeper(self, interval_seconds: float = 30.0) -> None:
        if self._sweeper_thread is not None and self._sweeper_thread.is_alive():
            return
        self._sweeper_stop.clear()

        def _run() -> None:
            while not self._sweeper_stop.wait(interval_seconds):
                try:
                    self.sweep()
                except Exception:
                    _log.warning('background sweep failed')

        self._sweeper_thread = threading.Thread(target=_run, daemon=True)
        self._sweeper_thread.start()

    def stop_sweeper(self) -> None:
        self._sweeper_stop.set()

    def _key(self, row: RoomRow) -> bytes:
        return bytes.fromhex(row.room_key)

    def _role_for(self, row: RoomRow, user: str) -> str | None:
        roles = MODES[row.mode].roles  # type: ignore[index]
        b_role = roles[1] if row.a_role == roles[0] else roles[0]
        if user == row.a_user:
            return row.a_role
        if row.b_user is not None and user == row.b_user:
            return b_role
        return None

    def _invite_url(self, row: RoomRow, invite: str) -> str:
        return f'{self.config.desk_url}/r/{row.id}?i={invite}'

    def create_room(self, mode: str, role: str, user: str) -> CreatedRoom:
        self._reserve_create_attempt(user)
        if mode not in MODES:
            raise ServiceError(400, 'Unknown mode')
        spec = MODES[mode]
        if role not in spec.roles:
            raise ServiceError(400, 'Unknown role')
        b_role = spec.roles[1] if role == spec.roles[0] else spec.roles[0]

        now = int(time.time())
        room_id = secrets.token_hex(8)
        sprite_name = f'mm-room-{room_id}'
        invite = secrets.token_hex(16)
        room_key = secrets.token_bytes(32)
        row = RoomRow(
            id=room_id,
            sprite_name=sprite_name,
            sprite_url='',
            mode=mode,
            a_role=role,
            a_user=user,
            b_user=None,
            invite_hash=invite_hash(invite),
            room_key=room_key.hex(),
            status='creating',
            outcome=None,
            box_file_id=None,
            created_at=now,
            expires_at=now + EXPIRY_SECONDS,
            destroyed_at=None,
        )
        reservation = self.repo.reserve_room(row)
        if reservation == 'active_user':
            raise ServiceError(409, 'You already have an active room. Cancel it first.')
        if reservation == 'capacity':
            raise ServiceError(429, 'Both rooms are busy. Try again soon.')
        try:
            url = self.adapters.sprites.create_room(sprite_name)
            self._write_room_files(sprite_name, room_id, room_key.hex(), mode, role, b_role)
            env = {
                'ROOM_ID': room_id,
                'ROOM_KEY': room_key.hex(),
                'DESK_URL': self.config.desk_url,
                'MODE': mode,
                'DEEPGRAM_GATEWAY': self.config.deepgram_gateway,
                'PINECONE_GATEWAY': self.config.pinecone_gateway,
                'PINECONE_TEXT_FIELD': self.config.pinecone_text_field,
                'PYTHONUNBUFFERED': '1',
            }
            self.adapters.sprites.start_service(
                sprite_name,
                'http',
                'python3',
                ['-m', 'middleman.room.server'],
                '/home/sprite/app',
                env,
                8080,
            )
            self.repo.update(room_id, sprite_url=url, status='waiting_a')
            return CreatedRoom(room_id, url, 'waiting_a', invite)
        except Exception as exc:
            _log.warning(
                'create room failed room=%s sprite=%s status=%s',
                room_id,
                sprite_name,
                getattr(exc, 'args', ('unknown',))[0],
            )
            try:
                self.adapters.sprites.destroy_room(sprite_name)
            except Exception:
                pass
            self.repo.update(room_id, status='failed', room_key='')
            self._prune_invites(room_id)
            raise

    def _reserve_create_attempt(self, user: str) -> None:
        now = time.monotonic()
        with self._create_lock:
            recent = [
                created_at
                for created_at in self._create_events.get(user, [])
                if now - created_at < CREATE_WINDOW_SECONDS
            ]
            if len(recent) >= CREATE_LIMIT:
                raise ServiceError(429, 'Too many room attempts. Please wait a minute and retry.')
            recent.append(now)
            self._create_events[user] = recent

    def _write_room_files(
        self, sprite_name: str, room_id: str, room_key_hex: str, mode: str, a_role: str, b_role: str
    ) -> None:
        for path, data in room_files().items():
            self.adapters.sprites.write_file(
                sprite_name, path, data, working_dir='/home/sprite/app'
            )
        config_bytes = json.dumps(
            {
                'room_id': room_id,
                'room_key': room_key_hex,
                'mode': mode,
                'a_role': a_role,
                'b_role': b_role,
            },
            separators=(',', ':'),
        ).encode('utf-8')
        self.adapters.sprites.write_file(
            sprite_name,
            'middleman/room/room_config.json',
            config_bytes,
            working_dir='/home/sprite/app',
        )

    def get_room(self, room_id: str) -> RoomRow | None:
        return self.repo.get(room_id)

    def require_party(self, room_id: str, user: str) -> RoomRow:
        row = self.get_room(room_id)
        if row is None or user not in (row.a_user, row.b_user):
            raise ServiceError(404, 'Room not found')
        return row

    def status(self, room_id: str, user: str) -> dict[str, object]:
        row = self.require_party(room_id, user)
        result: dict[str, object] = {'status': row.status, 'mode': row.mode}
        if row.outcome is not None:
            result['outcome'] = row.outcome
        if row.destroyed_at is not None:
            result['destroyed_at'] = row.destroyed_at
            result['destroyed'] = True
        return result

    def ticket_url(self, room_id: str, user: str) -> str:
        row = self.require_party(room_id, user)
        role = self._role_for(row, user)
        if role is None:
            raise ServiceError(403, 'Not a party to this room')
        if row.status in ('done', 'destroying', 'destroy_failed', 'failed'):
            raise ServiceError(409, 'Room is closed')
        ticket = make_ticket(room_id, role, user, self._key(row))
        return f'{row.sprite_url}?t={ticket}'

    def invite_url(self, room_id: str, user: str, invite: str) -> str:
        row = self.require_party(room_id, user)
        if user != row.a_user:
            raise ServiceError(403, 'Only party A can share the invite')
        if row.status not in ('waiting_a', 'waiting_b'):
            raise ServiceError(409, 'Invite unavailable')
        return self._invite_url(row, invite)

    def stored_invite_url(self, room_id: str, user: str) -> str:
        invite = self.invites.get((room_id, user))
        if invite is None:
            raise ServiceError(404, 'Invite not found')
        return self.invite_url(room_id, user, invite)

    def join(self, room_id: str, invite: str, user: str) -> str:
        row = self.get_room(room_id)
        if row is None:
            raise ServiceError(404, 'Room not found')
        claim = self.repo.claim_join(room_id, invite_hash(invite), user)
        errors = {
            'missing': (404, 'Room not found'),
            'creator': (403, 'B must be a different account'),
            'bad_invite': (403, 'Invalid invite'),
            'closed': (409, 'Room is closed'),
            'occupied': (403, 'Room already joined'),
            'active_user': (409, 'You already have an active room.'),
        }
        if claim in errors:
            status, message = errors[claim]
            raise ServiceError(status, message)
        row = self.repo.get(room_id)
        if row is None:
            raise ServiceError(404, 'Room not found')
        roles = MODES[row.mode].roles  # type: ignore[index]
        b_role = roles[1] if row.a_role == roles[0] else roles[0]
        self._prune_invites(room_id)
        ticket = make_ticket(room_id, b_role, user, self._key(row))
        return f'{row.sprite_url}?t={ticket}'

    @staticmethod
    def _sig_hash(signature: str) -> str:
        return hashlib.sha256(signature.encode('utf-8')).hexdigest()

    def _finalize_verdict(self, room_id: str) -> None:
        self._try_upload_receipt(room_id)
        self.destroy_room(room_id)

    def verdict(self, room_id: str, outcome: str, signature: str, raw_body: bytes) -> None:
        row = self.repo.get(room_id)
        if row is None:
            raise ServiceError(404, 'Room not found')
        # Once a room is confirmed destroyed its signing key is erased. Require a
        # matching stored signature digest BEFORE inspecting outcome so
        # unauthenticated callers cannot probe post-destroy room outcomes.
        if row.destroyed_at is not None:
            if not signature or not row.verdict_sig_hash:
                raise ServiceError(401, 'Bad signature')
            if not hmac.compare_digest(row.verdict_sig_hash, self._sig_hash(signature)):
                raise ServiceError(401, 'Bad signature')
            if row.outcome == outcome:
                return
            raise ServiceError(409, 'Conflicting verdict callback')
        if not row.room_key:
            raise ServiceError(404, 'Room not found')
        if not verify_body(raw_body, signature, self._key(row)):
            raise ServiceError(401, 'Bad signature')
        if outcome not in VALID_OUTCOMES:
            raise ServiceError(400, 'Unknown outcome')
        if row.outcome is not None:
            if row.outcome != outcome:
                raise ServiceError(409, 'Conflicting verdict callback')
            threading.Thread(target=self._finalize_verdict, args=(room_id,), daemon=True).start()
            return
        self.repo.update(
            room_id,
            outcome=outcome,
            status='deciding',
            verdict_sig_hash=self._sig_hash(signature),
        )
        self._prune_invites(room_id)
        threading.Thread(target=self._finalize_verdict, args=(room_id,), daemon=True).start()

    def receipt(self, room_id: str, user: str) -> bytes:
        row = self.require_party(room_id, user)
        if row.box_file_id is None:
            self._try_upload_receipt(room_id)
            row = self.require_party(room_id, user)
        if row.box_file_id is None:
            raise ServiceError(503, 'Receipt pending. Try again shortly.')
        return self.adapters.box.read_receipt(row.box_file_id)

    def _try_upload_receipt(self, room_id: str) -> bool:
        with self._receipt_lock:
            row = self.repo.get(room_id)
            if row is None or row.outcome is None:
                return False
            if row.box_file_id is not None:
                return True
            decided_at = int(time.time())
            receipt = (
                f'Middleman receipt\nroom: {room_id}\nmode: {row.mode}\n'
                f'outcome: {row.outcome}\ncreated_at: {row.created_at}\n'
                f'decided_at: {decided_at}\n'
            ).encode()
            try:
                file_id = self.adapters.box.upload_receipt(room_id, receipt)
            except Exception as exc:
                _log.warning('receipt upload failed room=%s error=%s', room_id, type(exc).__name__)
                return False
            self.repo.update(room_id, box_file_id=file_id)
            return True

    def speech_text(self, room_id: str, user: str) -> str:
        row = self.require_party(room_id, user)
        outcome = row.outcome or 'unknown'
        readable = {
            'overlap': 'You overlap. Go and shake on it.',
            'no_overlap': 'No overlap. Nothing else to report.',
            'mutual': 'It is mutual.',
            'not_this_time': 'Not this time.',
        }.get(outcome, 'The verdict is ready.')
        return readable

    def active_room(self, user: str) -> dict[str, object] | None:
        for row in self.repo.all():
            if row.destroyed_at is not None or row.status in ('done', 'failed'):
                continue
            if row.a_user != user and row.b_user != user:
                continue
            return {
                'id': row.id,
                'mode': row.mode,
                'status': row.status,
                'created_at': row.created_at,
                'is_creator': row.a_user == user,
                'room_url': f'{self.config.desk_url}/room/{row.id}',
            }
        return None

    def destroy_room(self, room_id: str) -> bool:
        lock = self._destroy_lock_for(room_id)
        with lock:
            row = self.repo.get(room_id)
            if row is None or row.destroyed_at is not None:
                self._prune_invites(room_id)
                return True
            try:
                try:
                    self.adapters.sprites.destroy_room(row.sprite_name)
                except Exception as exc:
                    _log.warning(
                        'destroy request failed room=%s sprite=%s status=%s',
                        room_id,
                        row.sprite_name,
                        getattr(exc, 'args', ('unknown',))[0],
                    )
                deadline = time.monotonic() + DESTROY_CONFIRM_TIMEOUT_SECONDS
                while True:
                    exists = self.adapters.sprites.get_room(row.sprite_name)
                    if not exists:
                        self.repo.update(
                            room_id, status='done', destroyed_at=int(time.time()), room_key=''
                        )
                        self._prune_invites(room_id)
                        _log.info('destroy confirmed room=%s sprite=%s', room_id, row.sprite_name)
                        return True
                    if time.monotonic() >= deadline:
                        break
                    time.sleep(DESTROY_CONFIRM_POLL_SECONDS)
                _log.warning('destroy not confirmed room=%s sprite=%s', room_id, row.sprite_name)
            except Exception as exc:
                _log.warning(
                    'destroy check failed room=%s sprite=%s status=%s',
                    room_id,
                    row.sprite_name,
                    getattr(exc, 'args', ('unknown',))[0],
                )
            self.repo.update(room_id, status='destroy_failed')
            return False

    def sweep(self) -> None:
        now = int(time.time())
        for row in self.repo.all():
            if row.destroyed_at is not None:
                continue
            if row.status == 'failed':
                continue
            expired = row.status in ('waiting_a', 'waiting_b', 'deciding') and now >= row.expires_at
            stale_create = row.status == 'creating' and now > row.created_at + 600
            if expired or stale_create or row.status in ('destroy_failed', 'deciding'):
                lock = self._destroy_lock_for(row.id)
                if lock.locked():
                    continue
                if row.outcome is not None and row.box_file_id is None:
                    self._try_upload_receipt(row.id)
                self.destroy_room(row.id)

    def cancel_room(self, room_id: str, user: str) -> None:
        row = self.repo.get(room_id)
        if row is None or row.destroyed_at is not None:
            raise ServiceError(404, 'Room not found')
        if row.a_user != user:
            raise ServiceError(403, 'Only the creator can cancel')
        if not self.destroy_room(room_id):
            raise ServiceError(502, 'Room deletion is not yet verified. Try again later.')
