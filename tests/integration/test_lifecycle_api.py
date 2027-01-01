from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import pytest

from middleman.desk import services as desk_services
from middleman.desk.repository import RoomRow
from middleman.security.signatures import invite_hash, sign_body

from .conftest import LocalApp
from .test_flow import call, sign_in

JSON = {'Content-Type': 'application/json'}


def _create(
    app: LocalApp, headers: dict[str, str], mode: str = 'rent', role: str = 'tenant'
) -> dict:
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': mode, 'role': role}).encode(),
        {**headers, **JSON},
    )
    assert status == 201, body
    return json.loads(body)


def _join(app: LocalApp, created: dict, headers: dict[str, str]) -> int:
    status, _, _ = call(
        app, 'GET', f'{app.desk_url}/r/{created["id"]}?i={created["invite"]}', headers=headers
    )
    return status


def _status(app: LocalApp, room_id: str, headers: dict[str, str]) -> dict:
    status, _, body = call(app, 'GET', f'{app.desk_url}/api/rooms/{room_id}', headers=headers)
    assert status == 200, body
    return json.loads(body)


def _settle(
    app: LocalApp,
    room_id: str,
    headers: dict[str, str],
    until: Callable[[dict], bool],
    timeout: float = 15.0,
) -> dict:
    """The verdict is acknowledged at once and the room is finalised in the background,
    so wait (bounded) for the state a test wants to assert on."""
    deadline = time.monotonic() + timeout
    while True:
        status = _status(app, room_id, headers)
        if until(status) or time.monotonic() > deadline:
            return status
        time.sleep(0.05)


_FINAL = ('destroyed', 'destroy_failed')


def _service(app: LocalApp) -> desk_services.DeskService:
    assert app.sprites.desk_service is not None
    return app.sprites.desk_service


def _signed(app: LocalApp, room_id: str, payload: dict) -> tuple[bytes, str]:
    row = _service(app).repo.get(room_id)
    assert row is not None
    body = json.dumps(payload, separators=(',', ':')).encode()
    return body, sign_body(body, bytes.fromhex(row.room_key))


def _post_raw(app: LocalApp, path: str, body: bytes, signature: str) -> int:
    status, _, _ = call(
        app, 'POST', f'{app.desk_url}{path}', body, {**JSON, 'X-Signature': signature}
    )
    return status


@pytest.mark.integration
def test_phases_and_signed_seal_progress(local_app: LocalApp) -> None:
    app = local_app
    alice, bob = sign_in(app, 'alice'), sign_in(app, 'bob')
    created = _create(app, alice)
    rid = created['id']
    s = _status(app, rid, alice)
    assert s['phase'] == 'waiting_partner' and s['is_creator'] is True
    assert [x['state'] for x in s['stages']] == ['done', 'active', 'pending', 'pending', 'pending']

    assert _join(app, created, bob) == 302
    assert _status(app, rid, alice)['phase'] == 'sealing'
    assert _status(app, rid, bob)['is_creator'] is False

    body, sig = _signed(app, rid, {'room': rid, 'sealed': 1})
    assert _post_raw(app, '/api/progress', body, sig) == 200
    s = _status(app, rid, alice)
    assert s['sealed_count'] == 1
    assert next(x['label'] for x in s['stages'] if x['id'] == 'sealed') == 'Limits sealed (1 of 2)'

    assert _post_raw(app, '/api/progress', body, 'deadbeef') == 401  # forged
    bad, bad_sig = _signed(app, rid, {'room': rid, 'sealed': 3})
    assert _post_raw(app, '/api/progress', bad, bad_sig) == 400
    assert _post_raw(app, '/api/progress', body, sig) == 200  # replay is harmless
    lower, lower_sig = _signed(app, rid, {'room': rid, 'sealed': 1})
    assert _post_raw(app, '/api/progress', lower, lower_sig) == 200
    assert _status(app, rid, alice)['sealed_count'] == 1  # never goes backwards
    assert _status(app, rid, alice)['phase'] == 'sealing'
    two, two_sig = _signed(app, rid, {'room': rid, 'sealed': 2})
    assert _post_raw(app, '/api/progress', two, two_sig) == 200
    assert _status(app, rid, alice)['phase'] == 'deciding'


@pytest.mark.integration
def test_destroy_failure_is_reported_honestly_and_retry_recovers(
    local_app: LocalApp, quick_destroy: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = local_app
    alice, bob = sign_in(app, 'alice'), sign_in(app, 'bob')
    created = _create(app, alice)
    rid = created['id']
    _join(app, created, bob)
    real_get_room = app.sprites.get_room
    monkeypatch.setattr(
        app.sprites, 'get_room', lambda name: True
    )  # Sprites API keeps answering 200
    monkeypatch.setattr(app.sprites, 'destroy_room', lambda name: None)

    body, sig = _signed(app, rid, {'room': rid, 'outcome': 'overlap'})
    assert _post_raw(app, '/api/verdict', body, sig) == 200
    s = _settle(app, rid, alice, lambda d: d.get('phase') in _FINAL)
    assert s['outcome'] == 'overlap'
    assert s['phase'] == 'destroy_failed'
    assert 'destroyed' not in s  # never claimed
    last = s['stages'][-1]
    assert last['state'] == 'failed' and 'NOT confirmed' in last['label']
    privacy = json.loads(
        call(app, 'GET', f'{app.desk_url}/api/rooms/{rid}/privacy', headers=alice)[2]
    )
    assert privacy['destruction']['state'] == 'failed'

    # retry still fails while the API says 200; CSRF is required
    status, _, _ = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms/{rid}/retry-destroy',
        headers={'Cookie': alice['Cookie']},
    )
    assert status == 403
    status, _, out = call(
        app, 'POST', f'{app.desk_url}/api/rooms/{rid}/retry-destroy', headers=alice
    )
    assert status == 200 and json.loads(out) == {'destroyed': False}

    # the Sprite really goes away -> retry confirms, and only now is it "destroyed"
    monkeypatch.undo()
    app.sprites.destroy_room(_service(app).repo.get(rid).sprite_name)  # type: ignore[union-attr]
    assert real_get_room(_service(app).repo.get(rid).sprite_name) is False  # type: ignore[union-attr]
    status, _, out = call(app, 'POST', f'{app.desk_url}/api/rooms/{rid}/retry-destroy', headers=bob)
    assert status == 200 and json.loads(out) == {'destroyed': True}
    s = _status(app, rid, alice)
    assert s['phase'] == 'destroyed' and s['destroyed'] is True


@pytest.mark.integration
def test_retry_destroy_refused_for_active_room_and_outsiders(local_app: LocalApp) -> None:
    app = local_app
    alice, carol = sign_in(app, 'alice'), sign_in(app, 'carol')
    rid = _create(app, alice)['id']
    status, _, _ = call(app, 'POST', f'{app.desk_url}/api/rooms/{rid}/retry-destroy', headers=alice)
    assert status == 409
    status, _, _ = call(app, 'POST', f'{app.desk_url}/api/rooms/{rid}/retry-destroy', headers=carol)
    assert status == 404
    status, _, _ = call(app, 'GET', f'{app.desk_url}/api/rooms/{rid}/privacy', headers=carol)
    assert status == 404


@pytest.mark.integration
def test_late_verdict_callback_is_not_an_outcome_oracle(local_app: LocalApp) -> None:
    app = local_app
    alice, bob = sign_in(app, 'alice'), sign_in(app, 'bob')
    created = _create(app, alice)
    rid = created['id']
    _join(app, created, bob)
    body, sig = _signed(app, rid, {'room': rid, 'outcome': 'overlap'})
    assert _post_raw(app, '/api/verdict', body, sig) == 200
    assert _settle(app, rid, alice, lambda d: d.get('phase') in _FINAL)['phase'] == 'destroyed'
    # An outsider who knows only the room id tries both outcomes with junk signatures.
    answers = set()
    for outcome in ('overlap', 'no_overlap'):
        junk = json.dumps({'room': rid, 'outcome': outcome}, separators=(',', ':')).encode()
        answers.add(_post_raw(app, '/api/verdict', junk, 'not-a-signature'))
    assert answers == {401}, 'identical refusals: no confirmation of the real outcome'
    # The genuine room can still replay its own callback (idempotent), and a conflicting one is refused.
    assert _post_raw(app, '/api/verdict', body, sig) == 200
    wrong, wrong_sig = _signed(app, rid, {'room': rid, 'outcome': 'no_overlap'})
    assert _post_raw(app, '/api/verdict', wrong, wrong_sig) == 401
    assert _status(app, rid, alice)['outcome'] == 'overlap'


@pytest.mark.integration
def test_privacy_receipt_contents_and_no_secrets(local_app: LocalApp) -> None:
    app = local_app
    alice, bob = sign_in(app, 'alice'), sign_in(app, 'bob')
    created = _create(app, alice)
    rid = created['id']
    _join(app, created, bob)
    body, sig = _signed(app, rid, {'room': rid, 'outcome': 'no_overlap'})
    _post_raw(app, '/api/verdict', body, sig)
    _settle(app, rid, alice, lambda d: d.get('phase') in _FINAL)
    status, _, text = call(app, 'GET', f'{app.desk_url}/api/rooms/{rid}/privacy', headers=bob)
    assert status == 200
    data = json.loads(text)
    assert data['destruction']['state'] == 'confirmed' and data['destruction']['confirmed_at']
    joined = ' '.join(data['not_claimed']).lower()
    for claim in ('end-to-end', 'zero-knowledge', 'cryptographic erasure'):
        assert claim in joined  # stated only as things NOT claimed
    assert 'room_key' not in text and created['invite'] not in text
    assert data['outcome'] == 'no_overlap'
    exposure = ' '.join(data['provider_exposure']).lower()
    # every boundary is named, including the honest limit of amount redaction
    assert 'matched inside the room' in exposure
    assert 'names, places and other words not removed' in exposure
    assert 'deepgram' in exposure and 'box' in exposure and 'sprites' in exposure


@pytest.mark.integration
def test_pair_limit_reaches_the_invitee_as_a_clear_page(local_app: LocalApp) -> None:
    app = local_app
    alice, bob = sign_in(app, 'alice'), sign_in(app, 'bob')
    repo = _service(app).repo
    now = int(time.time())
    for i in range(2):  # two earlier decided rent rooms between the same pair
        repo.insert(
            RoomRow(
                id=f'old{i}',
                sprite_name=f'mm-room-old{i}',
                sprite_url='',
                mode='rent',
                a_role='tenant',
                a_user='alice',
                b_user='bob',
                invite_hash=invite_hash('x'),
                room_key='',
                status='done',
                outcome='no_overlap',
                box_file_id=None,
                created_at=now - 60,
                expires_at=now + 60,
                destroyed_at=now - 30,
            )
        )
    created = _create(app, alice)
    status, _, page = call(
        app, 'GET', f'{app.desk_url}/r/{created["id"]}?i={created["invite"]}', headers=bob
    )
    assert status == 429
    assert 'compared this topic twice today' in page and '<html' in page
    assert _status(app, created['id'], alice)['phase'] == 'waiting_partner'  # B never got in


@pytest.mark.integration
def test_invite_problems_render_a_recovery_page(local_app: LocalApp) -> None:
    app = local_app
    alice, bob, carol = sign_in(app, 'alice'), sign_in(app, 'bob'), sign_in(app, 'carol')
    created = _create(app, alice)
    rid = created['id']
    status, _, page = call(app, 'GET', f'{app.desk_url}/r/{rid}?i=wrong', headers=bob)
    assert status == 403 and 'not valid' in page and 'Start your own room' in page
    assert _join(app, created, bob) == 302
    status, _, page = call(
        app, 'GET', f'{app.desk_url}/r/{rid}?i={created["invite"]}', headers=carol
    )
    assert status == 403 and 'single-use' in page
    status, _, page = call(app, 'POST', f'{app.desk_url}/api/rooms/{rid}/cancel', headers=alice)
    status, _, page = call(
        app, 'GET', f'{app.desk_url}/r/{rid}?i={created["invite"]}', headers=carol
    )
    assert status in (404, 409) or 'invitation' in page.lower()


@pytest.mark.integration
def test_creation_failure_is_clean_and_explained(local_app: LocalApp) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    app.sprites.capacity = 0  # Sprites refuses to make a computer
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, **JSON},
    )
    assert status == 503
    assert 'No limit was stored' in json.loads(body)['message']
    rows = _service(app).repo.all()
    assert [r.status for r in rows] == ['failed'] and rows[0].room_key == ''
    app.sprites.capacity = 2
    assert _create(app, alice)['status'] == 'waiting_a'  # user is not stuck


@pytest.mark.integration
def test_solo_demo_needs_no_account_and_touches_no_state(local_app: LocalApp) -> None:
    app = local_app
    status, hdrs, page = call(app, 'GET', f'{app.desk_url}/demo')
    assert status == 200
    assert 'DEMO DATA' in page and 'simulated' in page.lower()
    assert 'Set-Cookie' not in hdrs  # type: ignore[operator]
    assert 'data-pair-limit="2"' in page
    assert _service(app).repo.all() == []
    for asset in ('rules.js', 'lifecycle.js', 'demo.js'):
        assert call(app, 'GET', f'{app.desk_url}/static/js/{asset}')[0] == 200
    # the demo script must not talk to the network
    script = call(app, 'GET', f'{app.desk_url}/static/js/demo.js')[2]
    for forbidden in ('fetch(', 'XMLHttpRequest', 'sendBeacon', 'WebSocket'):
        assert forbidden not in script


@pytest.mark.integration
def test_half_built_room_is_not_orphaned_when_cleanup_also_fails(
    local_app: LocalApp, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = local_app
    alice = sign_in(app, 'alice')

    def boom(*args: object, **kwargs: object) -> None:
        raise RuntimeError('Sprites API unreachable')

    monkeypatch.setattr(app.sprites, 'start_service', boom)  # creation fails midway
    real_destroy = app.sprites.destroy_room
    monkeypatch.setattr(app.sprites, 'destroy_room', boom)  # ...and so does cleanup
    status, _, _ = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, **JSON},
    )
    assert status == 503
    (row,) = _service(app).repo.all()
    assert row.status == 'destroy_failed', 'must stay on the retry list, not be marked failed'
    assert app.sprites.get_room(row.sprite_name) is True  # the orphan really exists

    monkeypatch.setattr(app.sprites, 'destroy_room', real_destroy)  # API recovers
    _service(app).sweep()
    (row,) = _service(app).repo.all()
    assert row.status == 'done' and row.destroyed_at is not None
    assert app.sprites.get_room(row.sprite_name) is False


@pytest.mark.integration
def test_stuck_room_is_retried_calmly_and_never_in_parallel(
    local_app: LocalApp, quick_destroy: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    svc = _service(local_app)
    created = svc.create_room('rent', 'tenant', 'alice')
    calls: list[str] = []

    def stuck(name: str) -> None:
        calls.append(name)

    monkeypatch.setattr(local_app.sprites, 'destroy_room', stuck)
    monkeypatch.setattr(local_app.sprites, 'get_room', lambda name: True)  # never 404
    svc.repo.update(created.id, outcome='overlap', status='deciding')
    for _ in range(10):  # ten desk requests in a row, each of which sweeps
        svc.sweep()
    assert len(calls) == 1, 'a stuck room must not be hammered on every request'
    assert svc.repo.get(created.id).status == 'destroy_failed'  # type: ignore[union-attr]

    inflight = []
    gate = threading.Event()

    def slow(name: str) -> None:
        inflight.append(name)
        gate.wait(2)

    monkeypatch.setattr(local_app.sprites, 'destroy_room', slow)
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(svc.destroy_room, created.id) for _ in range(4)]
        time.sleep(0.3)
        gate.set()
        results = [f.result() for f in futures]
    assert len(inflight) == 1, 'single-flight: only one destroy call in flight'
    assert results.count(False) >= 3
