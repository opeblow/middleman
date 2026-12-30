from __future__ import annotations

import json
from urllib.parse import unquote

import pytest

from scripts import deploy_desk

_SECRET = 'ab' * 32
_TOKEN = 'sprites-secret-token'


class FakeHTTP:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []
        self.responses: list[tuple[int, dict[str, str], bytes]] = []

    def push(
        self, status: int, body: dict | str | bytes, headers: dict[str, str] | None = None
    ) -> None:
        if isinstance(body, dict):
            raw = json.dumps(body).encode()
        elif isinstance(body, str):
            raw = body.encode()
        else:
            raw = body
        self.responses.append((status, headers or {}, raw))

    def __call__(self, method: str, url: str, *, headers=None, body=None, timeout=30.0):
        self.calls.append(
            {
                'method': method,
                'url': url,
                'headers': headers or {},
                'body': body,
                'timeout': timeout,
            }
        )
        assert self.responses, f'unexpected call {method} {url}'
        return self.responses.pop(0)


def test_deploy_happy_path_redacts_and_uploads(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('MM_SECRET', raising=False)
    monkeypatch.delenv('WORKOS_AUTHKIT_URL', raising=False)
    monkeypatch.setattr(
        deploy_desk,
        '_collect_source_files',
        lambda _s: [deploy_desk.ROOT / 'src' / 'middleman' / '__init__.py'],
    )
    out: list[str] = []
    fake = FakeHTTP()
    fake.push(201, {'url': 'https://mm-desk.example', 'backend': 'backend-1'})
    fake.push(200, {'ok': True})
    fake.push(200, {'mode': '0600'})
    fake.push(200, {})  # stop desk service
    fake.push(200, {})  # delete desk service
    fake.push(200, {})  # stop http service
    fake.push(200, {})  # delete http service
    fake.push(
        200,
        {},
        headers={'Content-Type': 'application/x-ndjson'},
    )
    fake.responses[-1] = (
        200,
        {'Content-Type': 'application/x-ndjson'},
        b'{"type":"log","data":"starting"}\n{"type":"started"}\n',
    )
    fake.push(200, {'ok': True})

    result = deploy_desk.deploy_desk(
        confirm=lambda _m: True,
        token_prompt=lambda _m: _TOKEN,
        client_id_prompt=lambda _m: 'client-123',
        secret=_SECRET,
        output=out.append,
        http=fake,
        sleep=lambda _s: None,
        clock=(lambda t=[0.0]: t.__setitem__(0, t[0] + 1) or t[0]),
    )
    assert result is True
    assert any('https://mm-desk.example' in line for line in out)
    assert any('backend-1' in line for line in out)
    assert any('https://mm-desk.example/auth/callback' in line for line in out)

    all_text = '\n'.join(out)
    assert _TOKEN not in all_text
    assert _SECRET not in all_text

    methods = [(c['method'], c['url']) for c in fake.calls]
    assert ('POST', 'https://api.sprites.dev/v1/sprites') in methods
    assert any(
        m == 'PUT' and '/fs/write?' in u and 'path=middleman%2F__init__.py' in u for m, u in methods
    )
    token_call = [
        c for c in fake.calls if '/home/sprite/.mm/sprites_token' in unquote(str(c['url']))
    ][0]
    assert 'mode=0600' in str(token_call['url'])
    assert token_call['body'] == _TOKEN.encode()
    service_call = [
        c for c in fake.calls if c['url'].endswith('/services/http') and c['method'] == 'PUT'
    ][0]
    service_body = json.loads(service_call['body'].decode())
    assert service_body['env']['WORKOS_AUTHKIT_URL'] == 'https://api.workos.com'
    assert service_body['env']['MM_SECRET'] == _SECRET
    assert service_body['env']['WORKOS_CLIENT_ID'] == 'client-123'
    assert 'Authorization' in token_call['headers']


def test_existing_sprite_requires_confirmation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(deploy_desk, '_collect_source_files', lambda _s: [])
    fake = FakeHTTP()
    fake.push(409, {'code': 'sprite_exists', 'message': 'exists'})
    out: list[str] = []
    answers = iter([True, False])
    with pytest.raises(RuntimeError, match='existing mm-desk was not reused'):
        deploy_desk.deploy_desk(
            confirm=lambda _m: next(answers),
            token_prompt=lambda _m: _TOKEN,
            client_id_prompt=lambda _m: 'client-123',
            secret=_SECRET,
            output=out.append,
            http=fake,
        )
    assert len(fake.calls) == 1


def test_reuse_existing_sprite_updates_and_gets_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        deploy_desk,
        '_collect_source_files',
        lambda _s: [deploy_desk.ROOT / 'src' / 'middleman' / '__init__.py'],
    )
    fake = FakeHTTP()
    fake.push(409, {'message': 'exists'})
    fake.push(200, {'ok': True})  # PUT update
    fake.push(200, {'url': 'https://mm-desk.example'})  # GET
    fake.push(200, {'ok': True})  # upload file
    fake.push(200, {'mode': '0600'})  # token upload
    fake.push(200, {})  # stop desk service
    fake.push(200, {})  # delete desk service
    fake.push(200, {})  # stop http service
    fake.push(200, {})  # delete http service
    fake.push(200, {}, headers={'Content-Type': 'application/x-ndjson'})
    fake.responses[-1] = (200, {'Content-Type': 'application/x-ndjson'}, b'{"type":"running"}\n')
    fake.push(200, {'ok': True})

    out: list[str] = []
    assert deploy_desk.deploy_desk(
        confirm=lambda _m: True,
        token_prompt=lambda _m: _TOKEN,
        client_id_prompt=lambda _m: 'client-123',
        secret=_SECRET,
        output=out.append,
        http=fake,
        sleep=lambda _s: None,
        clock=(lambda t=[0.0]: t.__setitem__(0, t[0] + 1) or t[0]),
    )
    urls = [c['url'] for c in fake.calls]
    assert 'https://api.sprites.dev/v1/sprites/mm-desk' in urls


def test_failure_redacts_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(deploy_desk, '_collect_source_files', lambda _s: [])
    fake = FakeHTTP()
    fake.push(500, {'code': 'boom', 'message': f'bad {_TOKEN} {_SECRET}'})
    with pytest.raises(RuntimeError) as exc:
        deploy_desk.deploy_desk(
            confirm=lambda _m: True,
            token_prompt=lambda _m: _TOKEN,
            client_id_prompt=lambda _m: 'client-123',
            secret=_SECRET,
            output=lambda _m: None,
            http=fake,
        )
    msg = str(exc.value)
    assert _TOKEN not in msg
    assert _SECRET not in msg
    assert 'HTTP status: 500' in msg
    assert 'boom' in msg


def test_unchanged_service_json_is_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        deploy_desk,
        '_collect_source_files',
        lambda _s: [deploy_desk.ROOT / 'src' / 'middleman' / '__init__.py'],
    )
    fake = FakeHTTP()
    fake.push(201, {'url': 'https://mm-desk.example', 'backend': 'b'})
    fake.push(200, {'ok': True})
    fake.push(200, {'mode': '0600'})
    fake.push(200, {})  # stop desk service
    fake.push(200, {})  # delete desk service
    fake.push(200, {})  # stop http service
    fake.push(200, {})  # delete http service
    fake.push(200, {'status': 'unchanged', 'message': 'service unchanged'})
    with pytest.raises(RuntimeError, match='unchanged'):
        deploy_desk.deploy_desk(
            confirm=lambda _m: True,
            token_prompt=lambda _m: _TOKEN,
            client_id_prompt=lambda _m: 'client-123',
            secret=_SECRET,
            output=lambda _m: None,
            http=fake,
            sleep=lambda _s: None,
            clock=(lambda t=[0.0]: t.__setitem__(0, t[0] + 1) or t[0]),
        )


def test_service_stream_error_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        deploy_desk,
        '_collect_source_files',
        lambda _s: [deploy_desk.ROOT / 'src' / 'middleman' / '__init__.py'],
    )
    fake = FakeHTTP()
    fake.push(201, {'url': 'https://mm-desk.example', 'backend': 'b'})
    fake.push(200, {'ok': True})
    fake.push(200, {'mode': '0600'})
    fake.push(200, {})  # stop desk service
    fake.push(200, {})  # delete desk service
    fake.push(200, {})  # stop http service
    fake.push(200, {})  # delete http service
    fake.push(200, {}, headers={'Content-Type': 'application/x-ndjson'})
    fake.responses[-1] = (
        200,
        {'Content-Type': 'application/x-ndjson'},
        b'{"type":"log","data":"oops"}\n{"type":"error","data":"bad"}\n',
    )
    out: list[str] = []
    with pytest.raises(RuntimeError, match='did not start cleanly'):
        deploy_desk.deploy_desk(
            confirm=lambda _m: True,
            token_prompt=lambda _m: _TOKEN,
            client_id_prompt=lambda _m: 'client-123',
            secret=_SECRET,
            output=out.append,
            http=fake,
            sleep=lambda _s: None,
            clock=(lambda t=[0.0]: t.__setitem__(0, t[0] + 1) or t[0]),
        )
    assert any('oops' in line for line in out)


def test_service_stream_exit_event_fails_and_redacts_logs(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        deploy_desk,
        '_collect_source_files',
        lambda _s: [deploy_desk.ROOT / 'src' / 'middleman' / '__init__.py'],
    )
    fake = FakeHTTP()
    fake.push(201, {'url': 'https://mm-desk.example', 'backend': 'b'})
    fake.push(200, {'ok': True})
    fake.push(200, {'mode': '0600'})
    fake.push(200, {})  # stop desk service
    fake.push(200, {})  # delete desk service
    fake.push(200, {})  # stop http service
    fake.push(200, {})  # delete http service
    fake.push(200, {}, headers={'Content-Type': 'application/x-ndjson'})
    log = f'failed using {_TOKEN} and {_SECRET}'
    fake.responses[-1] = (
        200,
        {'Content-Type': 'application/x-ndjson'},
        (
            json.dumps({'type': 'log', 'data': log})
            + '\n'
            + json.dumps({'type': 'exit', 'exit_code': 1})
            + '\n'
        ).encode(),
    )
    out: list[str] = []
    with pytest.raises(RuntimeError, match='did not start cleanly'):
        deploy_desk.deploy_desk(
            confirm=lambda _m: True,
            token_prompt=lambda _m: _TOKEN,
            client_id_prompt=lambda _m: 'client-123',
            secret=_SECRET,
            output=out.append,
            http=fake,
            sleep=lambda _s: None,
            clock=(lambda t=[0.0]: t.__setitem__(0, t[0] + 1) or t[0]),
        )
    assert any('[REDACTED]' in line for line in out)
    assert all(_TOKEN not in line and _SECRET not in line for line in out)


def test_service_stream_prints_stdout_stderr_and_error_redacted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        deploy_desk,
        '_collect_source_files',
        lambda _s: [deploy_desk.ROOT / 'src' / 'middleman' / '__init__.py'],
    )
    fake = FakeHTTP()
    fake.push(201, {'url': 'https://mm-desk.example', 'backend': 'b'})
    fake.push(200, {'ok': True})
    fake.push(200, {'mode': '0600'})
    fake.push(200, {})  # stop desk service
    fake.push(200, {})  # delete desk service
    fake.push(200, {})  # stop http service
    fake.push(200, {})  # delete http service
    fake.push(200, {}, headers={'Content-Type': 'application/x-ndjson'})
    events = [
        {'type': 'stdout', 'data': f'stdout line with {_TOKEN}'},
        {'type': 'stderr', 'data': f'Traceback with {_SECRET}'},
        {'type': 'error', 'data': f'error reason {_TOKEN}'},
    ]
    fake.responses[-1] = (
        200,
        {'Content-Type': 'application/x-ndjson'},
        ('\n'.join(json.dumps(e) for e in events) + '\n').encode(),
    )
    out: list[str] = []
    with pytest.raises(RuntimeError, match='did not start cleanly'):
        deploy_desk.deploy_desk(
            confirm=lambda _m: True,
            token_prompt=lambda _m: _TOKEN,
            client_id_prompt=lambda _m: 'client-123',
            secret=_SECRET,
            output=out.append,
            http=fake,
            sleep=lambda _s: None,
            clock=(lambda t=[0.0]: t.__setitem__(0, t[0] + 1) or t[0]),
        )
    joined = '\n'.join(out)
    assert 'stdout line with [REDACTED]' in joined
    assert 'Traceback with [REDACTED]' in joined
    assert 'error reason [REDACTED]' in joined
    assert _TOKEN not in joined
    assert _SECRET not in joined


def test_failed_health_poll_reports_service_state_redacted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        deploy_desk,
        '_collect_source_files',
        lambda _s: [deploy_desk.ROOT / 'src' / 'middleman' / '__init__.py'],
    )
    fake = FakeHTTP()
    fake.push(201, {'url': 'https://mm-desk.example', 'backend': 'b'})
    fake.push(200, {'ok': True})
    fake.push(200, {'mode': '0600'})
    fake.push(200, {})  # stop desk service
    fake.push(200, {})  # delete desk service
    fake.push(200, {})  # stop http service
    fake.push(200, {})  # delete http service
    fake.push(200, {'type': 'started'}, headers={'Content-Type': 'application/x-ndjson'})
    fake.push(503, b'{}')
    fake.push(200, {'state': f'exited with {_TOKEN} and {_SECRET}'})
    out: list[str] = []
    times = iter([0.0, 0.0, 200.0])
    with pytest.raises(RuntimeError, match='did not become healthy within 90s'):
        deploy_desk.deploy_desk(
            confirm=lambda _m: True,
            token_prompt=lambda _m: _TOKEN,
            client_id_prompt=lambda _m: 'client-123',
            secret=_SECRET,
            output=out.append,
            http=fake,
            sleep=lambda _s: None,
            clock=lambda: next(times),
        )
    joined = '\n'.join(out)
    assert 'Desk service state (HTTP 200):' in joined
    assert '[REDACTED]' in joined
    assert _TOKEN not in joined
    assert _SECRET not in joined
    assert any(
        c['method'] == 'GET'
        and c['url'] == 'https://api.sprites.dev/v1/sprites/mm-desk/services/http'
        for c in fake.calls
    )
