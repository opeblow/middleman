from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from typing import Literal

AdapterMode = Literal['fake', 'real']


@dataclass(frozen=True)
class Config:
    mode: AdapterMode = 'fake'
    desk_url: str = 'http://localhost:8765'
    room_base_url: str = 'http://localhost:8766'
    secret: bytes = b''
    deepgram_gateway: str = ''
    pinecone_gateway: str = ''
    pinecone_text_field: str = 'text'
    box_gateway: str = ''
    box_folder_id: str = '0'
    workos_client_id: str = ''
    workos_authkit_url: str = ''
    secure_cookies: bool = False
    db_path: str = 'desk.db'

    @classmethod
    def from_env(cls) -> Config:
        mode_raw = os.environ.get('MM_MODE', 'fake').lower()
        if mode_raw not in ('fake', 'real'):
            raise RuntimeError('MM_MODE must be fake or real')
        mode: AdapterMode = 'real' if mode_raw == 'real' else 'fake'
        secret_raw = os.environ.get('MM_SECRET', '')
        try:
            secret = bytes.fromhex(secret_raw) if secret_raw else secrets.token_bytes(32)
        except ValueError as exc:
            raise RuntimeError('MM_SECRET must be a hex-encoded secret') from exc
        if mode == 'real':
            required = (
                'MM_SECRET',
                'DESK_URL',
                'DEEPGRAM_GATEWAY',
                'PINECONE_GATEWAY',
                'BOX_GATEWAY',
                'WORKOS_CLIENT_ID',
                'WORKOS_AUTHKIT_URL',
            )
            missing = [name for name in required if not os.environ.get(name)]
            if missing:
                raise RuntimeError(f'Missing real-mode settings: {", ".join(missing)}')
            if len(secret) < 32:
                raise RuntimeError('MM_SECRET must contain at least 32 bytes')
        return cls(
            mode=mode,
            desk_url=os.environ.get('DESK_URL', 'http://localhost:8765'),
            room_base_url=os.environ.get('ROOM_BASE_URL', 'http://localhost:8766'),
            secret=secret,
            deepgram_gateway=os.environ.get('DEEPGRAM_GATEWAY', ''),
            pinecone_gateway=os.environ.get('PINECONE_GATEWAY', ''),
            pinecone_text_field=os.environ.get('PINECONE_TEXT_FIELD', 'text').strip() or 'text',
            box_gateway=os.environ.get('BOX_GATEWAY', ''),
            box_folder_id=os.environ.get('BOX_RECEIPTS_FOLDER_ID', '0').strip() or '0',
            workos_client_id=os.environ.get('WORKOS_CLIENT_ID', ''),
            workos_authkit_url=os.environ.get('WORKOS_AUTHKIT_URL', ''),
            secure_cookies=mode == 'real',
            db_path=os.environ.get('MM_DB_PATH', 'desk.db'),
        )
