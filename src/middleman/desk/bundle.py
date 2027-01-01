from __future__ import annotations

from functools import lru_cache
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1]

ROOM_FILES = (
    'middleman/__init__.py',
    'middleman/http_util.py',
    'middleman/domain/__init__.py',
    'middleman/domain/amounts.py',
    'middleman/domain/conditions.py',
    'middleman/domain/redaction.py',
    'middleman/domain/units.py',
    'middleman/domain/rules.py',
    'middleman/security/__init__.py',
    'middleman/security/tickets.py',
    'middleman/security/signatures.py',
    'middleman/adapters/__init__.py',
    'middleman/adapters/base.py',
    'middleman/adapters/http.py',
    'middleman/adapters/deepgram.py',
    'middleman/adapters/pinecone.py',
    'middleman/room/__init__.py',
    'middleman/room/server.py',
    'middleman/room/routes.py',
    'middleman/room/services.py',
    'middleman/room/state.py',
    'middleman/web/static/css/machine.css',
    'middleman/web/static/js/machine.js',
)


@lru_cache(maxsize=1)
def _load_room_files() -> tuple[tuple[str, bytes], ...]:
    return tuple((p, (_SRC.parent / p).read_bytes()) for p in ROOM_FILES)


def room_files() -> dict[str, bytes]:
    """Only files a room Sprite needs: never desk code or Box/Sprites/WorkOS adapters."""
    return dict(_load_room_files())
