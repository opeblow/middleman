from __future__ import annotations

from urllib.parse import parse_qs, urlsplit

from middleman.adapters import sprites as sprites_module
from middleman.adapters.sprites import SpritesAdapter


def test_write_file_passes_working_directory(monkeypatch) -> None:
    calls: list[tuple[str, str, bytes | None, str | None]] = []

    def request(url: str, method: str, *, body: bytes | None, content_type: str | None):
        calls.append((url, method, body, content_type))
        return 200, b'{}'

    monkeypatch.setattr(sprites_module, '_request', request)
    SpritesAdapter('https://gateway.example').write_file(
        'mm-room-test', 'middleman/room/server.py', b'pass', working_dir='/home/sprite/app'
    )

    url, method, body, content_type = calls[0]
    assert method == 'PUT'
    assert parse_qs(urlsplit(url).query) == {
        'path': ['middleman/room/server.py'],
        'workingDir': ['/home/sprite/app'],
    }
    assert body == b'pass'
    assert content_type == 'application/octet-stream'
