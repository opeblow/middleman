from __future__ import annotations

import json
import uuid

from .http import UnverifiedAdapterError, _request


class BoxAdapter:
    """Real adapter: upload/read receipts via Box connector gateway (spike to confirm)."""

    def __init__(self, gateway: str, folder_id: str = '0') -> None:
        self.gateway = gateway.rstrip('/')
        self.folder_id = folder_id.strip() or '0'

    def upload_receipt(self, name: str, content: bytes) -> str:
        if not self.gateway:
            raise UnverifiedAdapterError('BOX_GATEWAY not set (run locally with MM_MODE=fake)')
        boundary = uuid.uuid4().hex
        attributes = json.dumps({'name': f'middleman-{name}.txt', 'parent': {'id': self.folder_id}})
        parts = [
            f'--{boundary}\r\nContent-Disposition: form-data; name="attributes"\r\n\r\n{attributes}\r\n'.encode(),
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="receipt.txt"\r\n'
            'Content-Type: text/plain\r\n\r\n'.encode(),
            content,
            f'\r\n--{boundary}--\r\n'.encode(),
        ]
        body = b''.join(parts)
        status, resp = _request(
            f'{self.gateway}/upload/files/content',
            'POST',
            body=body,
            content_type=f'multipart/form-data; boundary={boundary}',
        )
        if status not in (200, 201):
            raise UnverifiedAdapterError(f'Box upload returned {status}: {resp[:200]!r}')
        try:
            entries = json.loads(resp)['entries']
            return str(entries[0]['id'])
        except (KeyError, IndexError, ValueError) as exc:
            raise UnverifiedAdapterError('unexpected Box upload response') from exc

    def read_receipt(self, file_id: str) -> bytes:
        if not self.gateway:
            raise UnverifiedAdapterError('BOX_GATEWAY not set (run locally with MM_MODE=fake)')
        status, resp = _request(f'{self.gateway}/files/{file_id}/content', 'GET')
        if status != 200:
            raise UnverifiedAdapterError(f'Box read returned {status}')
        return resp
