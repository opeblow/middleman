from __future__ import annotations

import pytest

from middleman.domain.amounts import AmountError, parse_amount


@pytest.mark.unit
@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        ('850000', 850000),
        ('850,000', 850000),
        ('₦850,000', 850000),
        ('N850000', 850000),
        ('NGN 850000', 850000),
        ('850k', 850_000),
        ('₦850k', 850_000),
        ('850 thousand', 850_000),
        ('850,000 a year, no more', 850000),
        ('1.2 million', 1_200_000),
        ('1.5m', 1_500_000),
        ('2.5 billion', 2_500_000_000),
        ('1', 1),
        ('1000000000000', 10**12),
        ('eight hundred and fifty thousand', 850_000),
        ('eight hundred and fifty thousand naira, no more', 850_000),
        ('eight hundred fifty thousand naira', 850_000),
        ('one million', 1_000_000),
        ('one million two hundred thousand', 1_200_000),
        ('twenty thousand', 20_000),
        ('ninety nine', 99),
        ('one hundred', 100),
        ('one thousand', 1_000),
        ('a hundred and fifty thousand', 150_000),
        ('₦ 1,200,000', 1_200_000),
        ('twelve million', 12_000_000),
        ('3 million', 3_000_000),
        ('500', 500),
        ('0', 0),
    ],
)
def test_parse_valid(text: str, expected: int) -> None:
    # 0 is out of range; handled separately below
    if expected == 0:
        with pytest.raises(AmountError):
            parse_amount(text)
    else:
        assert parse_amount(text) == expected


@pytest.mark.unit
@pytest.mark.parametrize(
    'text',
    [
        '',
        '   ',
        'no number here',
        'zero',
        '-5',
        '1000000000001',
        '99999999999999999999',
        '850000 and 7654321',
        '850k or 900k',
        'one million or two million',
        '1.5',
    ],
)
def test_parse_invalid(text: str) -> None:
    with pytest.raises(AmountError):
        parse_amount(text)
