from __future__ import annotations

import json
import urllib.parse

import pytest

from .conftest import LocalApp
from .test_flow import call, sign_in


@pytest.mark.integration
def test_hear_limits(local_app: LocalApp) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201
    created = json.loads(body)
    room_id, sprite_url = created['id'], created['sprite_url']

    status, hdrs, _ = call(app, 'GET', f'{app.desk_url}/api/rooms/{room_id}/ticket', headers=alice)
    ticket = urllib.parse.parse_qs(urllib.parse.urlsplit(str(hdrs['Location'])).query)['t'][0]

    big = b'x' * ((2 * 1024 * 1024) + 1)
    status, _, _ = call(
        app,
        'POST',
        f'{sprite_url}api/hear',
        big,
        {'Content-Type': 'text/plain', 'X-Ticket': ticket},
    )
    assert status == 413

    small = b'900000 pets ok'
    for _ in range(5):
        status, _, _ = call(
            app,
            'POST',
            f'{sprite_url}api/hear',
            small,
            {'Content-Type': 'text/plain', 'X-Ticket': ticket},
        )
        assert status == 200
    status, _, _ = call(
        app,
        'POST',
        f'{sprite_url}api/hear',
        small,
        {'Content-Type': 'text/plain', 'X-Ticket': ticket},
    )
    assert status == 429


@pytest.mark.integration
def test_invite_and_capacity(local_app: LocalApp) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    bob = sign_in(app, 'bob')
    created = []

    for _ in range(2):
        status, _, body = call(
            app,
            'POST',
            f'{app.desk_url}/api/rooms',
            json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
            {**alice, 'Content-Type': 'application/json'},
        )
        assert status == 201
        created.append(json.loads(body))

    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 429, body

    status, _, _ = call(app, 'GET', f'{app.desk_url}/r/{created[0]["id"]}?i=deadbeef', headers=bob)
    assert status == 404 or status == 403
