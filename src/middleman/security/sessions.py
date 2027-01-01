from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time

SESSION_TTL = 7 * 24 * 3600
COOKIE_NAME = 'mm_session'


class SessionError(ValueError):
    pass


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode('ascii')


def _b64d(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + '=' * (-len(text) % 4))


def sign_session(
    user: str,
    secret: bytes,
    *,
    ttl: int = SESSION_TTL,
    now: int | None = None,
    sid: str | None = None,
) -> str:
    issued = int(time.time()) if now is None else now
    session_id = secrets.token_hex(16) if sid is None else sid
    payload = _b64e(
        json.dumps(
            {'user': user, 'exp': issued + ttl, 'sid': session_id}, separators=(',', ':')
        ).encode('utf-8')
    )
    mac = _b64e(hmac.new(secret, payload.encode('ascii'), hashlib.sha256).digest())
    return f'{payload}.{mac}'


def verify_session_claims(token: str, secret: bytes, *, now: int | None = None) -> tuple[str, str]:
    if token.count('.') != 1:
        raise SessionError('malformed')
    payload, signature = token.split('.', 1)
    expected = _b64e(hmac.new(secret, payload.encode('ascii'), hashlib.sha256).digest())
    if not hmac.compare_digest(signature, expected):
        raise SessionError('bad signature')
    try:
        data = json.loads(_b64d(payload))
    except (ValueError, UnicodeDecodeError) as exc:
        raise SessionError('bad payload') from exc
    if not isinstance(data, dict) or set(data) not in ({'user', 'exp'}, {'user', 'exp', 'sid'}):
        raise SessionError('bad fields')
    if (
        not isinstance(data['user'], str)
        or not isinstance(data['exp'], int)
        or isinstance(data['exp'], bool)
    ):
        raise SessionError('bad types')
    sid = data.get('sid', '')
    if not isinstance(sid, str):
        raise SessionError('bad types')
    current = int(time.time()) if now is None else now
    if data['exp'] <= current:
        raise SessionError('expired')
    return data['user'], sid


def verify_session(token: str, secret: bytes, *, now: int | None = None) -> str:
    user, _ = verify_session_claims(token, secret, now=now)
    return user


def cookie_header(token: str, *, secure: bool = True) -> str:
    parts = [
        f'{COOKIE_NAME}={token}',
        'Path=/',
        'HttpOnly',
        'SameSite=Lax',
        f'Max-Age={SESSION_TTL}',
    ]
    if secure:
        parts.append('Secure')
    return '; '.join(parts)


def clear_cookie_header(*, secure: bool = True) -> str:
    parts = [f'{COOKIE_NAME}=', 'Path=/', 'HttpOnly', 'SameSite=Lax', 'Max-Age=0']
    if secure:
        parts.append('Secure')
    return '; '.join(parts)


def read_cookie(cookie_header_value: str, name: str = COOKIE_NAME) -> str | None:
    for chunk in cookie_header_value.split(';'):
        key, _, val = chunk.strip().partition('=')
        if key == name:
            return val
    return None
