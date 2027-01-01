"""Destroy stray room Sprites found in the desk database.

Dry-run by default. Pass --apply to actually delete Sprites and mark confirmed
404s in the desk database.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(_ROOT / 'src'))

from middleman.adapters.sprites import SpritesAdapter  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Inspect or destroy stray room Sprites.')
    parser.add_argument('db', nargs='?', default='desk.db', help='Path to desk SQLite database')
    parser.add_argument(
        '--apply',
        action='store_true',
        help='Actually call the Sprites API to destroy stray rooms and confirm 404.',
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    db = Path(args.db)
    if not db.exists():
        print(f'No db at {db}')
        return 0
    conn = sqlite3.connect(str(db))
    rows = conn.execute('SELECT id, sprite_name FROM rooms WHERE destroyed_at IS NULL').fetchall()
    print(f'Found {len(rows)} stray rooms')
    if not args.apply:
        conn.close()
        for _room_id, name in rows:
            print(f'  would destroy: {name}')
        return 0

    adapter = SpritesAdapter()
    failures = 0
    for room_id, name in rows:
        try:
            adapter.destroy_room(name)
            if not adapter.get_room(name):
                conn.execute(
                    "UPDATE rooms SET status = 'done', destroyed_at = ?, room_key = '' WHERE id = ?",
                    (int(time.time()), room_id),
                )
                conn.commit()
                print(f'  destroyed (404 confirmed): {name}')
            else:
                failures += 1
                print(f'  not yet gone (still 200): {name}', file=sys.stderr)
        except Exception as exc:
            failures += 1
            print(f'  failed ({type(exc).__name__}): {name}', file=sys.stderr)
    conn.close()
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
