from __future__ import annotations

import json
import threading
from pathlib import Path

from middleman.adapters.fakes import FakeDeepgramAdapter, FakePineconeAdapter
from middleman.room.services import RoomConfig, RoomService
from middleman.room.state import RoomState, SideState, StateStore


def test_service_restart_resumes_verdict_for_two_persisted_seals(tmp_path: Path) -> None:
    store = StateStore(str(tmp_path / 'state.json'))
    store.save(
        RoomState(
            a=SideState(sealed=True, amount=900_000, user='alice'),
            b=SideState(sealed=True, amount=800_000, user='bob'),
        )
    )
    reported = threading.Event()
    bodies: list[bytes] = []

    def send_verdict(body: bytes, _signature: str) -> None:
        bodies.append(body)
        reported.set()

    service = RoomService(
        RoomConfig('room-test', b'k' * 32, 'rent', 'tenant', 'landlord'),
        store,
        FakeDeepgramAdapter(),
        FakePineconeAdapter(),
        send_verdict,
    )
    service.report_if_ready()

    assert reported.wait(timeout=2)
    assert json.loads(bodies[0]) == {'room': 'room-test', 'outcome': 'overlap'}
