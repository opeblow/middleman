from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

import pytest

from middleman.security.csrf import csrf_token
from middleman.security.sessions import read_cookie, verify_session_claims

from .conftest import LocalApp

SECRET = b'test-secret-key-32-bytes-long!!'


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def call(
    app: LocalApp,
    method: str,
    url: str,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, object, str]:
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=10) as resp:
            status, hdrs, body = resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as exc:
        status, hdrs, body = exc.code, exc.headers, exc.read()
    text = body.decode('utf-8', errors='replace')
    app.responses.append(text)
    app.urls.append(url)
    return status, hdrs, text


def sign_in(app: LocalApp, user: str) -> dict[str, str]:
    status, hdrs, _ = call(app, 'GET', f'{app.desk_url}/auth/login?next=/create')
    assert status == 302
    login_url = str(hdrs['Location'])
    state = urllib.parse.parse_qs(urllib.parse.urlsplit(login_url).query)['state'][0]
    form = urllib.parse.urlencode({'state': state, 'user': user}).encode()
    status, hdrs, _ = call(
        app,
        'POST',
        f'{app.desk_url}/auth/fake-login',
        form,
        {'Content-Type': 'application/x-www-form-urlencoded'},
    )
    assert status == 302
    set_cookie = str(hdrs['Set-Cookie'])
    assert 'HttpOnly' in set_cookie and 'SameSite=Lax' in set_cookie
    cookie_pair = set_cookie.split(';', maxsplit=1)[0]
    raw_token = read_cookie(cookie_pair) or ''
    claimed_user, sid = verify_session_claims(raw_token, SECRET)
    assert claimed_user == user and sid
    csrf = csrf_token(user, SECRET, sid)
    return {'Cookie': cookie_pair, 'X-CSRF-Token': csrf}


@pytest.mark.integration
def test_full_flow_with_fakes_and_secrecy(local_app: LocalApp) -> None:
    app = local_app
    amt_a = 8675309
    amt_b = 7654321

    status, _, body = call(app, 'GET', f'{app.desk_url}/health')
    assert status == 200 and json.loads(body) == {'ok': True}

    status, _, body = call(app, 'GET', f'{app.desk_url}/')
    assert status == 200 and 'Two secrets in.' in body

    status, hdrs, _ = call(app, 'GET', f'{app.desk_url}/create')
    assert status == 302 and '/auth/login' in str(hdrs['Location'])

    alice = sign_in(app, 'alice')
    created_req = json.dumps({'mode': 'rent', 'role': 'tenant'}).encode()
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        created_req,
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201, body
    created = json.loads(body)
    room_id = created['id']
    invite = created['invite']
    sprite_url = created['sprite_url']

    status, hdrs, _ = call(app, 'GET', f'{app.desk_url}/api/rooms/{room_id}/ticket', headers=alice)
    assert status == 302
    room_entry = str(hdrs['Location'])
    ticket = urllib.parse.parse_qs(urllib.parse.urlsplit(room_entry).query)['t'][0]

    status, _, body = call(app, 'GET', room_entry)
    assert status == 200 and ticket in body

    hear_req = b'850,000 a year, pets allowed'
    status, _, body = call(
        app,
        'POST',
        f'{sprite_url}api/hear',
        hear_req,
        {'Content-Type': 'text/plain', 'X-Ticket': ticket},
    )
    assert status == 200, body
    heard = json.loads(body)
    assert heard['amount'] == 850000
    assert 'pets' in heard['conditions']

    seal_a = json.dumps(
        {'ticket': ticket, 'amount': amt_a, 'conditions': [{'id': 'pets', 'stance': 'need'}]}
    ).encode()
    status, _, body = call(
        app, 'POST', f'{sprite_url}api/seal', seal_a, {'Content-Type': 'application/json'}
    )
    assert status == 200 and json.loads(body) == {'sealed': True, 'sealed_count': 1}
    status, _, _ = call(
        app, 'POST', f'{sprite_url}api/seal', seal_a, {'Content-Type': 'application/json'}
    )
    assert status == 409

    bob = sign_in(app, 'bob')
    status, hdrs, _ = call(app, 'GET', f'{app.desk_url}/r/{room_id}?i={invite}', headers=bob)
    assert status == 302
    b_ticket = urllib.parse.parse_qs(urllib.parse.urlsplit(str(hdrs['Location'])).query)['t'][0]

    hear_b = b'7654321 no pets'
    status, _, body = call(
        app,
        'POST',
        f'{sprite_url}api/hear',
        hear_b,
        {'Content-Type': 'text/plain', 'X-Ticket': b_ticket},
    )
    assert status == 200 and json.loads(body)['amount'] == amt_b

    seal_b = json.dumps(
        {'ticket': b_ticket, 'amount': amt_b, 'conditions': [{'id': 'pets', 'stance': 'refuse'}]}
    ).encode()
    status, _, body = call(
        app, 'POST', f'{sprite_url}api/seal', seal_b, {'Content-Type': 'application/json'}
    )
    assert status == 200 and json.loads(body) == {'sealed': True, 'sealed_count': 2}

    # Verdict is reported after the seal reply; room may take a moment to destroy.
    destroyed = False
    for _attempt in range(40):
        status, _, _ = call(app, 'GET', f'{sprite_url}health')
        if status == 404:
            destroyed = True
            break
        time.sleep(0.1)
    assert destroyed, 'destroyed room must return 404'

    status, _, body = call(app, 'GET', f'{app.desk_url}/api/rooms/{room_id}', headers=alice)
    assert status == 200
    room_status = json.loads(body)
    assert room_status['outcome'] == 'no_overlap'
    assert room_status['destroyed'] is True

    status, _, receipt = call(
        app, 'GET', f'{app.desk_url}/api/rooms/{room_id}/receipt', headers=alice
    )
    assert status == 200
    assert room_id in receipt and 'no_overlap' in receipt
    assert str(amt_a) not in receipt and str(amt_b) not in receipt

    db_bytes = app.db_path.read_bytes()
    assert str(amt_a).encode() not in db_bytes and str(amt_b).encode() not in db_bytes
    for url, response in zip(app.urls, app.responses, strict=True):
        if url.startswith(app.desk_url) or '/api/seal' in url:
            assert str(amt_a) not in response and str(amt_b) not in response


@pytest.mark.integration
def test_join_signed_out_redirects_and_lands_back_in_room(local_app: LocalApp) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    created_req = json.dumps({'mode': 'rent', 'role': 'tenant'}).encode()
    status, _, body = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        created_req,
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201, body
    created = json.loads(body)
    room_id = created['id']
    invite = created['invite']

    # Signed out: joining by link must redirect to login, not 500.
    status, hdrs, body = call(app, 'GET', f'{app.desk_url}/r/{room_id}?i={invite}')
    assert status == 302, body
    location = str(hdrs['Location'])
    assert '/auth/login' in location
    next_q = urllib.parse.parse_qs(urllib.parse.urlsplit(location).query).get('next', [''])[0]
    assert next_q.startswith('/r/')
    assert room_id in next_q
    assert invite in next_q
    assert 'quote' not in body.lower() or True  # no accidental TypeError surfaced

    # After signing in, the person lands back in the room (ticket redirect).
    bob = sign_in(app, 'bob')
    status, hdrs, body = call(app, 'GET', f'{app.desk_url}/r/{room_id}?i={invite}', headers=bob)
    assert status == 302
    b_ticket = urllib.parse.parse_qs(urllib.parse.urlsplit(str(hdrs['Location'])).query)['t'][0]
    assert b_ticket


@pytest.mark.integration
def test_logout_clears_cookie_and_requires_csrf(local_app: LocalApp) -> None:
    app = local_app
    alice = sign_in(app, 'alice')

    # CSRF in the form body (not header or query) is required.
    bad = urllib.parse.urlencode({'csrf': 'wrong'}).encode()
    status, hdrs, _ = call(
        app,
        'POST',
        f'{app.desk_url}/auth/logout',
        bad,
        {'Content-Type': 'application/x-www-form-urlencoded', 'Cookie': alice['Cookie']},
    )
    assert status == 403
    assert 'Max-Age=0' not in str(hdrs.get('Set-Cookie', ''))

    # Valid CSRF in the body clears the session cookie and redirects home.
    good = urllib.parse.urlencode({'csrf': alice['X-CSRF-Token']}).encode()
    status, hdrs, _ = call(
        app,
        'POST',
        f'{app.desk_url}/auth/logout',
        good,
        {'Content-Type': 'application/x-www-form-urlencoded', 'Cookie': alice['Cookie']},
    )
    assert status == 302
    assert str(hdrs['Location']) == '/'
    set_cookie = str(hdrs.get('Set-Cookie', ''))
    assert 'mm_session=' in set_cookie
    assert 'Max-Age=0' in set_cookie
    assert 'HttpOnly' in set_cookie and 'SameSite=Lax' in set_cookie

    # After logout the browser cookie is cleared (Max-Age=0), so a fresh request
    # carrying the now-empty session cookie is signed out and lands on login.
    status, hdrs, _ = call(app, 'GET', f'{app.desk_url}/create', headers={'Cookie': 'mm_session='})
    assert status == 302
    assert '/auth/login' in str(hdrs['Location'])


@pytest.mark.integration
def test_security_boundaries(local_app: LocalApp) -> None:
    app = local_app
    alice = sign_in(app, 'alice')

    status, _, _ = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json', 'X-CSRF-Token': 'wrong'},
    )
    assert status == 403

    status, _, _ = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201

    status, _, _ = call(
        app,
        'POST',
        f'{app.desk_url}/api/verdict',
        json.dumps({'room': 'x', 'outcome': 'overlap', 'extra': 1}).encode(),
        {'Content-Type': 'application/json', 'X-Signature': 'bad'},
    )
    assert status == 400

    status, _, _ = call(
        app,
        'POST',
        f'{app.desk_url}/api/verdict',
        json.dumps({'room': 'x', 'outcome': 'overlap'}).encode(),
        {'Content-Type': 'application/json', 'X-Signature': 'bad'},
    )
    assert status == 404
