from __future__ import annotations

import json
import os
import urllib.request
from collections.abc import Callable
from http.server import ThreadingHTTPServer
from pathlib import Path

from middleman.adapters.deepgram import DeepgramAdapter
from middleman.adapters.pinecone import PineconeAdapter

from .routes import make_handler
from .services import RoomConfig, RoomService
from .state import StateStore


def http_verdict_sender(
    desk_url: str, room_key: bytes, path: str = '/api/verdict'
) -> Callable[[bytes, str], None]:
    def send(body: bytes, signature: str) -> None:
        url = f'{desk_url.rstrip("/")}{path}'
        req = urllib.request.Request(
            url,
            data=body,
            method='POST',
            headers={'Content-Type': 'application/json', 'X-Signature': signature},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            resp.read()

    return send


def build_service(
    config: RoomConfig,
    deepgram: DeepgramAdapter,
    pinecone: PineconeAdapter,
    send_verdict: Callable[[bytes, str], None],
    state_path: str = 'state.json',
    send_progress: Callable[[bytes, str], None] | None = None,
) -> RoomService:
    return RoomService(
        config, StateStore(state_path), deepgram, pinecone, send_verdict, send_progress
    )


def load_config() -> RoomConfig:
    config_file = Path(__file__).with_name('room_config.json')
    data: dict[str, str] = {}
    if config_file.exists():
        loaded = json.loads(config_file.read_text(encoding='utf-8'))
        if isinstance(loaded, dict):
            data = {str(k): str(v) for k, v in loaded.items()}
    room_id = data.get('room_id') or os.environ.get('ROOM_ID', '')
    key_hex = data.get('room_key') or os.environ.get('ROOM_KEY', '')
    mode = data.get('mode') or os.environ.get('MODE', 'rent')
    a_role = data.get('a_role') or os.environ.get('A_ROLE', '')
    b_role = data.get('b_role') or os.environ.get('B_ROLE', '')
    if not room_id or not key_hex or not a_role:
        raise RuntimeError('room config missing room_id, room_key or a_role')
    return RoomConfig(
        room_id=room_id,
        room_key=bytes.fromhex(key_hex),
        mode=mode,  # type: ignore[arg-type]
        a_role=a_role,
        b_role=b_role,
        unit=data.get('unit', ''),
    )


def main() -> None:
    config = load_config()
    desk_url = os.environ.get('DESK_URL', 'http://localhost:8765')
    service = build_service(
        config,
        DeepgramAdapter(os.environ.get('DEEPGRAM_GATEWAY', '')),
        PineconeAdapter(
            os.environ.get('PINECONE_GATEWAY', ''), os.environ.get('PINECONE_TEXT_FIELD', 'text')
        ),
        http_verdict_sender(desk_url, config.room_key),
        os.environ.get('STATE_PATH', str(Path(__file__).with_name('state.json'))),
        http_verdict_sender(desk_url, config.room_key, '/api/progress'),
    )
    # If both seals were persisted before a room process restart, resume the
    # signed verdict report instead of leaving the room idle until expiry.
    service.report_if_ready()
    handler = make_handler(lambda _name: service, lambda _name: True)
    ThreadingHTTPServer(('0.0.0.0', int(os.environ.get('PORT', '8080'))), handler).serve_forever()


if __name__ == '__main__':
    main()
