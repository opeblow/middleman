from __future__ import annotations

import json
import urllib.parse

from .http import AdapterError, _json_body, _request


class SpritesAdapter:
    """Real adapter: talks to the sprites-api connector gateway from inside mm-desk."""

    def __init__(self, gateway: str) -> None:
        self.gateway = gateway.rstrip('/')

    def _require(self) -> str:
        if not self.gateway:
            raise AdapterError('SPRITES_GATEWAY not set (run locally with MM_MODE=fake)')
        return self.gateway

    def create_room(self, name: str, *, public: bool = True) -> str:
        base = self._require()
        status, body = _request(
            f'{base}/v1/sprites',
            'POST',
            body=_json_body(
                {'name': name, 'url_settings': {'auth': 'public' if public else 'private'}}
            ),
            content_type='application/json',
        )
        if status != 201:
            raise AdapterError(f'create returned {status}: {body[:200]!r}')
        data = json.loads(body)
        return str(data['url'])

    def write_file(
        self,
        name: str,
        path: str,
        data: bytes,
        *,
        working_dir: str = '/home/sprite/app',
    ) -> None:
        base = self._require()
        url = (
            f'{base}/v1/sprites/{urllib.parse.quote(name)}/fs/write'
            f'?path={urllib.parse.quote(path)}&workingDir={urllib.parse.quote(working_dir)}'
        )
        status, resp = _request(url, 'PUT', body=data, content_type='application/octet-stream')
        if status not in (200, 201, 204):
            raise AdapterError(f'write_file returned {status}: {resp[:200]!r}')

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
        base = self._require()
        url = f'{base}/v1/sprites/{urllib.parse.quote(name)}/services/{urllib.parse.quote(service)}'
        status, resp = _request(
            url,
            'PUT',
            body=_json_body(
                {'cmd': cmd, 'args': args, 'dir': directory, 'env': env, 'http_port': http_port}
            ),
            content_type='application/json',
        )
        if status not in (200, 201, 204):
            raise AdapterError(f'start_service returned {status}: {resp[:200]!r}')

    def destroy_room(self, name: str) -> None:
        base = self._require()
        status, resp = _request(f'{base}/v1/sprites/{urllib.parse.quote(name)}', 'DELETE')
        if status != 204:
            raise AdapterError(f'destroy returned {status}: {resp[:200]!r}')

    def get_room(self, name: str) -> bool:
        base = self._require()
        status, _ = _request(f'{base}/v1/sprites/{urllib.parse.quote(name)}', 'GET')
        if status == 200:
            return True
        if status == 404:
            return False
        raise AdapterError(f'get returned {status}')
