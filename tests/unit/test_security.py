from __future__ import annotations

import pytest

from middleman.security.csrf import csrf_token, verify_csrf
from middleman.security.sessions import (
    clear_cookie_header,
    cookie_header,
    read_cookie,
    sign_session,
    verify_session,
)
from middleman.security.signatures import invite_hash, sign_body, verify_body
from middleman.security.tickets import TicketError, make_ticket, verify_ticket

KEY = b'a' * 32


@pytest.mark.unit
def test_ticket_roundtrip() -> None:
    token = make_ticket('mm-room-abc', 'tenant', 'user-a', KEY, now=1000)
    t = verify_ticket(token, KEY, now=1001)
    assert (t.room, t.role, t.user) == ('mm-room-abc', 'tenant', 'user-a')


@pytest.mark.unit
def test_ticket_expiry() -> None:
    token = make_ticket('mm-room-abc', 'tenant', 'user-a', KEY, now=1000, ttl=60)
    with pytest.raises(TicketError, match='expired'):
        verify_ticket(token, KEY, now=1060)


@pytest.mark.unit
def test_ticket_tamper() -> None:
    token = make_ticket('mm-room-abc', 'tenant', 'user-a', KEY, now=1000)
    tampered = token[:-1] + ('A' if token[-1] != 'A' else 'B')
    with pytest.raises(TicketError, match='bad signature'):
        verify_ticket(tampered, KEY, now=1001)
    with pytest.raises(TicketError):
        verify_ticket(token, b'b' * 32, now=1001)


@pytest.mark.unit
def test_body_signature() -> None:
    body = b'{"room":"r","outcome":"overlap"}'
    sig = sign_body(body, KEY)
    assert verify_body(body, sig, KEY)
    assert not verify_body(body + b' ', sig, KEY)
    assert not verify_body(body, sig, b'b' * 32)


@pytest.mark.unit
def test_invite_hash() -> None:
    h = invite_hash('abc123')
    assert len(h) == 64
    assert h != invite_hash('abc124')


@pytest.mark.unit
def test_session_roundtrip_and_bad() -> None:
    token = sign_session('user-a', KEY, now=1000)
    assert verify_session(token, KEY, now=1001) == 'user-a'
    with pytest.raises(ValueError):
        verify_session(token, KEY, now=1000 + 7 * 24 * 3600)
    with pytest.raises(ValueError):
        verify_session(token + 'x', KEY, now=1001)


@pytest.mark.unit
def test_cookie_security_attributes() -> None:
    header = cookie_header('tok')
    assert 'HttpOnly' in header and 'Secure' in header and 'SameSite=Lax' in header
    assert read_cookie(header) == 'tok'
    assert 'Max-Age=0' in clear_cookie_header()


@pytest.mark.unit
def test_csrf() -> None:
    tok = csrf_token('user-a', KEY)
    assert verify_csrf(tok, tok)
    assert not verify_csrf(tok, 'wrong')
    assert csrf_token('user-b', KEY) != tok
