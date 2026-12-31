from __future__ import annotations

import json
import stat
import urllib.parse
from pathlib import Path

from .http import AdapterError, _json_body, _request

API_BASE = 'https://api.sprites.dev'
TOKEN_PATH = Path('/home/sprite/.mm/sprites_token')


class SpritesAdapter:
    """Real adapter: calls the Sprites API directly with the desk-only token file."""

    def __init__(self, token_path: Path = TOKEN_PATH) -> None:
        self.token_path = token_path

    def _headers(self) -> dict[str, str]:
        try:
            mode = stat.S_IMODE(self.token_path.stat().st_mode)
            if mode != 0o600:
                raise AdapterError('Sprites token file must have mode 600.')
            token = self.token_path.read_text(encoding='utf-8').strip()
        except AdapterError:
            raise
        except OSError as exc:
            raise AdapterError('Sprites token file is unavailable.') from exc
        if not token or '\n' in token or '\r' in token:
            raise AdapterError('Sprites token file is invalid.')
        return {'Authorization': f'Bearer {token}'}

    def create_room(self, name: str, *, public: bool = True) -> str:
        headers = self._headers()
        status, body = _request(
            f'{API_BASE}/v1/sprites',
            'POST',
            body=_json_body(
                {'name': name, 'url_settings': {'auth': 'public' if public else 'private'}}
            ),
            content_type='application/json',
            headers=headers,
        )
        if status != 201:
            raise AdapterError(f'create returned {status}.')
        data = json.loads(body)
        url = str(data['url'])
        if headers['Authorization'].removeprefix('Bearer ') in url:
            raise AdapterError('create returned an invalid Sprite URL.')
        return url

    def write_file(
        self,
        name: str,
        path: str,
        data: bytes,
        *,
        working_dir: str = '/home/sprite/app',
    ) -> None:
        url = (
            f'{API_BASE}/v1/sprites/{urllib.parse.quote(name)}/fs/write'
            f'?path={urllib.parse.quote(path)}&workingDir={urllib.parse.quote(working_dir)}&mkdirParents=true'
        )
        status, _ = _request(
            url,
            'PUT',
            body=data,
            content_type='application/octet-stream',
            headers=self._headers(),
        )
        if status not in (200, 201, 204):
            raise AdapterError(f'write_file returned {status}.')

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
        url = f'{API_BASE}/v1/sprites/{urllib.parse.quote(name)}/services/{urllib.parse.quote(service)}'
        status, _ = _request(
            url,
            'PUT',
            body=_json_body(
                {'cmd': cmd, 'args': args, 'dir': directory, 'env': env, 'http_port': http_port}
            ),
            content_type='application/json',
            headers=self._headers(),
        )
        if status not in (200, 201, 204):
            raise AdapterError(f'start_service returned {status}.')

    def destroy_room(self, name: str) -> None:
        status, _ = _request(
            f'{API_BASE}/v1/sprites/{urllib.parse.quote(name)}',
            'DELETE',
            headers=self._headers(),
        )
        if status not in (200, 202, 204, 404):
            raise AdapterError(f'destroy returned {status}.')

    def get_room(self, name: str) -> bool:
        status, _ = _request(
            f'{API_BASE}/v1/sprites/{urllib.parse.quote(name)}',
            'GET',
            headers=self._headers(),
        )
        if status == 200:
            return True
        if status == 404:
            return False
        raise AdapterError(f'get returned {status}.')
