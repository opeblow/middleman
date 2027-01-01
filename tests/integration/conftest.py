from __future__ import annotations

import threading
from collections.abc import Iterator
from dataclasses import dataclass
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from middleman.adapters.factory import AdapterBundle, build_adapters
from middleman.config import Config
from middleman.desk.server import build_context, make_server
from middleman.room.routes import make_handler
from scripts.local_run import LocalSpritesAdapter


@dataclass
class LocalApp:
    desk_url: str
    room_url: str
    db_path: Path
    sprites: LocalSpritesAdapter
    bundle: AdapterBundle
    responses: list[str]
    urls: list[str]


@pytest.fixture
def local_app(tmp_path: Path) -> Iterator[LocalApp]:
    config = Config(
        mode='fake',
        desk_url='http://127.0.0.1:18765',
        room_base_url='http://127.0.0.1:18766',
        secret=b'test-secret-key-32-bytes-long!!',
        db_path=str(tmp_path / 'desk.db'),
    )
    bundle = build_adapters(config)
    sprites = LocalSpritesAdapter(bundle, tmp_path / 'state', config.room_base_url)
    bundle.sprites = sprites
    bundle.fake_sprites = sprites
    ctx = build_context(config, bundle)
    sprites.desk_service = ctx.service
    desk_server = make_server(ctx, '127.0.0.1', 18765)
    room_handler = make_handler(lambda name: sprites.room_services.get(name), sprites.is_alive)
    room_server = ThreadingHTTPServer(('127.0.0.1', 18766), room_handler)
    app = LocalApp(
        desk_url=config.desk_url,
        room_url=config.room_base_url,
        db_path=tmp_path / 'desk.db',
        sprites=sprites,
        bundle=bundle,
        responses=[],
        urls=[],
    )
    t1 = threading.Thread(target=desk_server.serve_forever, daemon=True)
    t2 = threading.Thread(target=room_server.serve_forever, daemon=True)
    t1.start()
    t2.start()
    try:
        yield app
    finally:
        desk_server.shutdown()
        room_server.shutdown()
        desk_server.server_close()
        room_server.server_close()


@pytest.fixture
def quick_destroy(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Make 'wait for the 404' return immediately so failure paths are fast to test."""
    from middleman.desk import services as desk_services  # noqa: PLC0415

    monkeypatch.setattr(desk_services, 'DESTROY_CONFIRM_TIMEOUT_SECONDS', 0)
    yield
