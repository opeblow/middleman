"""Seed Pinecone with the fixed condition list only (never user text)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(_ROOT / 'src'))

from middleman.adapters.pinecone import PineconeAdapter, PineconeSeedError  # noqa: E402
from middleman.domain.conditions import MODES  # noqa: E402


def main() -> int:
    gateway = os.environ.get('PINECONE_GATEWAY', '')
    if not gateway:
        print('PINECONE_GATEWAY not set', file=sys.stderr)
        return 1
    adapter = PineconeAdapter(gateway, os.environ.get('PINECONE_TEXT_FIELD', 'text'))
    try:
        adapter.seed()
    except PineconeSeedError as exc:
        print(f'Pinecone seeding failed (status: {exc.status})', file=sys.stderr)
        return 1
    except Exception:
        print('Pinecone seeding failed (status: unavailable)', file=sys.stderr)
        return 1
    print(f'Seeded {len(MODES)} namespaces')
    return 0


if __name__ == '__main__':
    sys.exit(main())
