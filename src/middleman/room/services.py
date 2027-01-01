from __future__ import annotations

import json
import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from middleman.adapters.base import DeepgramAdapter, PineconeAdapter
from middleman.domain.amounts import AmountError, parse_amount
from middleman.domain.conditions import (
    MODES,
    condition_ids,
    conditions_for,
    match_conditions,
    suggest_conditions,
)
from middleman.domain.redaction import redact_amounts
from middleman.domain.rules import (
    Mode,
    MoneyOffer,
    Stance,
    YesNoOffer,
    decide_mistletoe,
    decide_money,
)
from middleman.security.signatures import sign_body
from middleman.security.tickets import Ticket, verify_ticket

from .state import RoomState, SideState, StateStore

MAX_HEAR_CALLS = 5
MAX_CONDITIONS = 5
MAX_TYPED_CALLS = 5

_log = logging.getLogger(__name__)


class RoomError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


@dataclass(frozen=True)
class RoomConfig:
    room_id: str
    room_key: bytes
    mode: Mode
    a_role: str
    b_role: str
    unit: str = ''


class RoomService:
    def __init__(
        self,
        config: RoomConfig,
        store: StateStore,
        deepgram: DeepgramAdapter,
        pinecone: PineconeAdapter,
        send_verdict: Callable[[bytes, str], None],
        send_progress: Callable[[bytes, str], None] | None = None,
    ) -> None:
        self.send_progress = send_progress
        self.config = config
        self.store = store
        self.deepgram = deepgram
        self.pinecone = pinecone
        self.send_verdict = send_verdict
        self._lock = threading.Lock()
        self._report_started = False

    def _ticket(self, token: str) -> Ticket:
        try:
            ticket = verify_ticket(token, self.config.room_key)
        except ValueError as exc:
            raise RoomError(401, 'Invalid ticket') from exc
        if ticket.room != self.config.room_id:
            raise RoomError(403, 'Wrong room')
        if ticket.role not in (self.config.a_role, self.config.b_role) or not ticket.user:
            raise RoomError(403, 'Ticket role or participant is invalid')
        return ticket

    def _side(self, state: RoomState, ticket: Ticket) -> tuple[str, SideState]:
        if self.config.a_role != self.config.b_role:
            if ticket.role == self.config.a_role:
                return 'a', state.a
            return 'b', state.b
        # Roles identical (mistletoe): assign side by user, first-come first-served
        if state.a.user == ticket.user:
            return 'a', state.a
        if state.b.user == ticket.user:
            return 'b', state.b
        if not state.a.sealed:
            state.a.user = ticket.user
            return 'a', state.a
        if not state.b.sealed:
            state.b.user = ticket.user
            return 'b', state.b
        raise RoomError(409, 'Room is full')

    def _suggest(self, mode: Mode, text: str, semantic: bool = False) -> list[str]:
        """Local matching always; Pinecone only if the person explicitly opted in.

        Redaction removes amounts, not names or places, so the default sends
        nothing to any third party.
        """
        local = match_conditions(mode, text)[:MAX_CONDITIONS]
        if not semantic:
            return local or [c.id for c in conditions_for(mode)][:MAX_CONDITIONS]
        try:
            matches = self.pinecone.suggest(mode, redact_amounts(text))
            remote = suggest_conditions(mode, matches)
        except Exception:
            _log.warning('Pinecone suggestions unavailable; using local matches only')
            return local or [c.id for c in conditions_for(mode)][:MAX_CONDITIONS]
        merged = list(dict.fromkeys([*local, *remote]))
        return merged[:MAX_CONDITIONS]

    def hear(
        self,
        token: str,
        audio: bytes,
        content_type: str | None = None,
        semantic: bool = False,
    ) -> dict[str, object]:
        ticket = self._ticket(token)
        with self._lock:
            state = self.store.load()
            side, _ = self._side(state, ticket)
            if state.hear_calls.get(side, 0) >= MAX_HEAR_CALLS:
                raise RoomError(429, 'Too many hear requests')
            state.hear_calls[side] = state.hear_calls.get(side, 0) + 1
            self.store.save(state)
        transcript = self.deepgram.listen(audio, content_type)
        conditions = self._suggest(self.config.mode, transcript, semantic)
        try:
            amount: int | None = parse_amount(transcript)
        except AmountError:
            amount = None
        return {
            'transcript': transcript,
            'amount': amount,
            'conditions': conditions,
        }

    def typed(self, token: str, text: str, semantic: bool = False) -> dict[str, object]:
        ticket = self._ticket(token)
        with self._lock:
            state = self.store.load()
            side, _ = self._side(state, ticket)
            if state.typed_calls.get(side, 0) >= MAX_TYPED_CALLS:
                raise RoomError(429, 'Too many typed requests')
            state.typed_calls[side] = state.typed_calls.get(side, 0) + 1
            self.store.save(state)
        conditions = self._suggest(self.config.mode, text, semantic)
        try:
            amount: int | None = parse_amount(text)
        except AmountError:
            amount = None
        return {
            'transcript': text,
            'amount': amount,
            'conditions': conditions,
        }

    def seal(
        self,
        token: str,
        amount: object,
        answer: object,
        conditions: object,
    ) -> dict[str, object]:
        ticket = self._ticket(token)
        state = self.store.load()
        if ticket.nonce in state.used_nonces:
            raise RoomError(409, 'Already sealed')
        side, slot = self._side(state, ticket)
        if slot.sealed:
            raise RoomError(409, 'Already sealed')

        valid_conditions = self._validate_conditions(conditions)
        with self._lock:
            state = self.store.load()
            side, slot = self._side(state, ticket)
            if slot.sealed:
                raise RoomError(409, 'Already sealed')
            if self.config.mode == 'mistletoe':
                if not isinstance(answer, bool):
                    raise RoomError(400, 'Answer must be yes or no')
                slot.answer = answer
                slot.amount = None
            else:
                if (
                    not isinstance(amount, int)
                    or isinstance(amount, bool)
                    or not (1 <= amount <= 10**12)
                ):
                    raise RoomError(400, 'Invalid amount')
                slot.amount = amount
                slot.answer = None
            slot.conditions = valid_conditions
            slot.sealed = True
            state.used_nonces.append(ticket.nonce)
            self.store.save(state)
            sealed_count = int(state.a.sealed) + int(state.b.sealed)

        self._report_progress(sealed_count)
        return {'sealed': True, 'sealed_count': sealed_count}

    def _report_progress(self, sealed_count: int) -> None:
        """Tell the desk how many sides have sealed. A number only, signed; best effort."""
        if self.send_progress is None:
            return
        body = json.dumps(
            {'room': self.config.room_id, 'sealed': sealed_count}, separators=(',', ':')
        ).encode('utf-8')
        try:
            self.send_progress(body, sign_body(body, self.config.room_key))
        except Exception:
            _log.warning('progress report failed; desk will show the last known count')

    def report_if_ready(self) -> None:
        with self._lock:
            if self._report_started:
                return
            state = self.store.load()
            if not state.a.sealed or not state.b.sealed:
                return
            self._report_started = True
        try:
            self._report_outcome(state)
        except Exception:
            with self._lock:
                self._report_started = False

    def _validate_conditions(self, conditions: object) -> list[tuple[str, Stance]]:
        if conditions is None:
            return []
        if not isinstance(conditions, list) or len(conditions) > MAX_CONDITIONS:
            raise RoomError(400, 'Invalid conditions')
        valid_ids = condition_ids(self.config.mode)
        out: list[tuple[str, Stance]] = []
        for item in conditions:
            if not isinstance(item, dict):
                raise RoomError(400, 'Invalid condition')
            cid = item.get('id')
            stance = item.get('stance')
            if not isinstance(cid, str) or cid not in valid_ids or stance not in ('need', 'refuse'):
                raise RoomError(400, 'Invalid condition')
            if not any(pair[0] == cid for pair in out):
                out.append((cid, stance))
        return out

    def _report_outcome(self, state: RoomState) -> None:
        if self.config.mode == 'mistletoe':
            outcome = decide_mistletoe(
                YesNoOffer(bool(state.a.answer)), YesNoOffer(bool(state.b.answer))
            )
        else:
            payer_role = MODES[self.config.mode].payer_role
            payer_side = 'a' if payer_role == self.config.a_role else 'b'
            payer = state.a if payer_side == 'a' else state.b
            receiver = state.b if payer_side == 'a' else state.a
            outcome = decide_money(
                MoneyOffer(int(payer.amount or 0), tuple(payer.conditions)),
                MoneyOffer(int(receiver.amount or 0), tuple(receiver.conditions)),
            )
        body = json.dumps(
            {'room': self.config.room_id, 'outcome': outcome}, separators=(',', ':')
        ).encode('utf-8')
        signature = sign_body(body, self.config.room_key)
        last_err: Exception | None = None
        for attempt in range(3):
            try:
                self.send_verdict(body, signature)
                return
            except Exception as exc:
                last_err = exc
                if attempt < 2:
                    time.sleep(0.2 * (2**attempt))
        raise last_err or RoomError(502, 'verdict report failed')
