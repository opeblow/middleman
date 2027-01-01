"""A money room is fixed to one currency and period so both people mean the same thing."""

from __future__ import annotations

import json

from .conftest import LocalApp
from .test_flow import call, sign_in
from .test_lifecycle_api import JSON, _service, _status


def _make(app: LocalApp, who: dict[str, str], payload: dict) -> tuple[int, dict]:
    status, _, body = call(
        app, 'POST', f'{app.desk_url}/api/rooms', json.dumps(payload).encode(), {**who, **JSON}
    )
    return status, json.loads(body)


def test_salary_room_is_fixed_to_a_unit_shown_to_the_desk_and_the_room(
    local_app: LocalApp,
) -> None:
    alice = sign_in(local_app, 'alice')
    status, created = _make(
        local_app,
        alice,
        {'mode': 'salary', 'role': 'candidate', 'currency': 'eur', 'period': 'month'},
    )
    assert status == 201, created
    s = _status(local_app, created['id'], alice)
    assert s['unit'] == 'EUR/month' and s['unit_text'] == 'EUR per month'
    # the room page both people land on states the unit next to the amount field
    ticket_url = _service(local_app).ticket_url(created['id'], 'alice')
    _, _, page = call(local_app, 'GET', ticket_url)
    assert 'EUR per month' in page


def test_defaults_and_rejections(local_app: LocalApp) -> None:
    alice = sign_in(local_app, 'alice')
    status, created = _make(local_app, alice, {'mode': 'salary', 'role': 'candidate'})
    assert status == 201
    assert _status(local_app, created['id'], alice)['unit'] == 'USD/year'
    bob = sign_in(local_app, 'bob')
    for bad in (
        {'mode': 'salary', 'role': 'employer', 'currency': 'DOGE'},
        {'mode': 'salary', 'role': 'employer', 'period': 'fortnight'},
        {'mode': 'price', 'role': 'buyer', 'period': 'year'},
    ):
        status, body = _make(local_app, bob, bad)
        assert status == 400, (bad, body)


def test_mistletoe_has_no_unit(local_app: LocalApp) -> None:
    alice = sign_in(local_app, 'alice')
    status, created = _make(local_app, alice, {'mode': 'mistletoe', 'role': 'yes_no'})
    assert status == 201
    assert _status(local_app, created['id'], alice)['unit'] == ''
