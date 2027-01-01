from __future__ import annotations

import hmac
import sqlite3
import threading
import time
from dataclasses import dataclass

ACTIVE_STATUSES = (
    'creating',
    'waiting_a',
    'waiting_b',
    'deciding',
    'destroying',
    'destroy_failed',
)
PAIR_DECISION_LIMIT = 2  # decided rooms per pair per mode per window
PAIR_TOTAL_LIMIT = 4  # decided rooms per pair across all modes per window
USER_DECISION_LIMIT = 4  # decided rooms per ACCOUNT per mode per window, any counterpart
PAIR_WINDOW_SECONDS = 24 * 60 * 60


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
    sealed_count: int = 0
    unit: str = ''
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
            conn.execute(
                'CREATE TABLE IF NOT EXISTS journal (id INTEGER PRIMARY KEY AUTOINCREMENT, '
                'room_id TEXT NOT NULL, ts INTEGER NOT NULL, kind TEXT NOT NULL, '
                "detail TEXT NOT NULL DEFAULT '')"
            )
            conn.execute('CREATE INDEX IF NOT EXISTS journal_room ON journal (room_id, id)')
            columns = {r['name'] for r in conn.execute('PRAGMA table_info(rooms)')}
            if 'sealed_count' not in columns:
                conn.execute('ALTER TABLE rooms ADD COLUMN sealed_count INTEGER NOT NULL DEFAULT 0')
            if 'unit' not in columns:
                conn.execute("ALTER TABLE rooms ADD COLUMN unit TEXT NOT NULL DEFAULT ''")
            if 'verdict_sig_hash' not in columns:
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

    def claim_join(
        self,
        room_id: str,
        invite_hash: str,
        user: str,
        *,
        pair_limit: int = PAIR_DECISION_LIMIT,
        pair_total_limit: int = PAIR_TOTAL_LIMIT,
        user_limit: int = USER_DECISION_LIMIT,
        pair_window: int = PAIR_WINDOW_SECONDS,
        now: int | None = None,
    ) -> str:
        """Validate and claim B's slot in one serialized SQLite transaction.

        Every decided room leaks one bit about the other side's limit. To bound
        repeated probing between the same two accounts, a pair may hold only
        `pair_limit` decided rooms per mode (and `pair_total_limit` across modes, so
        switching topic does not reset the budget) inside a sliding `pair_window`.
        """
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
            cutoff = (int(time.time()) if now is None else now) - pair_window
            decided = conn.execute(
                'SELECT COUNT(*) AS n FROM rooms WHERE mode = ? AND outcome IS NOT NULL '
                'AND created_at >= ? AND ((a_user = ? AND b_user = ?) OR (a_user = ? AND b_user = ?))',
                (row.mode, cutoff, row.a_user, user, user, row.a_user),
            ).fetchone()
            if decided is not None and int(decided['n']) >= pair_limit:
                return 'pair_limit'
            total = conn.execute(
                'SELECT COUNT(*) AS n FROM rooms WHERE outcome IS NOT NULL AND created_at >= ? '
                'AND ((a_user = ? AND b_user = ?) OR (a_user = ? AND b_user = ?))',
                (cutoff, row.a_user, user, user, row.a_user),
            ).fetchone()
            if total is not None and int(total['n']) >= pair_total_limit:
                return 'pair_total_limit'
            # Victim-centric budget: a pair cap cannot stop one person being probed by
            # many fresh accounts, so each account also has a cap across all counterparts.
            for who in (row.a_user, user):
                spent = conn.execute(
                    'SELECT COUNT(*) AS n FROM rooms WHERE mode = ? AND outcome IS NOT NULL '
                    'AND created_at >= ? AND (a_user = ? OR b_user = ?)',
                    (row.mode, cutoff, who, who),
                ).fetchone()
                if spent is not None and int(spent['n']) >= user_limit:
                    return 'user_limit' if who == user else 'creator_limit'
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
                destroyed_at, unit, verdict_sig_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                row.unit,
                row.verdict_sig_hash,
            ),
        )

    def get(self, room_id: str) -> RoomRow | None:
        with self._lock, self._connect() as conn:
            raw = conn.execute('SELECT * FROM rooms WHERE id = ?', (room_id,)).fetchone()
        return self._row(raw) if raw is not None else None

    def add_event(self, room_id: str, kind: str, detail: str = '', ts: int | None = None) -> None:
        """Append to the room's journal. Never holds a limit, a key or an invite."""
        with self._lock, self._connect() as conn:
            conn.execute(
                'INSERT INTO journal (room_id, ts, kind, detail) VALUES (?, ?, ?, ?)',
                (room_id, int(time.time()) if ts is None else ts, kind, detail[:120]),
            )

    def events(self, room_id: str, limit: int = 14) -> list[tuple[int, str, str]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                'SELECT ts, kind, detail FROM journal WHERE room_id = ? ORDER BY id DESC LIMIT ?',
                (room_id, limit),
            ).fetchall()
        return [(int(r['ts']), str(r['kind']), str(r['detail'])) for r in reversed(rows)]

    def failure_info(self, room_id: str) -> tuple[int, int | None]:
        """How many confirmations failed and when the last one did (survives restarts)."""
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS n, MAX(ts) AS last FROM journal WHERE room_id = ? AND kind = 'verify_failed'",
                (room_id,),
            ).fetchone()
        n = int(row['n']) if row else 0
        return n, (int(row['last']) if row and row['last'] is not None else None)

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
            'sealed_count',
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
            sealed_count=int(raw['sealed_count']),
            unit=str(raw['unit']),
            verdict_sig_hash=raw['verdict_sig_hash'],
        )
