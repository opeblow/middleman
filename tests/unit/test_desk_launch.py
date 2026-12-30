from __future__ import annotations

import json
import subprocess

import pytest

from middleman.desk import launch as desk_launch


def test_connector_gateway_uses_sprite_env_when_available(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def run(command: list[str], *, capture_output: bool, text: bool, check: bool, timeout=None):
        calls.append(command)
        return subprocess.CompletedProcess(
            command,
            0,
            stdout=__import__('json').dumps(
                {
                    'candidates': [{'connector': {'setup_url': 'https://fly.io/x'}}],
                    'connector': {
                        'provider': 'deepgram',
                        'gateway_base_url': 'http://sprite.internal/v1/gateway/deepgram/abc',
                    },
                    'match': 'connected',
                }
            ),
            stderr='',
        )

    monkeypatch.setattr(desk_launch.subprocess, 'run', run)
    assert (
        desk_launch.connector_gateway('deepgram')
        == 'http://sprite.internal/v1/gateway/deepgram/abc'
    )
    assert calls == [['sprite-env', 'connectors', 'find', 'deepgram']]


def test_connector_gateway_falls_back_to_gateway_list(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def run(command: list[str], *, capture_output: bool, text: bool, check: bool, timeout=None):
        calls.append(command)
        if command[:3] == ['sprite-env', 'connectors', 'find']:
            return subprocess.CompletedProcess(command, 1, stdout='', stderr='not found')
        return subprocess.CompletedProcess(
            command,
            0,
            stdout=json.dumps(
                {'connections': [{'provider': 'deepgram', 'gateway_base_url': 'https://gw/list'}]}
            ),
            stderr='',
        )

    monkeypatch.setattr(desk_launch.subprocess, 'run', run)
    assert desk_launch.connector_gateway('deepgram') == 'https://gw/list'
    assert calls[0] == ['sprite-env', 'connectors', 'find', 'deepgram']
    assert calls[1] == ['curl', '-sS', 'https://api.sprites.dev/v1/gateway/list']


def test_connector_gateway_names_provider_on_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    def run(command: list[str], *, capture_output: bool, text: bool, check: bool, timeout=None):
        if command[:3] == ['sprite-env', 'connectors', 'find']:
            return subprocess.CompletedProcess(command, 1, stdout='secret', stderr='secret')
        return subprocess.CompletedProcess(command, 1, stdout='secret', stderr='secret')

    monkeypatch.setattr(desk_launch.subprocess, 'run', run)
    with pytest.raises(RuntimeError, match='deepgram') as exc:
        desk_launch.connector_gateway('deepgram')
    assert 'secret' not in str(exc.value)


def test_launch_resolves_gateways_and_replaces_with_desk_server(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv('MM_SECRET', 'sensitive')
    resolved: list[str] = []
    replaced: list[tuple[str, list[str], dict[str, str]]] = []

    def resolve(provider: str) -> str:
        resolved.append(provider)
        return f'https://gateway.example/{provider}'

    def replace(executable: str, args: list[str], env: dict[str, str]) -> None:
        replaced.append((executable, args, env))

    desk_launch.launch(resolve=resolve, replace_process=replace)
    assert resolved == ['deepgram', 'pinecone', 'box']
    assert replaced[0][1] == [desk_launch.sys.executable, '-m', 'middleman.desk.server']
    assert replaced[0][2]['MM_SECRET'] == 'sensitive'
