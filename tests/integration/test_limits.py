from __future__ import annotations

import json
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import pytest

from middleman.desk.services import ServiceError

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
    carol = sign_in(app, 'carol')
    created = []

    for _ in range(2):
        status, _, body = call(
            app,
            'POST',
            f'{app.desk_url}/api/rooms',
            json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
            {**(alice if len(created) == 0 else bob), 'Content-Type': 'application/json'},
        )
        assert status == 201, f'iteration {len(created)}: {body}'
        created.append(json.loads(body))

    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 409, body

    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**carol, 'Content-Type': 'application/json'},
    )
    assert status == 429, body

    status, _, _ = call(app, 'GET', f'{app.desk_url}/r/{created[0]["id"]}?i=deadbeef', headers=bob)
    assert status == 404 or status == 403


@pytest.mark.integration
def test_cancel_room_requires_creator_session_and_csrf(local_app: LocalApp) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    bob = sign_in(app, 'bob')
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201, body
    created = json.loads(body)
    cancel_url = f'{app.desk_url}/api/rooms/{created["id"]}/cancel'

    status, _, _ = call(app, 'POST', cancel_url, b'{}', bob)
    assert status == 403

    status, _, _ = call(app, 'POST', cancel_url, b'{}', {**alice, 'X-CSRF-Token': 'wrong'})
    assert status == 403

    status, _, body = call(app, 'POST', cancel_url, b'{}', alice)
    assert status == 200, body


@pytest.mark.integration
def test_room_capacity_reservation_is_atomic(local_app: LocalApp) -> None:
    service = local_app.sprites.desk_service
    assert service is not None

    def create(user: str) -> bool:
        try:
            service.create_room('rent', 'tenant', user)
            return True
        except ServiceError as exc:
            assert exc.status == 429
            return False

    with ThreadPoolExecutor(max_workers=6) as pool:
        created = list(pool.map(create, [f'user-{index}' for index in range(6)]))

    assert sum(created) == 2
    assert service.repo.active_count() == 2


@pytest.mark.integration
def test_invite_claim_is_atomic(local_app: LocalApp) -> None:
    service = local_app.sprites.desk_service
    assert service is not None
    room = service.create_room('rent', 'tenant', 'creator')

    def join(user: str) -> bool:
        try:
            service.join(room.id, room.invite, user)
            return True
        except ServiceError as exc:
            assert exc.status in (403, 409)
            return False

    with ThreadPoolExecutor(max_workers=6) as pool:
        joined = list(pool.map(join, [f'joiner-{index}' for index in range(6)]))

    assert sum(joined) == 1
    stored = service.repo.get(room.id)
    assert stored is not None
    assert stored.b_user is not None


@pytest.mark.integration
def test_room_sprite_bundle_is_started_from_app_directory(local_app: LocalApp) -> None:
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
    sprite = app.sprites.rooms[f'mm-room-{room_id}']

    assert sprite.service is not None
    assert sprite.service['dir'] == '/home/sprite/app'
    assert 'SPRITES_API_TOKEN' not in sprite.service['env']
    assert all('sprites_token' not in path for path in sprite.files)
    assert 'middleman/adapters/sprites.py' not in sprite.files
    assert 'middleman/room/server.py' in sprite.files
    assert 'middleman/web/static/assets/speak.webp' in sprite.files
    assert 'middleman/web/static/assets/speak.png' in sprite.files
    assert set(sprite.write_working_dirs.values()) == {'/home/sprite/app'}
    assert 'middleman/desk/routes.py' not in sprite.files
    assert 'middleman/room/room_config.json' in sprite.files


@pytest.mark.integration
def test_room_creation_is_rate_limited_per_user(local_app: LocalApp) -> None:
    service = local_app.sprites.desk_service
    assert service is not None

    for _ in range(5):
        room = service.create_room('rent', 'tenant', 'rate-limited-user')
        service.cancel_room(room.id, 'rate-limited-user')

    with pytest.raises(ServiceError) as error:
        service.create_room('rent', 'tenant', 'rate-limited-user')
    assert error.value.status == 429
