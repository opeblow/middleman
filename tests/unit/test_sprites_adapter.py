from __future__ import annotations

from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from middleman.adapters import sprites as sprites_module
from middleman.adapters.http import AdapterError
from middleman.adapters.sprites import API_BASE, SpritesAdapter


def write_token(path: Path, token: str = 'test-sprites-token') -> Path:
    path.write_text(token, encoding='utf-8')
    path.chmod(0o600)
    return path


def test_write_file_calls_direct_api_with_token_file_and_working_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = 'private-token-that-must-not-leak'
    token_path = write_token(tmp_path / 'sprites_token', token)
    calls: list[tuple[str, str, bytes | None, str | None, dict[str, str] | None]] = []

    def request(
        url: str,
        method: str,
        *,
        body: bytes | None = None,
        content_type: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, bytes]:
        calls.append((url, method, body, content_type, headers))
        return 200, b'{}'

    monkeypatch.setattr(sprites_module, '_request', request)
    monkeypatch.setattr(sprites_module.stat, 'S_IMODE', lambda _mode: 0o600)
    SpritesAdapter(token_path).write_file(
        'mm-room-test', 'middleman/room/server.py', b'pass', working_dir='/home/sprite/app'
    )

    url, method, body, content_type, headers = calls[0]
    assert url.startswith(f'{API_BASE}/v1/sprites/mm-room-test/fs/write?')
    assert parse_qs(urlsplit(url).query) == {
        'path': ['middleman/room/server.py'],
        'workingDir': ['/home/sprite/app'],
        'mkdirParents': ['true'],
    }
    assert method == 'PUT'
    assert body == b'pass'
    assert content_type == 'application/octet-stream'
    assert headers == {'Authorization': f'Bearer {token}'}


def test_api_error_response_never_appears_in_adapter_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = 'private-token-in-response-test'
    token_path = write_token(tmp_path / 'sprites_token', token)
    seen_headers: list[dict[str, str] | None] = []

    def request(
        _url: str,
        _method: str,
        *,
        body: bytes | None = None,
        content_type: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, bytes]:
        seen_headers.append(headers)
        return 403, token.encode()

    monkeypatch.setattr(sprites_module, '_request', request)
    monkeypatch.setattr(sprites_module.stat, 'S_IMODE', lambda _mode: 0o600)
    with pytest.raises(AdapterError) as exc_info:
        SpritesAdapter(token_path).destroy_room('mm-room-test')

    assert exc_info.value.args == ('destroy returned 403.',)
    assert token not in str(exc_info.value)
    assert seen_headers == [{'Authorization': f'Bearer {token}'}]


def test_destroy_room_treats_404_as_already_gone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    token_path = write_token(tmp_path / 'sprites_token')
    calls: list[tuple[str, str]] = []

    def request(
        url: str,
        method: str,
        *,
        body: bytes | None = None,
        content_type: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, bytes]:
        calls.append((method, url))
        return 404, b'{"code":"not_found"}'

    monkeypatch.setattr(sprites_module, '_request', request)
    monkeypatch.setattr(sprites_module.stat, 'S_IMODE', lambda _mode: 0o600)
    SpritesAdapter(token_path).destroy_room('mm-room-test')

    assert calls == [('DELETE', f'{API_BASE}/v1/sprites/mm-room-test')]


def test_create_response_cannot_forward_token_as_room_url(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = 'private-token-in-url-response'
    token_path = write_token(tmp_path / 'sprites_token', token)
    monkeypatch.setattr(sprites_module.stat, 'S_IMODE', lambda _mode: 0o600)

    def request(
        _url: str,
        _method: str,
        *,
        body: bytes | None = None,
        content_type: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, bytes]:
        return 201, f'{{"url":"https://room.example/{token}"}}'.encode()

    monkeypatch.setattr(sprites_module, '_request', request)
    with pytest.raises(AdapterError) as exc_info:
        SpritesAdapter(token_path).create_room('mm-room-test')

    assert 'invalid Sprite URL' in str(exc_info.value)
    assert token not in str(exc_info.value)


def test_adapter_rejects_token_file_with_broad_permissions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    token_path = write_token(tmp_path / 'sprites_token')
    monkeypatch.setattr(sprites_module.stat, 'S_IMODE', lambda _mode: 0o644)

    with pytest.raises(AdapterError, match='mode 600'):
        SpritesAdapter(token_path).get_room('mm-room-test')


def test_token_file_missing_error_does_not_include_path_or_value(tmp_path: Path) -> None:
    token_path = tmp_path / 'missing-secret-token-file'

    with pytest.raises(AdapterError) as exc_info:
        SpritesAdapter(token_path).get_room('mm-room-test')

    assert str(token_path) not in str(exc_info.value)
    assert 'missing-secret-token-file' not in str(exc_info.value)
