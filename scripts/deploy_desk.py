"""Deploy the desk to a Sprites Sprite. This path is not verified against the real API."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

from middleman.adapters.base import SpriteAdapter
from middleman.adapters.sprites import SpritesAdapter
from middleman.config import Config

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'src' / 'middleman'
DESK_NAME = 'mm-desk'
WORKING_DIR = '/home/sprite/app'


def desk_files() -> dict[str, bytes]:
    """Return the complete Python package, including every desk template and static asset."""
    files: dict[str, bytes] = {}
    for source in sorted(PACKAGE.rglob('*')):
        if source.is_file() and '__pycache__' not in source.parts and source.suffix != '.pyc':
            relative = source.relative_to(PACKAGE).as_posix()
            files[f'middleman/{relative}'] = source.read_bytes()
    return files


def deploy_desk(
    sprites: SpriteAdapter,
    config: Config,
    *,
    confirm: Callable[[str], bool],
    output: Callable[[str], object] = print,
) -> bool:
    """Create mm-desk, upload its runtime package and start its HTTP service."""
    if config.mode != 'real':
        raise RuntimeError('Desk Sprite deployment requires MM_MODE=real.')
    if sprites.get_room(DESK_NAME):
        raise RuntimeError('mm-desk already exists; refusing to overwrite it.')
    output(
        'UNVERIFIED: this Sprites desk deployment path has not been tested against the real API.'
    )
    if not confirm('Create mm-desk, upload the desk application, and start its service?'):
        output('Cancelled; no Sprite was created.')
        return False

    desk_url = sprites.create_room(DESK_NAME)
    for path, data in desk_files().items():
        sprites.write_file(DESK_NAME, path, data, working_dir=WORKING_DIR)

    service_env = {
        'MM_MODE': 'real',
        'MM_SECRET': config.secret.hex(),
        'DESK_URL': desk_url.rstrip('/'),
        'MM_DB_PATH': 'desk.db',
        'SPRITES_GATEWAY': config.sprites_gateway,
        'DEEPGRAM_GATEWAY': config.deepgram_gateway,
        'PINECONE_GATEWAY': config.pinecone_gateway,
        'BOX_GATEWAY': config.box_gateway,
        'WORKOS_CLIENT_ID': config.workos_client_id,
        'WORKOS_AUTHKIT_URL': config.workos_authkit_url,
    }
    sprites.start_service(
        DESK_NAME,
        'desk',
        'python3',
        ['-m', 'middleman.desk.server'],
        WORKING_DIR,
        service_env,
        8765,
    )
    output(f'UNVERIFIED: mm-desk service configured at {desk_url}')
    return True


def main() -> int:
    config = Config.from_env()
    sprites = SpritesAdapter(config.sprites_gateway)

    def ask(message: str) -> bool:
        return input(f'{message} [y/N] ').strip().lower() in {'y', 'yes'}

    try:
        return 0 if deploy_desk(sprites, config, confirm=ask) else 1
    except Exception as exc:
        print(f'Desk Sprite deployment failed: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
