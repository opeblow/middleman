from __future__ import annotations

import json
import os
import tempfile
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from middleman.domain.rules import Stance


@dataclass
class SideState:
    sealed: bool = False
    amount: int | None = None
    answer: bool | None = None
    user: str | None = None
    conditions: list[tuple[str, Stance]] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            'sealed': self.sealed,
            'amount': self.amount,
            'answer': self.answer,
            'user': self.user,
            'conditions': [[cid, stance] for cid, stance in self.conditions],
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> SideState:
        conds = data.get('conditions', [])
        pairs: list[tuple[str, Stance]] = []
        if isinstance(conds, list):
            for item in conds:
                if (
                    isinstance(item, list)
                    and len(item) == 2
                    and isinstance(item[0], str)
                    and isinstance(item[1], str)
                    and item[1] in ('need', 'refuse')
                ):
                    pairs.append((item[0], cast(Stance, item[1])))
        amount = data.get('amount')
        answer = data.get('answer')
        user = data.get('user')
        return cls(
            sealed=bool(data.get('sealed', False)),
            amount=amount if isinstance(amount, int) else None,
            answer=answer if isinstance(answer, bool) else None,
            user=user if isinstance(user, str) else None,
            conditions=pairs,
        )


@dataclass
class RoomState:
    a: SideState = field(default_factory=SideState)
    b: SideState = field(default_factory=SideState)
    used_nonces: list[str] = field(default_factory=list)
    hear_calls: dict[str, int] = field(default_factory=lambda: {'a': 0, 'b': 0})
    typed_calls: dict[str, int] = field(default_factory=lambda: {'a': 0, 'b': 0})

    def to_dict(self) -> dict[str, object]:
        return {
            'a': self.a.to_dict(),
            'b': self.b.to_dict(),
            'used_nonces': list(self.used_nonces),
            'hear_calls': dict(self.hear_calls),
            'typed_calls': dict(self.typed_calls),
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> RoomState:
        a_raw = data.get('a')
        b_raw = data.get('b')
        nonces = data.get('used_nonces', [])
        calls = data.get('hear_calls', {})
        typed = data.get('typed_calls', {})
        return cls(
            a=SideState.from_dict(a_raw) if isinstance(a_raw, dict) else SideState(),
            b=SideState.from_dict(b_raw) if isinstance(b_raw, dict) else SideState(),
            used_nonces=[n for n in nonces if isinstance(n, str)]
            if isinstance(nonces, list)
            else [],
            hear_calls={
                k: int(v) for k, v in calls.items() if isinstance(k, str) and isinstance(v, int)
            }
            if isinstance(calls, dict)
            else {'a': 0, 'b': 0},
            typed_calls={
                k: int(v) for k, v in typed.items() if isinstance(k, str) and isinstance(v, int)
            }
            if isinstance(typed, dict)
            else {'a': 0, 'b': 0},
        )


class StateStore:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self._lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.save(RoomState())

    def load(self) -> RoomState:
        with self._lock:
            try:
                data: dict[str, Any] = json.loads(self.path.read_text(encoding='utf-8'))
            except (ValueError, OSError):
                return RoomState()
            if not isinstance(data, dict):
                return RoomState()
            return RoomState.from_dict(data)

    def save(self, state: RoomState) -> None:
        payload = json.dumps(state.to_dict(), separators=(',', ':')).encode('utf-8')
        with self._lock:
            fd, tmp = tempfile.mkstemp(dir=str(self.path.parent), prefix='.state-')
            try:
                with os.fdopen(fd, 'wb') as handle:
                    handle.write(payload)
                os.replace(tmp, self.path)
            except BaseException:
                if os.path.exists(tmp):
                    os.unlink(tmp)
                raise
