"""Task runner for The Middleman.

Commands:
  run      desk + room locally against fakes
  test     unit + integration tests
  lint     ruff + mypy
  e2e      Playwright visual tests
  deploy   deploy desk to Sprites (confirmation required)
"""

from __future__ import annotations

import argparse
import runpy
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(_ROOT / 'src'))


def run_lint() -> int:
    return (
        subprocess.run(['ruff', 'check', 'src', 'tests', 'scripts']).returncode
        or subprocess.run(['ruff', 'format', '--check', 'src', 'tests', 'scripts']).returncode
    )


def run_typecheck() -> int:
    return subprocess.run(['mypy', 'src']).returncode


def run_tests() -> int:
    return subprocess.run(['pytest', 'tests/unit', 'tests/integration', '-q']).returncode


def run_e2e() -> int:
    return subprocess.run(['pytest', 'tests/e2e', '-q']).returncode


def run_dev() -> int:
    runpy.run_path(str(_ROOT / 'scripts' / 'local_run.py'), run_name='__main__')
    return 0


def deploy() -> int:
    return subprocess.run(
        [sys.executable, str(_ROOT / 'scripts' / 'deploy_desk.py')], check=False
    ).returncode


def main() -> int:
    parser = argparse.ArgumentParser(prog='tasks.py')
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('run')
    sub.add_parser('test')
    sub.add_parser('lint')
    sub.add_parser('e2e')
    sub.add_parser('deploy')
    args = parser.parse_args()

    if args.command == 'run':
        return run_dev()
    if args.command == 'test':
        return run_tests()
    if args.command == 'lint':
        return run_lint()
    if args.command == 'e2e':
        return run_e2e()
    if args.command == 'deploy':
        return deploy()
    return 1


if __name__ == '__main__':
    sys.exit(main())
