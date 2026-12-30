from __future__ import annotations

import subprocess

import pytest

from middleman.desk import launch as desk_launch


def test_connector_gateway_runs_sprite_env_find(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def run(command: list[str], *, capture_output: bool, text: bool, check: bool):
        assert capture_output and text and not check
        calls.append(command)
        return subprocess.CompletedProcess(
            command, 0, stdout='gateway: https://api.sprites.dev/v1/gateway/abc\n', stderr=''
        )

    monkeypatch.setattr(desk_launch.subprocess, 'run', run)

    assert desk_launch.connector_gateway('sprites-api') == 'https://api.sprites.dev/v1/gateway/abc'
    assert calls == [['sprite-env', 'connectors', 'find', 'sprites-api']]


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

    assert resolved == ['sprites-api', 'deepgram', 'pinecone', 'box']
    assert replaced[0][1] == [desk_launch.sys.executable, '-m', 'middleman.desk.server']
    assert replaced[0][2]['SPRITES_GATEWAY'] == 'https://gateway.example/sprites-api'
    assert replaced[0][2]['DEEPGRAM_GATEWAY'] == 'https://gateway.example/deepgram'
    assert replaced[0][2]['PINECONE_GATEWAY'] == 'https://gateway.example/pinecone'
    assert replaced[0][2]['BOX_GATEWAY'] == 'https://gateway.example/box'
    assert replaced[0][2]['MM_SECRET'] == 'sensitive'


def test_connector_lookup_failure_does_not_echo_connector_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = 'connector-secret-value'

    def run(command: list[str], *, capture_output: bool, text: bool, check: bool):
        assert capture_output and text and not check
        return subprocess.CompletedProcess(command, 1, stdout=secret, stderr=secret)

    monkeypatch.setattr(desk_launch.subprocess, 'run', run)

    with pytest.raises(RuntimeError, match='sprites-api') as exc_info:
        desk_launch.connector_gateway('sprites-api')
    assert secret not in str(exc_info.value)
