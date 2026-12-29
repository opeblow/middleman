from __future__ import annotations

import pytest

from middleman.domain.conditions import MODES, condition_ids, conditions_for, suggest_conditions
from middleman.domain.rules import Mode


@pytest.mark.unit
@pytest.mark.parametrize('mode', ['rent', 'price', 'salary', 'mistletoe'])
def test_fixed_lists(mode: Mode) -> None:
    conds = conditions_for(mode)
    assert len(conds) >= 6
    ids = [c.id for c in conds]
    assert len(ids) == len(set(ids))
    assert all(c.phrases for c in conds)
    assert condition_ids(mode) == frozenset(ids)


@pytest.mark.unit
def test_mode_roles() -> None:
    assert MODES['rent'].roles == ('tenant', 'landlord')
    assert MODES['rent'].payer_role == 'tenant'
    assert MODES['price'].payer_role == 'buyer'
    assert MODES['salary'].payer_role == 'employer'
    assert MODES['mistletoe'].payer_role is None


@pytest.mark.unit
def test_suggestions_filter_unknown_and_threshold() -> None:
    matches = [('pets', 0.9), ('parking', 0.1), ('bogus', 0.99), ('pets', 0.8)]
    assert suggest_conditions('rent', matches, threshold=0.3) == ['pets']
