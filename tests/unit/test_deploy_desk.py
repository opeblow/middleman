from __future__ import annotations

import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest

from scripts import deploy_desk

_SECRET = 'ab' * 32
_SPRITES_TOKEN = 'single-use-token-fixture'


def set_deploy_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('MM_SECRET', _SECRET)
    monkeypatch.setenv('WORKOS_CLIENT_ID', 'client-id')
    monkeypatch.setenv('WORKOS_AUTHKIT_URL', 'https://auth.example')


class RecordingRunner:
    def __init__(self) -> None:
        self.commands: list[list[str]] = []
        self.uploaded_token: bytes | None = None

    def __call__(
        self,
        command: Sequence[str],
        *,
        capture_output: bool,
        text: bool,
        check: bool,
    ) -> subprocess.CompletedProcess[str]:
        assert capture_output and text and not check
        copied = list(command)
        self.commands.append(copied)
        if copied[1:3] == ['file', 'push'] and copied[-1:] == ['/home/sprite/.mm/sprites_token']:
            local_token_path = Path(copied[-2])
            self.uploaded_token = local_token_path.read_bytes()
        stdout = 'URL: https://mm-desk-org.sprites.app\n' if copied[1:3] == ['url', '-s'] else ''
        return subprocess.CompletedProcess(copied, 0, stdout=stdout, stderr='')


def test_deploy_uses_documented_cli_commands_and_never_prints_secrets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    set_deploy_env(monkeypatch)
    runner = RecordingRunner()
    output: list[str] = []
    prompts: list[str] = []

    def confirm(message: str) -> bool:
        prompts.append(message)
        return True

    prompts_for_token: list[str] = []

    def token_prompt(message: str) -> str:
        prompts_for_token.append(message)
        return _SPRITES_TOKEN

    assert deploy_desk.deploy_desk(
        'sprite',
        confirm=confirm,
        token_prompt=token_prompt,
        runner=runner,
        output=output.append,
    )
    assert prompts
    assert prompts_for_token == ['Sprites API token (hidden input): ']
    assert runner.uploaded_token == _SPRITES_TOKEN.encode()
    assert runner.commands[:6] == [
        ['sprite', 'create', 'mm-desk', '--skip-console'],
        [
            'sprite',
            'file',
            'push',
            '-s',
            'mm-desk',
            '-r',
            '-p',
            str(deploy_desk.SOURCE),
            '/home/sprite/app/',
        ],
        [
            'sprite',
            'file',
            'push',
            '-s',
            'mm-desk',
            '-p',
            runner.commands[2][-2],
            '/home/sprite/.mm/sprites_token',
        ],
        [
            'sprite',
            'exec',
            '-s',
            'mm-desk',
            '--',
            'chmod',
            '600',
            '/home/sprite/.mm/sprites_token',
        ],
        ['sprite', 'url', 'update', '--auth', 'public', '-s', 'mm-desk'],
        ['sprite', 'url', '-s', 'mm-desk'],
    ]
    service = runner.commands[6]
    assert service[:8] == [
        'sprite',
        'exec',
        '-s',
        'mm-desk',
        '--',
        'sprite-env',
        'services',
        'create',
    ]
    assert service[8:] == [
        'desk',
        '--cmd',
        'python3',
        '--args',
        '-m,middleman.desk.launch',
        '--dir',
        '/home/sprite/app',
        '--env',
        (
            f'MM_MODE=real,MM_SECRET={_SECRET},DESK_URL=https://mm-desk-org.sprites.app,'
            'MM_DB_PATH=desk.db,WORKOS_CLIENT_ID=client-id,'
            'WORKOS_AUTHKIT_URL=https://auth.example'
        ),
        '--http-port',
        '8765',
        '--no-stream',
    ]
    all_commands = '\n'.join(' '.join(command) for command in runner.commands)
    assert _SPRITES_TOKEN not in all_commands
    assert _SPRITES_TOKEN not in '\n'.join(output)
    assert _SPRITES_TOKEN not in service[service.index('--env') + 1]
    assert any('UNVERIFIED' in message for message in output)


def test_declining_confirmation_runs_no_cli_command() -> None:
    runner = RecordingRunner()
    output: list[str] = []

    assert not deploy_desk.deploy_desk(
        'sprite', confirm=lambda _message: False, runner=runner, output=output.append
    )
    assert runner.commands == []
    assert output == ['Cancelled; no Sprite was created.']


def test_empty_token_stops_before_cli_or_file_creation() -> None:
    runner = RecordingRunner()

    with pytest.raises(RuntimeError, match='valid Sprites API token'):
        deploy_desk.deploy_desk(
            'sprite',
            confirm=lambda _message: True,
            token_prompt=lambda _message: '',
            runner=runner,
            output=lambda _message: None,
        )
    assert runner.commands == []


def test_cli_failure_does_not_print_cli_output_or_secret(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    set_deploy_env(monkeypatch)
    secret_output = RecordingRunner()

    def failing_runner(
        command: Sequence[str],
        *,
        capture_output: bool,
        text: bool,
        check: bool,
    ) -> subprocess.CompletedProcess[str]:
        secret_output(command, capture_output=capture_output, text=text, check=check)
        return subprocess.CompletedProcess(list(command), 1, stdout=_SECRET, stderr=_SECRET)

    output: list[str] = []
    with pytest.raises(RuntimeError, match='create Sprite'):
        deploy_desk.deploy_desk(
            'sprite',
            confirm=lambda _message: True,
            token_prompt=lambda _message: _SPRITES_TOKEN,
            runner=failing_runner,
            output=output.append,
        )
    assert _SECRET not in '\n'.join(output)


def test_service_env_rejects_invalid_secret_before_spawn(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv('MM_SECRET', 'not-hex')
    monkeypatch.setenv('WORKOS_CLIENT_ID', 'client-id')
    monkeypatch.setenv('WORKOS_AUTHKIT_URL', 'https://auth.example')

    with pytest.raises(RuntimeError, match='MM_SECRET'):
        deploy_desk._service_env('https://mm-desk.example')


def test_missing_cli_does_not_create_sprite(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    monkeypatch.setattr(deploy_desk.shutil, 'which', lambda _name: None)

    assert deploy_desk.main() == 1
    assert 'sprite CLI is not installed' in capsys.readouterr().err
