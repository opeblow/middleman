from __future__ import annotations

import pytest

from middleman.domain.units import describe_unit, make_unit


def test_defaults_per_mode() -> None:
    assert make_unit('salary', None, None) == 'USD/year'
    assert make_unit('rent', None, None) == 'USD/month'
    assert make_unit('price', 'eur', None) == 'EUR/once'
    assert make_unit('mistletoe', 'USD', 'year') == ''


@pytest.mark.parametrize(
    ('mode', 'cur', 'per'),
    [
        ('salary', 'DOGE', 'year'),
        ('salary', 'USD', 'week'),
        ('price', 'USD', 'year'),
        ('nope', 'USD', 'year'),
    ],
)
def test_rejects_unsupported_units(mode: str, cur: str, per: str) -> None:
    with pytest.raises(ValueError):
        make_unit(mode, cur, per)


def test_describe() -> None:
    assert describe_unit('USD/year') == 'USD per year'
    assert describe_unit('EUR/once') == 'EUR'
    assert describe_unit('') == ''
