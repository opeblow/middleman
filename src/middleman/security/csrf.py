from __future__ import annotations

import hashlib
import hmac
import secrets


def csrf_token(session_user: str, secret: bytes, session_id: str = '') -> str:
    msg = f'csrf:{session_user}:{session_id}' if session_id else f'csrf:{session_user}'
    return hmac.new(secret, msg.encode(), hashlib.sha256).hexdigest()


def random_csrf_token() -> str:
    return secrets.token_hex(32)


def verify_csrf(expected: str, provided: str) -> bool:
    return bool(expected) and hmac.compare_digest(expected, provided)
