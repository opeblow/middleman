from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

import pytest
from playwright.sync_api import expect, sync_playwright

from tests.integration.test_flow import call, sign_in

from .conftest import LocalApp


def test_two_browsers_reach_verdict_and_destroyed(local_app: LocalApp) -> None:
    app = local_app
    desk = app.desk_url
    alice = sign_in(app, 'alice')
    bob = sign_in(app, 'bob')

    # Alice creates a room (server-side, like integration tests).
    status, _, body = call(
        app,
        'POST',
        f'{desk}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201, body
    created = json.loads(body)
    room_id = created['id']
    sprite_url = created['sprite_url']
    invite = created['invite']

    status, hdrs, _ = call(app, 'GET', f'{desk}/api/rooms/{room_id}/ticket', headers=alice)
    assert status == 302
    room_entry_a = str(hdrs['Location'])
    ticket_a = urllib.parse.parse_qs(urllib.parse.urlsplit(room_entry_a).query)['t'][0]

    status, hdrs, _ = call(app, 'GET', f'{desk}/r/{room_id}?i={invite}', headers=bob)
    assert status == 302
    room_entry_b = str(hdrs['Location'])
    ticket_b = urllib.parse.parse_qs(urllib.parse.urlsplit(room_entry_b).query)['t'][0]

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx_a = browser.new_context()
        ctx_b = browser.new_context()
        pa = ctx_a.new_page()
        pb = ctx_b.new_page()

        # Both browsers load the landing page.
        pa.goto(desk + '/')
        pb.goto(desk + '/')
        assert 'Two secrets in.' in pa.content()
        assert 'Two secrets in.' in pb.content()

        # Each browser loads its room page and seals.
        pa.goto(room_entry_a)
        pb.goto(room_entry_b)

        for page, ticket, amount in ((pa, ticket_a, 8675309), (pb, ticket_b, 7654321)):
            status_code = page.evaluate(
                """async (args) => {
                    const base = new URL('.', location.href).pathname;
                    const r = await fetch(base + 'api/seal', {
                        method:'POST', headers:{'Content-Type':'application/json'},
                        body: JSON.stringify({ticket: args.ticket, amount: args.amount, conditions: []})
                    });
                    return r.status;
                }""",
                {'ticket': ticket, 'amount': amount},
            )
            assert status_code == 200, status_code

        browser.close()

    # Verify destroyed.
    try:
        urllib.request.urlopen(sprite_url.rstrip('/') + '/health', timeout=5)
        alive = True
    except Exception:
        alive = False
    assert not alive

    status, _, body = call(app, 'GET', f'{desk}/api/rooms/{room_id}', headers=alice)
    assert status == 200
    assert json.loads(body).get('destroyed') is True


def test_reduced_motion_uses_png_still(local_app: LocalApp) -> None:
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(reduced_motion='reduce')
        page.goto(local_app.desk_url + '/')
        expect(page.locator('#i')).to_have_attribute('src', '/static/assets/hero.png')
        browser.close()


@pytest.mark.parametrize(
    ('answer_a', 'answer_b', 'expected'),
    [
        ('Yes', 'Yes', 'mutual'),
        ('Yes', 'No', 'not_this_time'),
        ('No', 'Yes', 'not_this_time'),
        ('No', 'No', 'not_this_time'),
    ],
)
def test_mistletoe_browser_choices_are_explicit(
    local_app: LocalApp, answer_a: str, answer_b: str, expected: str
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

    status, headers, _ = call(
        app, 'GET', f'{app.desk_url}/api/rooms/{room_id}/ticket', headers=alice
    )
    assert status == 302
    entry_a = str(headers['Location'])
    status, headers, _ = call(app, 'GET', f'{app.desk_url}/r/{room_id}?i={invite}', headers=bob)
    assert status == 302
    entry_b = str(headers['Location'])

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page_a = browser.new_page()
        page_b = browser.new_page()
        page_a.goto(entry_a)
        page_b.goto(entry_b)

        assert page_a.locator('#amount').count() == 0
        assert not page_a.locator('#limitInputRow').is_visible()
        assert 'naira' not in page_a.locator('body').inner_text().lower()
        page_a.get_by_role('button', name='Seal it').click()
        assert 'Choose yes or no' in page_a.locator('#msg').inner_text()
        page_a.get_by_role('button', name=answer_a).click()
        page_b.get_by_role('button', name=answer_b).click()
        page_a.get_by_role('button', name='Seal it').click()
        expect(page_a.locator('#msg')).to_contain_text('Sealed.')
        page_b.get_by_role('button', name='Seal it').click()
        expect(page_b.locator('#msg')).to_contain_text('Sealed.')
        browser.close()

    outcome = None
    for _attempt in range(40):
        status, _, result = call(app, 'GET', f'{app.desk_url}/api/rooms/{room_id}', headers=alice)
        assert status == 200
        outcome = json.loads(result).get('outcome')
        if outcome is not None:
            break
        time.sleep(0.1)
    assert outcome == expected
    try:
        urllib.request.urlopen(sprite_url.rstrip('/') + '/health', timeout=5)
        alive = True
    except Exception:
        alive = False
    assert not alive
