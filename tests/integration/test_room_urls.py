from __future__ import annotations

import json
import urllib.parse

import pytest

from .conftest import LocalApp
from .test_flow import call, sign_in


def _api_base(page_url: str) -> str:
    # Mirror the room page JS: const API_BASE = new URL('.', location.href).pathname;
    path = urllib.parse.urlsplit(urllib.parse.urljoin(page_url, '.')).path
    if not path.endswith('/'):
        path += '/'
    return path


def _origin(page_url: str) -> str:
    parsed = urllib.parse.urlsplit(page_url)
    return f'{parsed.scheme}://{parsed.netloc}'


@pytest.mark.integration
def test_room_page_hear_and_seal_use_js_urls(local_app: LocalApp) -> None:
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
    room_id = created['id']

    status, hdrs, _ = call(app, 'GET', f'{app.desk_url}/api/rooms/{room_id}/ticket', headers=alice)
    assert status == 302
    room_entry = str(hdrs['Location'])
    ticket = urllib.parse.parse_qs(urllib.parse.urlsplit(room_entry).query)['t'][0]

    # The browser loads this page; its JS derives API_BASE from location.href.
    status, _, body = call(app, 'GET', room_entry)
    assert status == 200, body
    assert ticket in body
    assert 'joining rent as tenant' in body.lower()
    # Guard: the page must use the location-derived API base (the fix for
    # "Room not found" on the mounted local room page).
    assert "new URL('.', location.href)" in body

    base = _api_base(room_entry)
    origin = _origin(room_entry)

    # "Check what was heard" calls API_BASE + 'api/hear'.
    hear_body = b'850000'
    status, _, resp = call(
        app,
        'POST',
        origin + base + 'api/hear',
        hear_body,
        {'Content-Type': 'text/plain', 'X-Ticket': ticket},
    )
    assert status == 200, resp
    assert 'Room not found' not in resp

    # "Seal it" calls API_BASE + 'api/seal'.
    seal_body = json.dumps({'ticket': ticket, 'amount': 850000, 'conditions': []}).encode()
    status, _, resp = call(
        app,
        'POST',
        origin + base + 'api/seal',
        seal_body,
        {'Content-Type': 'application/json'},
    )
    assert status == 200, resp
    assert 'Room not found' not in resp
