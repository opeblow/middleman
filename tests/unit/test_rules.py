from __future__ import annotations

import pytest

from middleman.domain.rules import MoneyOffer, YesNoOffer, decide, decide_mistletoe, decide_money


@pytest.mark.unit
def test_equal_limits_overlap() -> None:
    assert decide_money(MoneyOffer(850_000), MoneyOffer(850_000)) == 'overlap'


@pytest.mark.unit
def test_payer_above_receiver_overlap() -> None:
    assert decide_money(MoneyOffer(900_000), MoneyOffer(850_000)) == 'overlap'


@pytest.mark.unit
def test_payer_below_receiver_no_overlap() -> None:
    assert decide_money(MoneyOffer(800_000), MoneyOffer(850_000)) == 'no_overlap'


@pytest.mark.unit
def test_condition_conflict_blocks_overlap() -> None:
    a = MoneyOffer(900_000, (('pets', 'need'),))
    b = MoneyOffer(800_000, (('pets', 'refuse'),))
    assert decide_money(a, b) == 'no_overlap'


@pytest.mark.unit
def test_same_stance_no_conflict() -> None:
    a = MoneyOffer(900_000, (('pets', 'need'),))
    b = MoneyOffer(800_000, (('pets', 'need'),))
    assert decide_money(a, b) == 'overlap'


@pytest.mark.unit
def test_distinct_conditions_no_conflict() -> None:
    a = MoneyOffer(900_000, (('pets', 'need'),))
    b = MoneyOffer(800_000, (('parking', 'refuse'),))
    assert decide_money(a, b) == 'overlap'


@pytest.mark.unit
@pytest.mark.parametrize(
    ('a', 'b', 'expected'),
    [
        (True, True, 'mutual'),
        (True, False, 'not_this_time'),
        (False, True, 'not_this_time'),
        (False, False, 'not_this_time'),
    ],
)
def test_mistletoe(a: bool, b: bool, expected: str) -> None:
    assert decide_mistletoe(YesNoOffer(a), YesNoOffer(b)) == expected


@pytest.mark.unit
def test_decide_dispatch() -> None:
    assert decide('rent', MoneyOffer(900_000), MoneyOffer(850_000)) == 'overlap'
    assert decide('salary', MoneyOffer(100), MoneyOffer(200)) == 'no_overlap'
    assert decide('mistletoe', YesNoOffer(True), YesNoOffer(True)) == 'mutual'


@pytest.mark.unit
def test_non_positive_amount_rejected() -> None:
    with pytest.raises(ValueError):
        decide_money(MoneyOffer(0), MoneyOffer(1))
