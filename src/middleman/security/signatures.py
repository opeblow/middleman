from __future__ import annotations

import base64
import hashlib
import hmac


def sign_body(body: bytes, key: bytes) -> str:
    return base64.urlsafe_b64encode(hmac.new(key, body, hashlib.sha256).digest()).decode('ascii')


def verify_body(body: bytes, signature: str, key: bytes) -> bool:
    expected = sign_body(body, key)
    return hmac.compare_digest(signature, expected)


def invite_hash(invite: str) -> str:
    return hashlib.sha256(invite.encode('utf-8')).hexdigest()
