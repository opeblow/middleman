from __future__ import annotations

from middleman.config import Config
from scripts.deploy_desk import DESK_NAME, WORKING_DIR, deploy_desk, desk_files


class RecordingSprites:
    def __init__(self, exists: bool = False) -> None:
        self.exists = exists
        self.created: list[str] = []
        self.files: dict[str, bytes] = {}
        self.working_dirs: list[str] = []
        self.service: tuple[str, str, str, list[str], str, dict[str, str], int] | None = None

    def create_room(self, name: str, *, public: bool = True) -> str:
        self.created.append(name)
        return 'https://mm-desk.example'

    def write_file(
        self,
        name: str,
        path: str,
        data: bytes,
        *,
        working_dir: str = '/home/sprite/app',
    ) -> None:
        assert name == DESK_NAME
        self.files[path] = data
        self.working_dirs.append(working_dir)

    def start_service(
        self,
        name: str,
        service: str,
        cmd: str,
        args: list[str],
        directory: str,
        env: dict[str, str],
        http_port: int,
    ) -> None:
        self.service = (name, service, cmd, args, directory, env, http_port)

    def destroy_room(self, name: str) -> None:
        raise AssertionError('deployment must not destroy a Sprite')

    def get_room(self, name: str) -> bool:
        assert name == DESK_NAME
        return self.exists


def real_config() -> Config:
    return Config(
        mode='real',
        desk_url='https://mm-desk.example',
        secret=b's' * 32,
        sprites_gateway='https://sprites-gateway.example',
        deepgram_gateway='https://deepgram-gateway.example',
        pinecone_gateway='https://pinecone-gateway.example',
        box_gateway='https://box-gateway.example',
        workos_client_id='client-id',
        workos_authkit_url='https://auth.example',
    )


def test_desk_bundle_contains_templates_and_all_static_assets() -> None:
    files = desk_files()
    expected = {
        'middleman/web/templates/hero.html',
        'middleman/web/templates/local_login.html',
        'middleman/web/templates/create.html',
        'middleman/web/templates/verdict.html',
        'middleman/web/templates/gone.html',
        'middleman/web/static/css/tokens.css',
        'middleman/web/static/css/flows.css',
        'middleman/web/static/js/app.js',
        'middleman/web/static/js/flows.js',
        'middleman/web/static/js/motion.js',
        'middleman/web/static/assets/hero.webp',
        'middleman/web/static/assets/hero.png',
        'middleman/web/static/assets/speak.webp',
        'middleman/web/static/assets/speak.png',
        'middleman/web/static/assets/verdict.webp',
        'middleman/web/static/assets/verdict.png',
        'middleman/web/static/assets/gone.webp',
        'middleman/web/static/assets/gone.png',
        'middleman/web/static/assets/favicon.svg',
    }
    assert expected <= files.keys()


def test_deploy_uploads_bundle_with_working_dir_and_starts_desk() -> None:
    sprites = RecordingSprites()
    output: list[str] = []
    confirmations: list[str] = []

    def confirm(message: str) -> bool:
        confirmations.append(message)
        return True

    assert deploy_desk(sprites, real_config(), confirm=confirm, output=output.append)
    assert sprites.created == [DESK_NAME]
    assert sprites.files == desk_files()
    assert set(sprites.working_dirs) == {WORKING_DIR}
    assert confirmations
    assert sprites.service == (
        DESK_NAME,
        'desk',
        'python3',
        ['-m', 'middleman.desk.server'],
        WORKING_DIR,
        {
            'MM_MODE': 'real',
            'MM_SECRET': (b's' * 32).hex(),
            'DESK_URL': 'https://mm-desk.example',
            'MM_DB_PATH': 'desk.db',
            'SPRITES_GATEWAY': 'https://sprites-gateway.example',
            'DEEPGRAM_GATEWAY': 'https://deepgram-gateway.example',
            'PINECONE_GATEWAY': 'https://pinecone-gateway.example',
            'BOX_GATEWAY': 'https://box-gateway.example',
            'WORKOS_CLIENT_ID': 'client-id',
            'WORKOS_AUTHKIT_URL': 'https://auth.example',
        },
        8765,
    )
    assert any('UNVERIFIED' in message for message in output)


def test_deploy_cancellation_does_not_create_sprite() -> None:
    sprites = RecordingSprites()

    assert not deploy_desk(
        sprites, real_config(), confirm=lambda _message: False, output=lambda _: None
    )
    assert not sprites.created


def test_deploy_refuses_to_overwrite_existing_desk() -> None:
    sprites = RecordingSprites(exists=True)

    try:
        deploy_desk(sprites, real_config(), confirm=lambda _message: True, output=lambda _: None)
    except RuntimeError as exc:
        assert 'already exists' in str(exc)
    else:
        raise AssertionError('existing desk was not refused')
    assert not sprites.created
