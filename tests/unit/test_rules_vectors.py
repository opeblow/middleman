from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

import pytest

from middleman.domain.rules import MoneyOffer, Stance, decide_money

VECTORS = json.loads(
    (Path(__file__).resolve().parents[1] / 'fixtures' / 'rules_vectors.json').read_text()
)


def _offer(data: dict[str, Any]) -> MoneyOffer:
    return MoneyOffer(
        data['amount'], tuple((cid, cast(Stance, st)) for cid, st in data['conditions'])
    )


@pytest.mark.parametrize('vector', VECTORS)
def test_python_rules_match_shared_vectors(vector: dict[str, Any]) -> None:
    assert decide_money(_offer(vector['payer']), _offer(vector['receiver'])) == vector['outcome']
