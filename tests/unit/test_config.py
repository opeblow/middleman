from __future__ import annotations

import pytest

from middleman.config import Config


def test_real_mode_requires_all_provider_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        'MM_SECRET',
        'DESK_URL',
        'SPRITES_GATEWAY',
        'DEEPGRAM_GATEWAY',
        'PINECONE_GATEWAY',
        'BOX_GATEWAY',
        'WORKOS_CLIENT_ID',
        'WORKOS_AUTHKIT_URL',
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('MM_MODE', 'real')

    with pytest.raises(RuntimeError, match='Missing real-mode settings'):
        Config.from_env()


def test_real_mode_accepts_complete_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = {
        'MM_MODE': 'real',
        'MM_SECRET': 'ab' * 32,
        'DESK_URL': 'https://desk.example',
        'SPRITES_GATEWAY': 'https://sprites.example',
        'DEEPGRAM_GATEWAY': 'https://deepgram.example',
        'PINECONE_GATEWAY': 'https://pinecone.example',
        'BOX_GATEWAY': 'https://box.example',
        'WORKOS_CLIENT_ID': 'client_test',
        'WORKOS_AUTHKIT_URL': 'https://auth.example',
    }
    for name, value in settings.items():
        monkeypatch.setenv(name, value)

    assert Config.from_env().mode == 'real'


def test_invalid_mode_is_not_silently_fake(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('MM_MODE', 'production')

    with pytest.raises(RuntimeError, match='MM_MODE must be fake or real'):
        Config.from_env()
