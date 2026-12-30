from __future__ import annotations

from middleman.adapters.pinecone import PineconeSeedError
from middleman.desk.server import seed_conditions


def test_seed_conditions_logs_redacted_status_and_does_not_raise() -> None:
    class FailingPinecone:
        def seed(self) -> None:
            raise PineconeSeedError('rent', 400)

    out: list[str] = []
    seed_conditions(FailingPinecone(), log=out.append)  # type: ignore[arg-type]
    assert out == ['Pinecone seed failed (status: 400)']


def test_seed_conditions_logs_unavailable_on_network_error() -> None:
    class FailingPinecone:
        def seed(self) -> None:
            raise OSError('https://secret.host/?api_key=DO_NOT_LOG')

    out: list[str] = []
    seed_conditions(FailingPinecone(), log=out.append)  # type: ignore[arg-type]
    assert out == ['Pinecone seed failed (status: unavailable)']
