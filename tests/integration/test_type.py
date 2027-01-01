from __future__ import annotations

import json
import urllib.parse

import pytest

from .conftest import LocalApp
from .test_flow import call, sign_in


def _ticket(app: LocalApp, headers: dict[str, str], room_id: str) -> str:
    status, hdrs, _ = call(
        app, 'GET', f'{app.desk_url}/api/rooms/{room_id}/ticket', headers=headers
    )
    assert status == 302
    return urllib.parse.parse_qs(urllib.parse.urlsplit(str(hdrs['Location'])).query)['t'][0]


def test_typed_input_does_not_call_deepgram(
    local_app: LocalApp,
) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201, body
    created = json.loads(body)
    room_id, sprite_url = created['id'], created['sprite_url']

    ticket = _ticket(app, alice, room_id)
    before = list(app.bundle.deepgram.listen_calls)

    body = json.dumps({'ticket': ticket, 'text': '850,000 a year, pets allowed'}).encode()
    status, _, resp = call(
        app,
        'POST',
        f'{sprite_url}api/type',
        body,
        {'Content-Type': 'application/json'},
    )
    assert status == 200, resp
    data = json.loads(resp)
    assert data['transcript'] == '850,000 a year, pets allowed'
    assert data['amount'] == 850000
    assert 'pets' in data['conditions']
    # Deepgram listen was never called for typed input.
    assert list(app.bundle.deepgram.listen_calls) == before


def test_typed_pinecone_failure_logs_short_redacted_warning(
    local_app: LocalApp, caplog: pytest.LogCaptureFixture
) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201, body
    created = json.loads(body)
    ticket = _ticket(app, alice, created['id'])
    app.bundle.pinecone.fail = True

    secret_text = '850,000 secret-limit'
    with caplog.at_level('WARNING', logger='middleman.room.services'):
        status, _, _ = call(
            app,
            'POST',
            f'{created["sprite_url"]}api/type',
            json.dumps({'ticket': ticket, 'text': secret_text, 'semantic': True}).encode(),
            {'Content-Type': 'application/json'},
        )
    assert status == 200
    warnings = [r.message for r in caplog.records if r.levelname == 'WARNING']
    assert warnings == ['Pinecone suggestions unavailable; using local matches only']
    assert all(secret_text not in w and 'pinecone down' not in w for w in warnings)


def test_typed_pinecone_failure_returns_full_condition_list(
    local_app: LocalApp,
) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201, body
    created = json.loads(body)
    room_id, sprite_url = created['id'], created['sprite_url']

    ticket = _ticket(app, alice, room_id)
    app.bundle.pinecone.fail = True

    body = json.dumps({'ticket': ticket, 'text': '850,000 a year'}).encode()
    status, _, resp = call(
        app,
        'POST',
        f'{sprite_url}api/type',
        body,
        {'Content-Type': 'application/json'},
    )
    assert status == 200, resp
    data = json.loads(resp)
    assert data['transcript'] == '850,000 a year'
    assert data['amount'] == 850000
    # Up to MAX_CONDITIONS returned when Pinecone fails.
    assert len(data['conditions']) == 5


def test_audio_pinecone_failure_keeps_transcript_and_amount(
    local_app: LocalApp,
) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201, body
    created = json.loads(body)
    ticket = _ticket(app, alice, created['id'])
    app.bundle.pinecone.fail = True

    status, _, response = call(
        app,
        'POST',
        f'{created["sprite_url"]}api/hear',
        b'eight hundred and fifty thousand naira, no more',
        {'Content-Type': 'audio/webm', 'X-Ticket': ticket},
    )
    assert status == 200, response
    result = json.loads(response)
    assert result['transcript'] == 'eight hundred and fifty thousand naira, no more'
    assert result['amount'] == 850000
    assert len(result['conditions']) == 5


def test_typed_count_limit(local_app: LocalApp) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201, body
    created = json.loads(body)
    room_id, sprite_url = created['id'], created['sprite_url']

    ticket = _ticket(app, alice, room_id)
    for _ in range(5):
        body = json.dumps({'ticket': ticket, 'text': '850,000'}).encode()
        status, _, _ = call(
            app,
            'POST',
            f'{sprite_url}api/type',
            body,
            {'Content-Type': 'application/json'},
        )
        assert status == 200
    body = json.dumps({'ticket': ticket, 'text': '850,000'}).encode()
    status, _, _ = call(
        app,
        'POST',
        f'{sprite_url}api/type',
        body,
        {'Content-Type': 'application/json'},
    )
    assert status == 429


def test_room_env_receives_pinecone_text_field(local_app: LocalApp) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201, body
    created = json.loads(body)
    sprite_name = f'mm-room-{created["id"]}'
    env = app.sprites.rooms[sprite_name].service['env']
    assert env == {
        'ROOM_ID': created['id'],
        'ROOM_KEY': env['ROOM_KEY'],
        'DESK_URL': app.desk_url,
        'MODE': 'rent',
        'DEEPGRAM_GATEWAY': '',
        'PINECONE_GATEWAY': '',
        'PINECONE_TEXT_FIELD': 'text',
        'PYTHONUNBUFFERED': '1',
    }


def test_default_typing_never_calls_pinecone(local_app: LocalApp) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201, body
    created = json.loads(body)
    ticket = _ticket(app, alice, created['id'])
    text = '1,900 a month, landlord Mr Okafor of 4 Adeola Road, no pets'
    status, _, resp = call(
        app,
        'POST',
        f'{created["sprite_url"]}api/type',
        json.dumps({'ticket': ticket, 'text': text}).encode(),
        {'Content-Type': 'application/json'},
    )
    assert status == 200, resp
    assert 'pets' in json.loads(resp)['conditions']
    assert app.bundle.pinecone.calls == []  # nothing left the room
