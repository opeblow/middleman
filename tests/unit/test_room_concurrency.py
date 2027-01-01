from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from middleman.adapters.fakes import FakeDeepgramAdapter, FakePineconeAdapter
from middleman.room.services import RoomConfig, RoomError, RoomService
from middleman.room.state import StateStore
from middleman.security.tickets import make_ticket

KEY = b'k' * 32


def _service(tmp_path: Path, sent: list[bytes], progress: list[bytes]) -> RoomService:
    return RoomService(
        RoomConfig('r1', KEY, 'rent', 'tenant', 'landlord'),
        StateStore(str(tmp_path / 'state.json')),
        FakeDeepgramAdapter(),
        FakePineconeAdapter(),
        lambda body, sig: sent.append(body),
        lambda body, sig: progress.append(body),
    )


def _ticket(role: str, user: str) -> str:
    return make_ticket('r1', role, user, KEY)


def test_same_side_sealing_in_parallel_succeeds_exactly_once(tmp_path: Path) -> None:
    sent: list[bytes] = []
    progress: list[bytes] = []
    svc = _service(tmp_path, sent, progress)
    tickets = [_ticket('tenant', 'alice') for _ in range(8)]  # distinct nonces, same person
    barrier = threading.Barrier(len(tickets))

    def seal(token: str) -> bool:
        barrier.wait()
        try:
            svc.seal(token, 2000 + len(token) % 3, None, [])
            return True
        except RoomError as exc:
            assert exc.status == 409
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(seal, tickets))
    assert sum(results) == 1
    assert len(progress) == 1  # one seal, one progress report, no double counting
    assert svc.store.load().a.sealed or svc.store.load().b.sealed


def test_verdict_is_reported_exactly_once_under_parallel_triggers(tmp_path: Path) -> None:
    sent: list[bytes] = []
    progress: list[bytes] = []
    svc = _service(tmp_path, sent, progress)
    svc.seal(_ticket('tenant', 'alice'), 2000, None, [])
    svc.seal(_ticket('landlord', 'bob'), 1800, None, [])
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda _: svc.report_if_ready(), range(16)))
    assert len(sent) == 1
    assert b'"outcome":"overlap"' in sent[0]
    for body in sent + progress:  # nothing the room sends to the desk carries a limit
        assert b'2000' not in body and b'1800' not in body


def test_a_sealed_nonce_cannot_be_replayed_and_progress_failure_is_not_fatal(
    tmp_path: Path,
) -> None:
    sent: list[bytes] = []
    svc = _service(tmp_path, sent, [])

    def down(body: bytes, sig: str) -> None:
        raise OSError('desk unreachable')

    svc.send_progress = down
    token = _ticket('tenant', 'alice')
    assert svc.seal(token, 2000, None, []) == {
        'sealed': True,
        'sealed_count': 1,
    }  # desk outage does not lose a seal
    with pytest.raises(RoomError) as err:
        svc.seal(token, 1, None, [])
    assert err.value.status == 409
    assert svc.store.load().a.amount == 2000 or svc.store.load().b.amount == 2000
