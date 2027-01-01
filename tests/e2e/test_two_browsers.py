from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from tests.integration.test_flow import call, sign_in

from .conftest import LocalApp, launch_browser


def test_two_browsers_reach_verdict_and_destroyed(local_app: LocalApp, tmp_path: Path) -> None:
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
        browser = launch_browser(pw)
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
        expect(pa.locator('#headline')).to_have_count(1)
        expect(pa.locator('#headline')).to_contain_text('Say your number.')
        expect(pa.locator('#intro')).to_contain_text('Nothing is sealed until you press Seal it.')
        assert (
            pa.locator('body').inner_text().count('Nothing is sealed until you press Seal it.') == 1
        )
        expect(pa.locator('.art')).to_be_visible()
        pa.set_viewport_size({'width': 1440, 'height': 900})
        pa.screenshot(path=str(tmp_path / 'room-entry-desktop.png'), full_page=True)
        pa.set_viewport_size({'width': 390, 'height': 844})
        pa.screenshot(path=str(tmp_path / 'room-entry-mobile.png'), full_page=True)
        for width, height in ((1440, 900), (1024, 768), (390, 844), (360, 800)):
            pa.set_viewport_size({'width': width, 'height': height})
            assert pa.evaluate('document.documentElement.scrollWidth === window.innerWidth')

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
        browser = launch_browser(pw)
        page = browser.new_page(reduced_motion='reduce')
        page.goto(local_app.desk_url + '/')
        expect(page.locator('.step-card img').first).to_have_attribute(
            'src', '/static/assets/speak.png'
        )
        browser.close()


def test_fake_login_is_branded_and_responsive(local_app: LocalApp, tmp_path: Path) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        page.goto(local_app.desk_url + '/auth/login?next=%2Fcreate')
        expect(page.get_by_role('heading', name='Step inside.')).to_be_visible()
        expect(page.get_by_text('LOCAL DEMO ACCESS')).to_be_visible()
        expect(page.get_by_text('does not create a real account')).to_be_visible()
        page.screenshot(path=str(tmp_path / 'fake-login-desktop.png'), full_page=True)
        for width, height in ((1440, 900), (1024, 768), (390, 844), (360, 800)):
            page.set_viewport_size({'width': width, 'height': height})
            assert page.evaluate('document.documentElement.scrollWidth === window.innerWidth')
            expect(page.get_by_label('Choose a demo account name')).to_be_visible()
            expect(page.get_by_role('button', name='Continue to the demo')).to_be_visible()
            if width == 390:
                page.screenshot(path=str(tmp_path / 'fake-login-mobile.png'), full_page=True)
        browser.close()


def test_signed_in_setup_is_responsive_and_usable(local_app: LocalApp, tmp_path: Path) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        page.goto(local_app.desk_url + '/auth/login?next=%2Fcreate')
        page.get_by_label('Choose a demo account name').fill('alice')
        page.get_by_role('button', name='Continue to the demo').click()
        expect(page.get_by_role('heading', name='What are we settling?')).to_be_visible()
        expect(page.get_by_text('SIGNED IN AS')).to_be_visible()
        expect(page.get_by_text('alice', exact=True)).to_be_visible()
        page.get_by_role('button', name='Rent Find a monthly range').click()
        expect(page.get_by_role('heading', name='Choose your role')).to_be_visible()
        page.get_by_role('button', name='Tenant').click()
        expect(page.get_by_role('button', name='Make your computer')).to_be_enabled()
        assert (
            page.locator('#create-button').evaluate(
                'element => getComputedStyle(element).backgroundColor'
            )
            == 'rgb(12, 13, 16)'
        )
        page.screenshot(path=str(tmp_path / 'setup-desktop.png'), full_page=True)
        for width, height in ((1440, 900), (1024, 768), (768, 900), (390, 844), (360, 800)):
            page.set_viewport_size({'width': width, 'height': height})
            assert page.evaluate('document.documentElement.scrollWidth === window.innerWidth')
            expect(page.get_by_role('heading', name='What are we settling?')).to_be_visible()
            expect(page.get_by_role('button', name='Make your computer')).to_be_visible()
            if width == 390:
                page.screenshot(path=str(tmp_path / 'setup-mobile.png'), full_page=True)
        page.goto(local_app.desk_url + '/room/layout-check')
        expect(page.locator('#machine .mc-svg')).to_be_visible()
        for width, height in ((1440, 900), (390, 844), (360, 800)):
            page.set_viewport_size({'width': width, 'height': height})
            assert page.evaluate('document.documentElement.scrollWidth === window.innerWidth')
        browser.close()


def test_signed_out_invitee_can_sign_in_and_reach_room(local_app: LocalApp) -> None:
    app = local_app
    creator = sign_in(app, 'invite-creator')
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**creator, 'Content-Type': 'application/json'},
    )
    assert status == 201, body
    created = json.loads(body)
    invite_url = f'{app.desk_url}/r/{created["id"]}?i={created["invite"]}'

    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page()
        errors: list[str] = []
        page.on(
            'console',
            lambda message: errors.append(message.text) if message.type == 'error' else None,
        )

        response = page.goto(invite_url)
        assert response is not None
        expect(page.get_by_role('heading', name='Step inside.')).to_be_visible()
        policy = response.headers.get('content-security-policy', '')
        assert f"form-action 'self' {app.room_url}" in policy
        assert policy.count('form-action') == 1

        page.get_by_label('Choose a demo account name').fill('invite-joiner')
        page.get_by_role('button', name='Continue to the demo').click()
        expect(page.locator('#headline')).to_be_visible()
        assert page.url.startswith(f'{app.room_url}/r/mm-room-{created["id"]}/')
        assert not any('Content Security Policy' in error for error in errors), errors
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
        browser = launch_browser(pw)
        page_a = browser.new_page()
        page_b = browser.new_page()
        page_a.goto(entry_a)
        page_b.goto(entry_b)
        expect(page_a.locator('.intro .k')).to_have_text('Mistletoe')
        expect(page_b.locator('.intro .k')).to_have_text('Mistletoe')

        for page in (page_a, page_b):
            for width, height in ((1440, 900), (1024, 768), (390, 844), (360, 800)):
                page.set_viewport_size({'width': width, 'height': height})
                assert page.evaluate('document.documentElement.scrollWidth === window.innerWidth')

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
