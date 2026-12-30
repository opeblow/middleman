"""Deploy mm-desk using the Sprites HTTP API (stdlib only, Windows-safe).

No sprite/fly CLI. Uses fakeable HTTP in tests. Never writes the Sprites token
to a local file and never logs token/MM_SECRET values.
"""

from __future__ import annotations

import getpass
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

API_BASE = 'https://api.sprites.dev'
DESK_NAME = 'mm-desk'
WORKING_DIR = '/home/sprite/app'
TOKEN_PATH = '/home/sprite/.mm/sprites_token'
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'src' / 'middleman'

HttpResponse = tuple[int, dict[str, str], bytes]
HttpFunc = Callable[..., HttpResponse]


def _redact(text: str, secrets_to_redact: list[str]) -> str:
    redacted = text
    for secret in secrets_to_redact:
        if secret:
            redacted = redacted.replace(secret, '[REDACTED]')
    return redacted


def _http_request(
    method: str,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
    timeout: float = 30.0,
) -> HttpResponse:
    req = urllib.request.Request(url, data=body, method=method)
    for key, value in (headers or {}).items():
        req.add_header(key, value)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read()


def _json_body(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, separators=(',', ':')).encode('utf-8')


def _parse_json(body: bytes) -> dict[str, Any] | None:
    try:
        data = json.loads(body.decode('utf-8'))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def _api_error_details(body: bytes) -> tuple[str, str]:
    data = _parse_json(body)
    if not data:
        text = body.decode('utf-8', errors='replace').strip()
        return ('', text[:200])
    code = str(data.get('code') or data.get('error') or '')
    message = str(data.get('message') or data.get('detail') or data.get('error_description') or '')
    if not message:
        message = json.dumps(data, separators=(',', ':'))[:200]
    return (code, message)


def _fail(step: str, status: int | None, body: bytes, secrets_to_redact: list[str]) -> RuntimeError:
    code, message = _api_error_details(body)
    safe_message = _redact(message, secrets_to_redact)
    safe_code = _redact(code, secrets_to_redact)
    parts = [f'Step: {step}']
    if status is not None:
        parts.append(f'HTTP status: {status}')
    if safe_code:
        parts.append(f'Code: {safe_code}')
    if safe_message:
        parts.append(f'Message: {safe_message}')
    return RuntimeError(' | '.join(parts))


def _auth_headers(token: str) -> dict[str, str]:
    return {'Authorization': f'Bearer {token}'}


def _required_input(prompt: str, *, reader: Callable[[str], str]) -> str:
    value = reader(prompt).strip()
    if not value:
        raise RuntimeError('A value is required.')
    return value


def _desk_env(
    desk_url: str, workos_client_id: str, workos_authkit_url: str, secret: str
) -> dict[str, str]:
    try:
        secret_bytes = bytes.fromhex(secret)
    except ValueError as exc:
        raise RuntimeError('MM_SECRET must be hex encoded.') from exc
    if len(secret_bytes) < 32:
        raise RuntimeError('MM_SECRET must contain at least 32 bytes.')
    return {
        'MM_MODE': 'real',
        'PYTHONUNBUFFERED': '1',
        'PORT': '8080',
        'MM_SECRET': secret,
        'DESK_URL': desk_url,
        'MM_DB_PATH': 'desk.db',
        'WORKOS_CLIENT_ID': workos_client_id,
        'WORKOS_AUTHKIT_URL': workos_authkit_url,
    }


def _collect_source_files(source: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(source.rglob('*')):
        if not path.is_file():
            continue
        if '__pycache__' in path.parts or path.suffix == '.pyc':
            continue
        files.append(path)
    if not files:
        raise RuntimeError('No desk source files found to upload.')
    return files


def _api_request(
    http: HttpFunc,
    method: str,
    path: str,
    token: str,
    *,
    step: str,
    secrets_to_redact: list[str],
    body: bytes | None = None,
    content_type: str | None = None,
    accept: str | None = None,
    timeout: float = 30.0,
) -> HttpResponse:
    headers = _auth_headers(token)
    if content_type:
        headers['Content-Type'] = content_type
    if accept:
        headers['Accept'] = accept
    try:
        status, resp_headers, resp_body = http(
            method, f'{API_BASE}{path}', headers=headers, body=body, timeout=timeout
        )
    except Exception as exc:
        safe = _redact(str(exc), secrets_to_redact)
        raise RuntimeError(f'Step: {step} | Message: {safe}') from exc
    return status, resp_headers, resp_body


def _get_desk_url(http: HttpFunc, token: str, secrets_to_redact: list[str]) -> str:
    step = 'get desk sprite'
    status, _, body = _api_request(
        http,
        'GET',
        f'/v1/sprites/{DESK_NAME}',
        token,
        step=step,
        secrets_to_redact=secrets_to_redact,
    )
    if status != 200:
        raise _fail(step, status, body, secrets_to_redact)
    data = _parse_json(body) or {}
    url = str(data.get('url') or '').strip()
    if not url:
        raise _fail(
            step, status, b'{"message":"Sprite URL missing from API response"}', secrets_to_redact
        )
    return url


def _ensure_desk_sprite(
    http: HttpFunc,
    token: str,
    *,
    confirm: Callable[[str], bool],
    output: Callable[[str], object],
    secrets_to_redact: list[str],
) -> str:
    step = 'create desk sprite'
    payload = {'name': DESK_NAME, 'url_settings': {'auth': 'public'}}
    status, _, body = _api_request(
        http,
        'POST',
        '/v1/sprites',
        token,
        step=step,
        secrets_to_redact=secrets_to_redact,
        body=_json_body(payload),
        content_type='application/json',
    )
    if status == 201:
        data = _parse_json(body) or {}
        output(f'Desk sprite URL: {data.get("url", "")}')
        output(f'Desk sprite backend: {data.get("backend", "")}')
        url = str(data.get('url') or '').strip()
        if not url:
            return _get_desk_url(http, token, secrets_to_redact)
        return url
    if status != 409:
        raise _fail(step, status, body, secrets_to_redact)

    if not confirm('mm-desk already exists. Reuse it and continue deploy?'):
        raise RuntimeError('Cancelled; existing mm-desk was not reused.')

    step = 'update existing desk sprite'
    status, _, body = _api_request(
        http,
        'PUT',
        f'/v1/sprites/{DESK_NAME}',
        token,
        step=step,
        secrets_to_redact=secrets_to_redact,
        body=_json_body({'url_settings': {'auth': 'public'}}),
        content_type='application/json',
    )
    if status not in (200, 201):
        raise _fail(step, status, body, secrets_to_redact)
    url = _get_desk_url(http, token, secrets_to_redact)
    output(f'Reusing existing desk sprite: {url}')
    return url


def _upload_file(
    http: HttpFunc,
    token: str,
    *,
    local_path: Path,
    remote_path: str,
    step: str,
    secrets_to_redact: list[str],
    mode: str | None = None,
) -> dict[str, Any] | None:
    query: dict[str, str] = {'path': remote_path, 'workingDir': WORKING_DIR, 'mkdirParents': 'true'}
    if mode:
        query['mode'] = mode
    path = f'/v1/sprites/{DESK_NAME}/fs/write?{urllib.parse.urlencode(query)}'
    status, _, body = _api_request(
        http,
        'PUT',
        path,
        token,
        step=step,
        secrets_to_redact=secrets_to_redact,
        body=local_path.read_bytes(),
        content_type='application/octet-stream',
    )
    if status not in (200, 201, 204):
        raise _fail(step, status, body, secrets_to_redact)
    return _parse_json(body)


def _upload_token(
    http: HttpFunc,
    token: str,
    *,
    sprites_token: str,
    secrets_to_redact: list[str],
) -> None:
    query = urllib.parse.urlencode({'path': TOKEN_PATH, 'mode': '0600', 'mkdirParents': 'true'})
    step = 'upload desk token file'
    status, _, body = _api_request(
        http,
        'PUT',
        f'/v1/sprites/{DESK_NAME}/fs/write?{query}',
        token,
        step=step,
        secrets_to_redact=secrets_to_redact,
        body=sprites_token.encode('utf-8'),
        content_type='application/octet-stream',
    )
    if status not in (200, 201, 204):
        raise _fail(step, status, body, secrets_to_redact)
    data = _parse_json(body) or {}
    returned_mode = str(data.get('mode') or '')
    if returned_mode and returned_mode != '0600':
        raise RuntimeError(
            f'Step: {step} | Message: token file mode was {returned_mode}, expected 0600'
        )


def _handle_service_stream(
    lines: list[str], *, step: str, secrets_to_redact: list[str], output: Callable[[str], object]
) -> str:
    saw_error = False
    saw_exit = False
    saw_started = False
    for line in lines:
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except Exception:
            output(_redact(line, secrets_to_redact))
            continue
        if not isinstance(event, dict):
            continue
        etype = str(event.get('type') or '')
        if etype in {'log', 'stdout', 'stderr'}:
            data = str(event.get('data') or '')
            if data:
                output(_redact(data.rstrip(), secrets_to_redact))
        elif etype == 'error':
            saw_error = True
            output(_redact(str(event.get('data') or event), secrets_to_redact))
        elif etype == 'exit':
            saw_exit = True
            exit_code = event.get('exit_code')
            output(f'Service process exited with code {exit_code}.')
        elif etype in {'started', 'running', 'complete'}:
            saw_started = True
    if saw_error or saw_exit:
        raise RuntimeError(f'Step: {step} | Message: service did not start cleanly')
    if saw_started:
        return 'started'
    return 'streamed'


def _start_service(
    http: HttpFunc,
    token: str,
    *,
    env: dict[str, str],
    secrets_to_redact: list[str],
    output: Callable[[str], object],
) -> None:
    step = 'start desk service'
    body = _json_body(
        {
            'cmd': 'python3',
            'args': ['-m', 'middleman.desk.launch'],
            'dir': WORKING_DIR,
            'env': env,
            'http_port': 8080,
        }
    )
    status, headers, resp_body = _api_request(
        http,
        'PUT',
        f'/v1/sprites/{DESK_NAME}/services/http',
        token,
        step=step,
        secrets_to_redact=secrets_to_redact,
        body=body,
        content_type='application/json',
        accept='application/x-ndjson',
        timeout=120.0,
    )
    if status not in (200, 201, 202):
        raise _fail(step, status, resp_body, secrets_to_redact)

    content_type = (headers.get('Content-Type') or headers.get('content-type') or '').lower()
    text = resp_body.decode('utf-8', errors='replace')
    lines = [line for line in text.splitlines() if line.strip()]
    is_ndjson = 'ndjson' in content_type or (
        len(lines) > 1 and all(_parse_json(line.encode('utf-8')) is not None for line in lines)
    )

    if is_ndjson:
        _handle_service_stream(lines, step=step, secrets_to_redact=secrets_to_redact, output=output)
        return

    data = _parse_json(resp_body)
    if data is not None:
        message = str(data.get('message') or data.get('status') or '').lower()
        if 'unchanged' in message or data.get('unchanged') is True:
            # Service already runs this command; restart it to pick up new code/env.
            r_status, r_headers, r_body = _api_request(
                http,
                'POST',
                f'/v1/sprites/{DESK_NAME}/services/http/restart',
                token,
                step='restart desk service',
                secrets_to_redact=secrets_to_redact,
                timeout=120.0,
            )
            if r_status not in (200, 201, 202):
                raise _fail('restart desk service', r_status, r_body, secrets_to_redact)
            r_text = r_body.decode('utf-8', errors='replace')
            r_lines = [line for line in r_text.splitlines() if line.strip()]
            r_ct = (r_headers.get('Content-Type') or r_headers.get('content-type') or '').lower()
            r_ndjson = 'ndjson' in r_ct or (
                len(r_lines) > 1
                and all(_parse_json(line.encode('utf-8')) is not None for line in r_lines)
            )
            if r_ndjson:
                _handle_service_stream(
                    r_lines,
                    step='restart desk service',
                    secrets_to_redact=secrets_to_redact,
                    output=output,
                )
            return
        output(_redact(json.dumps(data, separators=(',', ':'))[:300], secrets_to_redact))
        return

    if text.strip():
        output(_redact(text[:500], secrets_to_redact))


def _report_service_state(
    http: HttpFunc,
    token: str,
    *,
    secrets_to_redact: list[str],
    output: Callable[[str], object],
) -> None:
    try:
        status, _, body = _api_request(
            http,
            'GET',
            f'/v1/sprites/{DESK_NAME}/services/http',
            token,
            step='read desk service state',
            secrets_to_redact=secrets_to_redact,
        )
    except Exception as exc:
        output(_redact(f'Desk service state unavailable: {exc}', secrets_to_redact))
        return
    data = _parse_json(body)
    if data is not None:
        state = str(
            data.get('state') or data.get('status') or json.dumps(data, separators=(',', ':'))
        )
    else:
        state = body.decode('utf-8', errors='replace')
    output(_redact(f'Desk service state (HTTP {status}): {state[:500]}', secrets_to_redact))


def _poll_health(
    http: HttpFunc,
    desk_url: str,
    *,
    token: str,
    secrets_to_redact: list[str],
    output: Callable[[str], object],
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    timeout_seconds: float = 90.0,
) -> None:
    step = 'poll desk health'
    deadline = clock() + timeout_seconds
    last_body: bytes = b''
    while clock() < deadline:
        try:
            status, _, body = http(
                'GET', f'{desk_url.rstrip("/")}/health', headers={}, body=None, timeout=10.0
            )
        except Exception:
            last_status = None
            sleep(2)
            continue
        last_status = status
        last_body = body
        if status == 200:
            output('Desk health check passed.')
            return
        sleep(2)
    _report_service_state(http, token, secrets_to_redact=secrets_to_redact, output=output)
    safe_body = _redact(last_body.decode('utf-8', errors='replace').strip(), secrets_to_redact)[
        :300
    ]
    raise RuntimeError(
        f'Step: {step} | HTTP status: {last_status or "unreachable"} | Message: desk did not become healthy within 90s | Body: {safe_body}'
    )


def deploy_desk(
    *,
    confirm: Callable[[str], bool],
    token_prompt: Callable[[str], str] = getpass.getpass,
    client_id_prompt: Callable[[str], str] = input,
    secret: str | None = None,
    output: Callable[[str], object] = print,
    http: HttpFunc = _http_request,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> bool:
    sprites_token = token_prompt('Sprites API token (hidden input): ').strip()
    if not sprites_token or '\n' in sprites_token or '\r' in sprites_token:
        raise RuntimeError('A valid Sprites API token is required.')
    workos_client_id = _required_input('WORKOS_CLIENT_ID: ', reader=client_id_prompt)
    workos_authkit_url = (os.environ.get('WORKOS_AUTHKIT_URL') or 'https://api.workos.com').strip()
    mm_secret = (
        secret if secret is not None else os.environ.get('MM_SECRET') or ''
    ).strip() or secrets.token_hex(32)

    secrets_to_redact = [sprites_token, mm_secret]
    # Validate secret early.
    _desk_env('https://pending.invalid', workos_client_id, workos_authkit_url, mm_secret)

    if not confirm(
        'Create/update mm-desk, upload app files and token, and start the desk service?'
    ):
        output('Cancelled; no changes were made.')
        return False

    desk_url = _ensure_desk_sprite(
        http, sprites_token, confirm=confirm, output=output, secrets_to_redact=secrets_to_redact
    )

    source_files = _collect_source_files(SOURCE)
    for local_path in source_files:
        rel = local_path.relative_to(SOURCE).as_posix()
        remote = f'middleman/{rel}'
        _upload_file(
            http,
            sprites_token,
            local_path=local_path,
            remote_path=remote,
            step=f'upload {remote}',
            secrets_to_redact=secrets_to_redact,
        )
    output(f'Uploaded {len(source_files)} app files.')

    _upload_token(
        http, sprites_token, sprites_token=sprites_token, secrets_to_redact=secrets_to_redact
    )
    output('Uploaded desk token file with mode 0600.')

    # Delete only the old "desk" service (Sprites 2 default "http" cannot be deleted).
    for old_service in ('desk',):
        try:
            _api_request(
                http,
                'POST',
                f'/v1/sprites/{DESK_NAME}/services/{old_service}/stop',
                sprites_token,
                step=f'stop {old_service} service',
                secrets_to_redact=secrets_to_redact,
                timeout=30.0,
            )
        except Exception:
            pass
        status, _, body = _api_request(
            http,
            'DELETE',
            f'/v1/sprites/{DESK_NAME}/services/{old_service}',
            sprites_token,
            step=f'delete {old_service} service',
            secrets_to_redact=secrets_to_redact,
        )
        if status not in (200, 202, 204, 404):
            raise _fail(f'delete {old_service} service', status, body, secrets_to_redact)
    env = _desk_env(desk_url, workos_client_id, workos_authkit_url, mm_secret)
    _start_service(http, sprites_token, env=env, secrets_to_redact=secrets_to_redact, output=output)

    _poll_health(
        http,
        desk_url,
        token=sprites_token,
        secrets_to_redact=secrets_to_redact,
        output=output,
        sleep=sleep,
        clock=clock,
    )
    output(f'WorkOS redirect URI: {desk_url.rstrip("/")}/auth/callback')
    output(
        'UNVERIFIED: deploy used Sprites HTTP API but was not run against a real account in this environment.'
    )
    return True


def main() -> int:
    try:
        return (
            0
            if deploy_desk(confirm=lambda m: input(f'{m} [y/N] ').strip().lower() in {'y', 'yes'})
            else 1
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
