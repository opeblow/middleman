"""The steward acts on its own, explains itself, and its memory survives a restart."""

from __future__ import annotations

import json
import time

import pytest

from middleman.desk.steward import Steward

from .conftest import LocalApp
from .test_flow import sign_in
from .test_lifecycle_api import (
    _FINAL,
    _create,
    _join,
    _post_raw,
    _service,
    _settle,
    _signed,
)
from .test_restart import _fresh_process


def test_journal_tells_the_whole_story_and_holds_no_secret(local_app: LocalApp) -> None:
    alice, bob = sign_in(local_app, 'alice'), sign_in(local_app, 'bob')
    created = _create(local_app, alice, 'salary', 'candidate')
    rid = created['id']
    _join(local_app, created, bob)
    body, sig = _signed(local_app, rid, {'room': rid, 'sealed': 1})
    assert _post_raw(local_app, '/api/progress', body, sig) == 200
    body, sig = _signed(local_app, rid, {'room': rid, 'outcome': 'overlap'})
    assert _post_raw(local_app, '/api/verdict', body, sig) == 200
    status = _settle(local_app, rid, alice, lambda d: d.get('phase') in _FINAL)
    texts = [e['text'] for e in status['journal']]
    assert texts[0].startswith('Room built')
    assert any('Second person joined' in t for t in texts)
    assert any('Seal received: 1 of 2' in t for t in texts)
    assert any('Delete sent' in t for t in texts)
    assert texts[-1].startswith('Sprites API answered 404')  # last thing that happened
    blob = json.dumps(status)
    assert created['invite'] not in blob and 'room_key' not in blob
    assert _service(local_app).repo.get(rid).room_key == ''  # type: ignore[union-attr]


def test_steward_tick_cleans_an_expired_room_with_no_visitor(local_app: LocalApp) -> None:
    svc = _service(local_app)
    created = svc.create_room('rent', 'tenant', 'alice')
    import sqlite3  # noqa: PLC0415

    with sqlite3.connect(local_app.db_path) as conn:
        conn.execute('UPDATE rooms SET expires_at = 1 WHERE id = ?', (created.id,))
    Steward(svc, interval_seconds=60).tick()  # no HTTP request involved
    row = svc.repo.get(created.id)
    assert row is not None and row.destroyed_at is not None
    assert [k for _, k, _ in svc.repo.events(created.id)][-3:] == [
        'expired',
        'delete_sent',
        'verify_404',
    ]


def test_backoff_memory_survives_a_restart(
    local_app: LocalApp, quick_destroy: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    svc = _service(local_app)
    created = svc.create_room('rent', 'tenant', 'alice')
    svc.repo.update(created.id, outcome='overlap', status='deciding')
    calls: list[str] = []
    monkeypatch.setattr(local_app.sprites, 'destroy_room', lambda n: calls.append(n))
    monkeypatch.setattr(local_app.sprites, 'get_room', lambda n: True)  # never 404
    svc.sweep()
    assert len(calls) == 1
    reborn = _fresh_process(local_app)  # in-memory state is gone; the journal is not
    reborn.sweep()
    reborn.sweep()
    assert len(calls) == 1, 'a restart must not make the steward hammer a struggling API'
    failures, last = reborn.repo.failure_info(created.id)
    assert failures == 1 and last is not None and last <= int(time.time())
    assert reborn.repo.get(created.id).destroyed_at is None  # type: ignore[union-attr]
