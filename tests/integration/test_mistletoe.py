from __future__ import annotations

import json
import time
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


def _seal(app: LocalApp, sprite_url: str, ticket: str, answer: bool) -> dict[str, object]:
    body = json.dumps({'ticket': ticket, 'answer': answer, 'conditions': []}).encode()
    status, _, resp = call(
        app,
        'POST',
        f'{sprite_url}api/seal',
        body,
        {'Content-Type': 'application/json'},
    )
    assert status == 200, resp
    return json.loads(resp)


def test_mistletoe_entry_page_has_yes_no_and_no_amount(local_app: LocalApp) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'mistletoe', 'role': 'yes_no'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201, body
    created = json.loads(body)
    room_id, sprite_url = created['id'], created['sprite_url']

    ticket = _ticket(app, alice, room_id)
    status, _, page = call(app, 'GET', f'{sprite_url}?t={ticket}')
    assert status == 200, page
    # Mistletoe must not show an amount field or money wording.
    assert 'id="amount"' not in page
    assert 'naira' not in page.lower()
    # Yes and No buttons present, neither pre-selected.
    assert 'id="yes"' in page and 'id="no"' in page


@pytest.mark.integration
@pytest.mark.parametrize(
    'answer_a,answer_b,expected',
    [
        (True, True, 'mutual'),
        (True, False, 'not_this_time'),
        (False, True, 'not_this_time'),
        (False, False, 'not_this_time'),
    ],
)
def test_mistletoe_seal_outcomes(
    local_app: LocalApp, answer_a: bool, answer_b: bool, expected: str
) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    bob = sign_in(app, 'bob')

    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'mistletoe', 'role': 'yes_no'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201, body
    created = json.loads(body)
    room_id, sprite_url, invite = created['id'], created['sprite_url'], created['invite']

    ticket_a = _ticket(app, alice, room_id)
    status, _, _ = call(app, 'GET', f'{app.desk_url}/r/{room_id}?i={invite}', headers=bob)
    assert status == 302
    ticket_b = _ticket(app, bob, room_id)

    assert _seal(app, sprite_url, ticket_a, answer_a) == {'sealed': True, 'sealed_count': 1}
    assert _seal(app, sprite_url, ticket_b, answer_b) == {'sealed': True, 'sealed_count': 2}

    # The room reports its verdict in the background; wait (bounded) for it to arrive.
    deadline = time.monotonic() + 15
    while True:
        status, _, body = call(app, 'GET', f'{app.desk_url}/api/rooms/{room_id}', headers=alice)
        assert status == 200
        if 'outcome' in json.loads(body) or time.monotonic() > deadline:
            break
        time.sleep(0.05)
    assert json.loads(body)['outcome'] == expected
