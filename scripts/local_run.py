from __future__ import annotations

import json
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

from middleman.adapters.factory import AdapterBundle, build_adapters
from middleman.adapters.fakes import FakeSpritesAdapter
from middleman.config import Config
from middleman.desk.server import build_context, make_server
from middleman.desk.services import DeskService
from middleman.room.routes import make_handler
from middleman.room.services import RoomConfig, RoomService
from middleman.room.state import StateStore


class LocalSpritesAdapter(FakeSpritesAdapter):
    """Fakes Fly room lifecycle while wiring the local room HTTP server."""

    def __init__(
        self, bundle: AdapterBundle, state_dir: Path, room_base_url: str = 'http://127.0.0.1:8766'
    ) -> None:
        super().__init__(room_base_url)
        self.bundle = bundle
        self.state_dir = state_dir
        self.desk_service: DeskService | None = None
        self.room_services: dict[str, RoomService] = {}

    def start_service(
        self,
        name: str,
        service: str,
        cmd: str,
        args: list[str],
        directory: str,
        env: dict[str, str],
        http_port: int,
    ) -> None:
        super().start_service(name, service, cmd, args, directory, env, http_port)
        config_file = self.rooms[name].files.get('middleman/room/room_config.json')
        data = json.loads(config_file) if config_file else {}
        config = RoomConfig(
            room_id=env['ROOM_ID'],
            room_key=bytes.fromhex(env['ROOM_KEY']),
            mode=env['MODE'],
            a_role=str(data.get('a_role', '')),
        )

        def send_verdict(body: bytes, signature: str) -> None:
            if self.desk_service is None:
                raise RuntimeError('desk service not attached')
            outcome = json.loads(body)['outcome']
            self.desk_service.verdict(config.room_id, str(outcome), signature, body)

        self.room_services[name] = RoomService(
            config,
            StateStore(str(self.state_dir / f'{name}.json')),
            self.bundle.deepgram,
            self.bundle.pinecone,
            send_verdict,
        )


def main() -> None:
    config = Config.from_env()
    bundle = build_adapters(config)
    state_dir = Path('local_state')
    state_dir.mkdir(exist_ok=True)
    sprites = LocalSpritesAdapter(bundle, state_dir, config.room_base_url)
    bundle.sprites = sprites
    bundle.fake_sprites = sprites
    ctx = build_context(config, bundle)
    sprites.desk_service = ctx.service

    desk_server = make_server(ctx, '127.0.0.1', 8765)
    room_handler = make_handler(
        lambda name: sprites.room_services.get(name),
        sprites.is_alive,
    )
    room_server = ThreadingHTTPServer(('127.0.0.1', 8766), room_handler)
    print('Local desk: http://127.0.0.1:8765  Local rooms: http://127.0.0.1:8766 (FAKE adapters)')
    threading.Thread(target=desk_server.serve_forever, daemon=True).start()
    try:
        room_server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        room_server.server_close()
        desk_server.server_close()


if __name__ == '__main__':
    main()
