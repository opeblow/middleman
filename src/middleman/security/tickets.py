from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass

TICKET_TTL = 15 * 60


@dataclass(frozen=True)
class Ticket:
    room: str
    role: str
    user: str
    exp: int
    nonce: str

    def to_dict(self) -> dict[str, str | int]:
        return {
            'room': self.room,
            'role': self.role,
            'user': self.user,
            'exp': self.exp,
            'nonce': self.nonce,
        }


class TicketError(ValueError):
    pass


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode('ascii')


def _b64d(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + '=' * (-len(text) % 4))


def _mac(payload_b64: str, key: bytes) -> str:
    return _b64e(hmac.new(key, payload_b64.encode('ascii'), hashlib.sha256).digest())


def make_ticket(
    room: str,
    role: str,
    user: str,
    key: bytes,
    *,
    ttl: int = TICKET_TTL,
    now: int | None = None,
    nonce: str | None = None,
) -> str:
    issued = int(time.time()) if now is None else now
    ticket = Ticket(
        room=room, role=role, user=user, exp=issued + ttl, nonce=nonce or secrets.token_hex(16)
    )
    payload = _b64e(
        json.dumps(ticket.to_dict(), separators=(',', ':'), sort_keys=True).encode('utf-8')
    )
    return f'{payload}.{_mac(payload, key)}'


def verify_ticket(token: str, key: bytes, *, now: int | None = None) -> Ticket:
    if token.count('.') != 1:
        raise TicketError('malformed')
    payload, signature = token.split('.', 1)
    expected = _mac(payload, key)
    if not hmac.compare_digest(signature, expected):
        raise TicketError('bad signature')
    try:
        data = json.loads(_b64d(payload))
    except (ValueError, UnicodeDecodeError) as exc:
        raise TicketError('bad payload') from exc
    if not isinstance(data, dict) or set(data) != {'room', 'role', 'user', 'exp', 'nonce'}:
        raise TicketError('bad fields')
    if not all(isinstance(data[k], str) for k in ('room', 'role', 'user', 'nonce')):
        raise TicketError('bad types')
    if not isinstance(data['exp'], int) or isinstance(data['exp'], bool):
        raise TicketError('bad expiry')
    current = int(time.time()) if now is None else now
    if data['exp'] <= current:
        raise TicketError('expired')
    return Ticket(
        room=data['room'],
        role=data['role'],
        user=data['user'],
        exp=data['exp'],
        nonce=data['nonce'],
    )
