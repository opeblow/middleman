from __future__ import annotations

import hmac
import sqlite3
import threading
from dataclasses import dataclass

ACTIVE_STATUSES = (
    'creating',
    'waiting_a',
    'waiting_b',
    'deciding',
    'destroying',
    'destroy_failed',
)


@dataclass
class RoomRow:
    id: str
    sprite_name: str
    sprite_url: str
    mode: str
    a_role: str
    a_user: str
    b_user: str | None
    invite_hash: str
    room_key: str
    status: str
    outcome: str | None
    box_file_id: str | None
    created_at: int
    expires_at: int
    destroyed_at: int | None
    verdict_sig_hash: str | None = None


class Repository:
    def __init__(self, path: str) -> None:
        self.path = path
        self._lock = threading.Lock()
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rooms (
                    id TEXT PRIMARY KEY,
                    sprite_name TEXT NOT NULL,
                    sprite_url TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    a_role TEXT NOT NULL,
                    a_user TEXT NOT NULL,
                    b_user TEXT,
                    invite_hash TEXT NOT NULL,
                    room_key TEXT NOT NULL,
                    status TEXT NOT NULL,
                    outcome TEXT,
                    box_file_id TEXT,
                    created_at INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL,
                    destroyed_at INTEGER,
                    verdict_sig_hash TEXT
                )
                """
            )
            cols = {str(r['name']) for r in conn.execute('PRAGMA table_info(rooms)').fetchall()}
            if 'verdict_sig_hash' not in cols:
                conn.execute('ALTER TABLE rooms ADD COLUMN verdict_sig_hash TEXT')

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def insert(self, row: RoomRow) -> None:
        with self._lock, self._connect() as conn:
            self._insert(conn, row)

    def reserve_room(self, row: RoomRow) -> str | None:
        """Atomically reserve one of two room slots and prevent duplicate active users."""
        placeholders = ','.join('?' for _ in ACTIVE_STATUSES)
        with self._lock, self._connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            active_user = conn.execute(
                f'SELECT 1 FROM rooms WHERE status IN ({placeholders}) '
                'AND (a_user = ? OR b_user = ?) LIMIT 1',
                (*ACTIVE_STATUSES, row.a_user, row.a_user),
            ).fetchone()
            if active_user is not None:
                return 'active_user'
            count = conn.execute(
                f'SELECT COUNT(*) AS n FROM rooms WHERE status IN ({placeholders})',
                ACTIVE_STATUSES,
            ).fetchone()
            if count is not None and int(count['n']) >= 2:
                return 'capacity'
            self._insert(conn, row)
            return None

    def claim_join(self, room_id: str, invite_hash: str, user: str) -> str:
        """Validate and claim B's slot in one serialized SQLite transaction."""
        placeholders = ','.join('?' for _ in ACTIVE_STATUSES)
        with self._lock, self._connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            raw = conn.execute('SELECT * FROM rooms WHERE id = ?', (room_id,)).fetchone()
            if raw is None:
                return 'missing'
            row = self._row(raw)
            if row.a_user == user:
                return 'creator'
            if not hmac.compare_digest(row.invite_hash, invite_hash):
                return 'bad_invite'
            if row.status not in ('waiting_a', 'waiting_b'):
                return 'closed'
            if row.b_user is not None:
                return 'joined' if row.b_user == user else 'occupied'

            active_elsewhere = conn.execute(
                f'SELECT 1 FROM rooms WHERE id != ? AND status IN ({placeholders}) '
                'AND (a_user = ? OR b_user = ?) LIMIT 1',
                (room_id, *ACTIVE_STATUSES, user, user),
            ).fetchone()
            if active_elsewhere is not None:
                return 'active_user'
            conn.execute(
                "UPDATE rooms SET b_user = ?, status = 'waiting_b' "
                "WHERE id = ? AND b_user IS NULL AND status IN ('waiting_a', 'waiting_b')",
                (user, room_id),
            )
            return 'joined'

    @staticmethod
    def _insert(conn: sqlite3.Connection, row: RoomRow) -> None:
        conn.execute(
            """
            INSERT INTO rooms (id, sprite_name, sprite_url, mode, a_role, a_user, b_user,
                invite_hash, room_key, status, outcome, box_file_id, created_at, expires_at,
                destroyed_at, verdict_sig_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                row.id,
                row.sprite_name,
                row.sprite_url,
                row.mode,
                row.a_role,
                row.a_user,
                row.b_user,
                row.invite_hash,
                row.room_key,
                row.status,
                row.outcome,
                row.box_file_id,
                row.created_at,
                row.expires_at,
                row.destroyed_at,
                row.verdict_sig_hash,
            ),
        )

    def get(self, room_id: str) -> RoomRow | None:
        with self._lock, self._connect() as conn:
            raw = conn.execute('SELECT * FROM rooms WHERE id = ?', (room_id,)).fetchone()
        return self._row(raw) if raw is not None else None

    def all(self) -> list[RoomRow]:
        with self._lock, self._connect() as conn:
            raws = conn.execute('SELECT * FROM rooms').fetchall()
        return [self._row(r) for r in raws]

    def update(self, room_id: str, **fields: object) -> None:
        if not fields:
            return
        allowed = {
            'sprite_url',
            'b_user',
            'invite_hash',
            'room_key',
            'status',
            'outcome',
            'box_file_id',
            'destroyed_at',
            'verdict_sig_hash',
        }
        unknown = set(fields) - allowed
        if unknown:
            raise ValueError(f'unknown columns: {unknown}')
        cols = ', '.join(f'{k} = ?' for k in fields)
        with self._lock, self._connect() as conn:
            conn.execute(f'UPDATE rooms SET {cols} WHERE id = ?', (*fields.values(), room_id))

    def active_count(self) -> int:
        placeholders = ','.join('?' for _ in ACTIVE_STATUSES)
        with self._lock, self._connect() as conn:
            row = conn.execute(
                f'SELECT COUNT(*) AS n FROM rooms WHERE status IN ({placeholders})', ACTIVE_STATUSES
            ).fetchone()
        return int(row['n'])

    @staticmethod
    def _row(raw: sqlite3.Row) -> RoomRow:
        return RoomRow(
            id=str(raw['id']),
            sprite_name=str(raw['sprite_name']),
            sprite_url=str(raw['sprite_url']),
            mode=str(raw['mode']),
            a_role=str(raw['a_role']),
            a_user=str(raw['a_user']),
            b_user=raw['b_user'],
            invite_hash=str(raw['invite_hash']),
            room_key=str(raw['room_key']),
            status=str(raw['status']),
            outcome=raw['outcome'],
            box_file_id=raw['box_file_id'],
            created_at=int(raw['created_at']),
            expires_at=int(raw['expires_at']),
            destroyed_at=raw['destroyed_at'],
            verdict_sig_hash=raw['verdict_sig_hash'],
        )
