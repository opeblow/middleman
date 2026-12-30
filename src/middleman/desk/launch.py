"""Resolve connector gateways inside mm-desk, then start the desk server."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Callable

_GATEWAYS = {
    'DEEPGRAM_GATEWAY': 'deepgram',
    'PINECONE_GATEWAY': 'pinecone',
    'BOX_GATEWAY': 'box',
}
_TIMEOUT = 20


def _gateway_from_sprite_env(provider: str) -> str | None:
    try:
        result = subprocess.run(
            ['sprite-env', 'connectors', 'find', provider],
            capture_output=True,
            text=True,
            check=False,
            timeout=_TIMEOUT,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or data.get('match') != 'connected':
        return None
    connector = data.get('connector')
    if not isinstance(connector, dict) or connector.get('provider') != provider:
        return None
    gateway = str(connector.get('gateway_base_url') or '').strip()
    return gateway.rstrip('/') or None


def _gateway_from_api_list(provider: str) -> str:
    try:
        result = subprocess.run(
            ['curl', '-sS', 'https://api.sprites.dev/v1/gateway/list'],
            capture_output=True,
            text=True,
            check=False,
            timeout=_TIMEOUT,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f'Connector lookup failed for {provider}.') from exc
    if result.returncode != 0:
        raise RuntimeError(f'Connector lookup failed for {provider}.')
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f'Connector lookup returned invalid data for {provider}.') from exc
    for conn in data.get('connections', []):
        if conn.get('provider') == provider:
            value = str(conn.get('gateway_base_url', '')).strip()
            if value:
                return value.rstrip('/')
    raise RuntimeError(f'Connector lookup failed for {provider}.')


def connector_gateway(provider: str) -> str:
    """Resolve a connector without exposing connector output in logs."""
    gateway = _gateway_from_sprite_env(provider)
    if gateway:
        return gateway
    return _gateway_from_api_list(provider)


def launch(
    *,
    resolve: Callable[[str], str] = connector_gateway,
    replace_process: Callable[[str, list[str], dict[str, str]], object] = os.execvpe,
) -> None:
    env = os.environ.copy()
    for variable, provider in _GATEWAYS.items():
        try:
            env[variable] = resolve(provider)
        except Exception:
            print(f'{provider} failed', flush=True)
            raise
        print(f'{provider} ok', flush=True)
    replace_process(sys.executable, [sys.executable, '-m', 'middleman.desk.server'], env)


def main() -> None:
    try:
        launch()
    except Exception as exc:
        print(f'Desk startup failed: {exc}', file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == '__main__':
    main()
