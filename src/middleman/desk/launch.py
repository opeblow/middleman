"""Resolve connector gateways inside mm-desk, then start the desk server."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Callable

_GATEWAYS = {
    'SPRITES_GATEWAY': 'sprites-api',
    'DEEPGRAM_GATEWAY': 'deepgram',
    'PINECONE_GATEWAY': 'pinecone',
    'BOX_GATEWAY': 'box',
}


def connector_gateway(provider: str) -> str:
    """Resolve a connector in the Sprite without exposing its output in logs."""
    result: subprocess.CompletedProcess[str] = subprocess.run(
        ['sprite-env', 'connectors', 'find', provider],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f'Connector lookup failed for {provider}.')
    urls: list[str] = re.findall(r'https?://[^\s\"\'<>]+', result.stdout)
    if not urls:
        raise RuntimeError(f'Connector lookup returned no gateway URL for {provider}.')
    return urls[0].rstrip('.,;)')


def launch(
    *,
    resolve: Callable[[str], str] = connector_gateway,
    replace_process: Callable[[str, list[str], dict[str, str]], object] = os.execvpe,
) -> None:
    env = os.environ.copy()
    for variable, provider in _GATEWAYS.items():
        env[variable] = resolve(provider)
    replace_process(sys.executable, [sys.executable, '-m', 'middleman.desk.server'], env)


def main() -> None:
    try:
        launch()
    except Exception as exc:
        print(f'Desk startup failed: {exc}', file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == '__main__':
    main()
