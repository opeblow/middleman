"""Room cleanup must survive a desk restart: state lives in SQLite, not in memory."""

from __future__ import annotations

import sqlite3

import pytest

from middleman.config import Config
from middleman.desk.repository import Repository
from middleman.desk.services import DeskService, ServiceError

from .conftest import LocalApp
from .test_lifecycle_api import _service


def _fresh_process(app: LocalApp) -> DeskService:
    """A brand new DeskService on the same database file, as after a crash or redeploy."""
    old = _service(app)
    config: Config = old.config
    return DeskService(config, old.adapters, Repository(str(app.db_path)))


def test_verdict_stored_but_destroy_never_ran_is_finished_after_restart(
    local_app: LocalApp, quick_destroy: None
) -> None:
    before = _service(local_app)
    created = before.create_room('rent', 'tenant', 'alice')
    before.repo.update(created.id, outcome='overlap', status='deciding')  # crash right here
    after = _fresh_process(local_app)
    after.sweep()
    row = after.repo.get(created.id)
    assert row is not None and row.destroyed_at is not None
    assert row.room_key == ''  # signing key erased once 404 is confirmed
    assert local_app.sprites.get_room(f'mm-room-{created.id}') is False


def test_half_built_room_is_cleaned_after_restart(local_app: LocalApp, quick_destroy: None) -> None:
    svc = _service(local_app)
    created = svc.create_room('rent', 'tenant', 'alice')
    svc.repo.update(created.id, status='creating')  # crashed while creating...
    with sqlite3.connect(local_app.db_path) as conn:  # ...a long time ago
        conn.execute('UPDATE rooms SET created_at = 1 WHERE id = ?', (created.id,))
    after = _fresh_process(local_app)
    after.sweep()
    row = after.repo.get(created.id)
    assert row is not None and row.destroyed_at is not None


def test_destroy_failed_room_is_retried_after_restart_and_stays_honest(
    local_app: LocalApp, quick_destroy: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    svc = _service(local_app)
    created = svc.create_room('rent', 'tenant', 'alice')
    svc.repo.update(created.id, outcome='overlap', status='destroy_failed')
    monkeypatch.setattr(local_app.sprites, 'get_room', lambda name: True)  # API still says 200
    after = _fresh_process(local_app)
    after.sweep()
    row = after.repo.get(created.id)
    assert row is not None and row.destroyed_at is None  # never claims destroyed without a 404
    assert row.status == 'destroy_failed'
    assert row.room_key != ''  # key kept: the room may still be running


def test_invite_cannot_be_shown_after_restart(local_app: LocalApp) -> None:
    """Invites are stored hashed only; after a restart the desk must refuse, not invent a link."""
    svc = _service(local_app)
    created = svc.create_room('rent', 'tenant', 'alice')
    svc.invites[(created.id, 'alice')] = created.invite
    assert created.id in svc.stored_invite_url(created.id, 'alice')  # works in the same process
    fresh = _fresh_process(local_app)
    with pytest.raises(ServiceError, match='Invite not found'):
        fresh.stored_invite_url(created.id, 'alice')
