from __future__ import annotations

import json
import os
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(_ROOT / 'src'))

from middleman.adapters.factory import AdapterBundle, build_adapters  # noqa: E402
from middleman.adapters.fakes import FakeSpritesAdapter  # noqa: E402
from middleman.config import Config  # noqa: E402
from middleman.desk.server import build_context, make_server  # noqa: E402
from middleman.desk.services import DeskService  # noqa: E402
from middleman.desk.steward import Steward  # noqa: E402
from middleman.room.routes import make_handler  # noqa: E402
from middleman.room.services import RoomConfig, RoomService  # noqa: E402
from middleman.room.state import StateStore  # noqa: E402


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
            b_role=str(data.get('b_role', '')),
            unit=str(data.get('unit', '')),
        )

        def send_verdict(body: bytes, signature: str) -> None:
            if self.desk_service is None:
                raise RuntimeError('desk service not attached')
            outcome = json.loads(body)['outcome']
            self.desk_service.verdict(config.room_id, str(outcome), signature, body)

        def send_progress(body: bytes, signature: str) -> None:
            if self.desk_service is None:
                raise RuntimeError('desk service not attached')
            self.desk_service.progress(
                config.room_id, int(json.loads(body)['sealed']), signature, body
            )

        self.room_services[name] = RoomService(
            config,
            StateStore(str(self.state_dir / f'{name}.json')),
            self.bundle.deepgram,
            self.bundle.pinecone,
            send_verdict,
            send_progress,
        )


def main() -> None:
    desk_port = int(os.environ.get('MM_LOCAL_DESK_PORT', '8765'))
    room_port = int(os.environ.get('MM_LOCAL_ROOM_PORT', '8766'))
    os.environ.setdefault('DESK_URL', f'http://127.0.0.1:{desk_port}')
    os.environ.setdefault('ROOM_BASE_URL', f'http://127.0.0.1:{room_port}')
    config = Config.from_env()
    bundle = build_adapters(config)
    state_dir = Path('local_state')
    state_dir.mkdir(exist_ok=True)
    sprites = LocalSpritesAdapter(bundle, state_dir, config.room_base_url)
    bundle.sprites = sprites
    bundle.fake_sprites = sprites
    ctx = build_context(config, bundle)
    sprites.desk_service = ctx.service

    desk_server = make_server(ctx, '127.0.0.1', desk_port)
    room_handler = make_handler(
        lambda name: sprites.room_services.get(name),
        sprites.is_alive,
    )
    room_server = ThreadingHTTPServer(('127.0.0.1', room_port), room_handler)
    print(f'Local desk: {config.desk_url}  Local rooms: {config.room_base_url} (FAKE adapters)')
    Steward(ctx.service, interval_seconds=5).start()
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
