from __future__ import annotations

import json

import pytest

from .conftest import LocalApp
from .test_flow import call, sign_in


@pytest.mark.integration
def test_active_room_endpoint_and_cancel(local_app: LocalApp) -> None:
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
    room_id = json.loads(body)['id']

    status, _, body = call(app, 'GET', f'{app.desk_url}/api/rooms/active', headers=alice)
    assert status == 200
    active = json.loads(body)['room']
    assert active['id'] == room_id
    assert active['is_creator'] is True
    assert active['room_url'].endswith(f'/room/{room_id}')

    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms/{room_id}/cancel',
        headers=alice,
    )
    assert status == 200, body

    status, _, body = call(app, 'GET', f'{app.desk_url}/api/rooms/active', headers=alice)
    assert status == 200
    assert json.loads(body)['room'] is None


@pytest.mark.integration
def test_create_page_contains_active_room_ui(local_app: LocalApp) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    status, _, body = call(app, 'GET', f'{app.desk_url}/create', headers=alice)
    assert status == 200
    assert 'id="active-room"' in body
    assert 'Resume room' in body
    assert 'Cancel room' in body
