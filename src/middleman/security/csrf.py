from __future__ import annotations

import hashlib
import hmac
import secrets


def csrf_token(session_user: str, secret: bytes) -> str:
    return hmac.new(secret, f'csrf:{session_user}'.encode(), hashlib.sha256).hexdigest()


def random_csrf_token() -> str:
    return secrets.token_hex(32)


def verify_csrf(expected: str, provided: str) -> bool:
    return bool(expected) and hmac.compare_digest(expected, provided)
