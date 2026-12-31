from __future__ import annotations

from middleman.adapters.factory import AdapterBundle
from middleman.adapters.fakes import (
    FakeBoxAdapter,
    FakeDeepgramAdapter,
    FakePineconeAdapter,
    FakeSpritesAdapter,
    FakeWorkOSAdapter,
)
from middleman.config import Config
from middleman.desk.repository import Repository
from middleman.desk.services import DeskService


def make_service(tmp_path):
    config = Config(
        mode='fake',
        desk_url='http://desk.test',
        room_base_url='http://room.test',
        secret=b'test-secret-key-32-bytes-long!!',
        db_path=str(tmp_path / 'desk.db'),
    )
    fake_sprites = FakeSpritesAdapter(config.room_base_url)
    bundle = AdapterBundle(
        sprites=fake_sprites,
        deepgram=FakeDeepgramAdapter(),
        pinecone=FakePineconeAdapter(),
        box=FakeBoxAdapter(),
        workos=FakeWorkOSAdapter(config.desk_url),
        fake_sprites=fake_sprites,
    )
    return DeskService(config, bundle, Repository(config.db_path)), fake_sprites


def test_destroy_room_marks_done_when_sprite_already_gone(tmp_path, monkeypatch):
    service, sprites = make_service(tmp_path)
    created = service.create_room('rent', 'tenant', 'alice')
    row = service.repo.get(created.id)
    assert row is not None

    # simulate sprite already gone (DELETE returned 404 earlier in real life)
    sprites.rooms.pop(row.sprite_name, None)

    # first mark as destroy_failed like production did
    service.repo.update(created.id, status='destroy_failed')

    assert service.destroy_room(created.id) is True
    updated = service.repo.get(created.id)
    assert updated is not None
    assert updated.status == 'done'
    assert updated.destroyed_at is not None
    assert updated.room_key == ''


def test_sweep_recovers_destroy_failed_row_when_sprite_gone(tmp_path):
    service, sprites = make_service(tmp_path)
    created = service.create_room('rent', 'tenant', 'alice')
    row = service.repo.get(created.id)
    assert row is not None
    sprites.rooms.pop(row.sprite_name, None)
    service.repo.update(created.id, status='destroy_failed')

    service.sweep()

    updated = service.repo.get(created.id)
    assert updated is not None
    assert updated.status == 'done'
    assert updated.destroyed_at is not None
