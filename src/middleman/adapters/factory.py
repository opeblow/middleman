from __future__ import annotations

from dataclasses import dataclass

from middleman.config import Config

from .base import BoxAdapter, DeepgramAdapter, PineconeAdapter, SpriteAdapter, WorkOSAdapter
from .box import BoxAdapter as RealBoxAdapter
from .deepgram import DeepgramAdapter as RealDeepgramAdapter
from .fakes import (
    FakeBoxAdapter,
    FakeDeepgramAdapter,
    FakePineconeAdapter,
    FakeSpritesAdapter,
    FakeWorkOSAdapter,
)
from .pinecone import PineconeAdapter as RealPineconeAdapter
from .sprites import SpritesAdapter as RealSpritesAdapter
from .workos import WorkOSAdapter as RealWorkOSAdapter


@dataclass
class AdapterBundle:
    sprites: SpriteAdapter
    deepgram: DeepgramAdapter
    pinecone: PineconeAdapter
    box: BoxAdapter
    workos: WorkOSAdapter
    fake_sprites: FakeSpritesAdapter | None = None


def build_adapters(config: Config) -> AdapterBundle:
    if config.mode == 'real':
        return AdapterBundle(
            sprites=RealSpritesAdapter(),
            deepgram=RealDeepgramAdapter(config.deepgram_gateway),
            pinecone=RealPineconeAdapter(config.pinecone_gateway, config.pinecone_text_field),
            box=RealBoxAdapter(config.box_gateway, config.box_folder_id),
            workos=RealWorkOSAdapter(config.workos_client_id, config.workos_authkit_url),
        )
    fake_sprites = FakeSpritesAdapter(config.room_base_url)
    return AdapterBundle(
        sprites=fake_sprites,
        deepgram=FakeDeepgramAdapter(),
        pinecone=FakePineconeAdapter(),
        box=FakeBoxAdapter(),
        workos=FakeWorkOSAdapter(config.desk_url),
        fake_sprites=fake_sprites,
    )
