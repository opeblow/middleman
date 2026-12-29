"""Destroy stray room Sprites found in the desk database.

Ask before running anything that deletes resources.
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(_ROOT / 'src'))


def main() -> int:
    db = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('desk.db')
    if not db.exists():
        print(f'No db at {db}')
        return 0
    conn = sqlite3.connect(str(db))
    rows = conn.execute('SELECT sprite_name FROM rooms WHERE destroyed_at IS NULL').fetchall()
    conn.close()
    names = [r[0] for r in rows]
    print(f'Found {len(names)} stray rooms')
    for name in names:
        print(f'  would destroy: {name}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
