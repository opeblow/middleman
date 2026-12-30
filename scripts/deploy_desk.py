"""Deploy mm-desk from a laptop with the authenticated Sprites CLI.

UNVERIFIED: the command sequence is covered by fake-backed tests but has not
been run against an authenticated Sprites account.
"""

from __future__ import annotations

import getpass
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'src'
DESK_NAME = 'mm-desk'
WORKING_DIR = '/home/sprite/app'
Runner = Callable[..., subprocess.CompletedProcess[str]]


def _required_env(name: str) -> str:
    value = os.environ.get(name, '').strip()
    if not value:
        raise RuntimeError(f'{name} must be configured before deployment.')
    return value


def _service_env(desk_url: str) -> str:
    secret = _required_env('MM_SECRET')
    try:
        secret_bytes = bytes.fromhex(secret)
    except ValueError as exc:
        raise RuntimeError('MM_SECRET must be hex encoded.') from exc
    if len(secret_bytes) < 32:
        raise RuntimeError('MM_SECRET must contain at least 32 bytes.')

    values = {
        'MM_MODE': 'real',
        'MM_SECRET': secret,
        'DESK_URL': desk_url,
        'MM_DB_PATH': 'desk.db',
        'WORKOS_CLIENT_ID': _required_env('WORKOS_CLIENT_ID'),
        'WORKOS_AUTHKIT_URL': _required_env('WORKOS_AUTHKIT_URL'),
    }
    if any(',' in value for value in values.values()):
        raise RuntimeError('Desk environment values cannot contain commas.')
    return ','.join(f'{key}={value}' for key, value in values.items())


def _sprite_url(output: str) -> str:
    urls = re.findall(r'https?://[^\s\"\'<>]+', output)
    if not urls:
        raise RuntimeError('sprite url did not return a URL.')
    return urls[0].rstrip('.,;)')


def _run_step(
    runner: Runner, cli: str, step: str, args: Sequence[str]
) -> subprocess.CompletedProcess[str]:
    result = runner([cli, *args], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f'{step} failed (exit code {result.returncode}).')
    return result


def deploy_desk(
    cli: str,
    *,
    confirm: Callable[[str], bool],
    token_prompt: Callable[[str], str] = getpass.getpass,
    runner: Runner = subprocess.run,
    output: Callable[[str], object] = print,
) -> bool:
    """Create and configure mm-desk using only the authenticated sprite CLI."""
    if not confirm('Create mm-desk, upload the desk application, and start its service?'):
        output('Cancelled; no Sprite was created.')
        return False

    token = token_prompt('Sprites API token (hidden input): ').strip()
    if not token or '\n' in token or '\r' in token:
        raise RuntimeError('A valid Sprites API token is required.')

    token_path = ''
    created = False
    step = 'create Sprite'
    try:
        with tempfile.NamedTemporaryFile(prefix='mm-desk-sprites-', delete=False) as token_file:
            token_file.write(token.encode('utf-8'))
            token_path = token_file.name
        os.chmod(token_path, 0o600)

        _run_step(runner, cli, step, ['create', DESK_NAME, '--skip-console'])
        created = True

        step = 'upload desk files'
        _run_step(
            runner,
            cli,
            step,
            ['file', 'push', '-s', DESK_NAME, '-r', '-p', str(SOURCE), f'{WORKING_DIR}/'],
        )

        step = 'upload desk-only Sprites token'
        _run_step(
            runner,
            cli,
            step,
            [
                'file',
                'push',
                '-s',
                DESK_NAME,
                '-p',
                token_path,
                '/home/sprite/.mm/sprites_token',
            ],
        )

        step = 'set desk token file permissions'
        _run_step(
            runner,
            cli,
            step,
            [
                'exec',
                '-s',
                DESK_NAME,
                '--',
                'chmod',
                '600',
                '/home/sprite/.mm/sprites_token',
            ],
        )

        step = 'make desk URL public'
        _run_step(runner, cli, step, ['url', 'update', '--auth', 'public', '-s', DESK_NAME])

        step = 'read desk URL'
        info = _run_step(runner, cli, step, ['url', '-s', DESK_NAME])
        desk_url = _sprite_url(info.stdout)

        step = 'start desk service'
        env = _service_env(desk_url)
        _run_step(
            runner,
            cli,
            step,
            [
                'exec',
                '-s',
                DESK_NAME,
                '--',
                'sprite-env',
                'services',
                'create',
                'desk',
                '--cmd',
                'python3',
                '--args',
                '-m,middleman.desk.launch',
                '--dir',
                WORKING_DIR,
                '--env',
                env,
                '--http-port',
                '8765',
                '--no-stream',
            ],
        )
    except Exception as exc:
        if created:
            output(f'Deployment stopped after creating mm-desk during {step}; inspect the Sprite.')
        else:
            output(f'Deployment stopped during {step}; verify mm-desk before retrying.')
        raise RuntimeError(f'Desk deployment failed during {step}.') from exc
    finally:
        if token_path:
            try:
                os.unlink(token_path)
            except OSError:
                pass

    output(f'UNVERIFIED: mm-desk deployment configured at {desk_url}')
    return True


def main() -> int:
    cli = shutil.which('sprite')
    if cli is None:
        print('The sprite CLI is not installed or not on PATH.', file=sys.stderr)
        return 1

    try:
        # Validate local-only settings before asking for confirmation or creating anything.
        _service_env('https://pending.invalid')
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    def ask(message: str) -> bool:
        return input(f'{message} [y/N] ').strip().lower() in {'y', 'yes'}

    try:
        return 0 if deploy_desk(cli, confirm=ask) else 1
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
