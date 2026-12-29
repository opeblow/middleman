"""Seed Pinecone with the fixed condition list (no user text).

Implemented in M6.
"""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(_ROOT / 'src'))

from middleman.domain.conditions import MODES  # noqa: E402


def main() -> int:
    print(f'Fixed condition list contains {len(MODES)} modes')
    for mode, spec in MODES.items():
        print(f'  {mode}: {len(spec.conditions)} conditions')
    return 0


if __name__ == '__main__':
    sys.exit(main())
