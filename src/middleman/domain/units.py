"""The unit a money room is fixed to: currency and period.

Both people must mean the same thing by "85,000", so the unit is chosen once by
the creator, stored with the room and shown to both people before they seal.
Without it a monthly and an annual figure would compare as equals.
"""

from __future__ import annotations

CURRENCIES = {'USD': '$', 'EUR': '€', 'GBP': '£', 'CAD': 'C$', 'NGN': '₦'}
PERIODS: dict[str, tuple[str, ...]] = {
    'rent': ('month', 'year'),
    'salary': ('year', 'month'),
    'price': ('once',),
    'mistletoe': (),
}


def make_unit(mode: str, currency: str | None, period: str | None) -> str:
    """Return e.g. 'USD/year' ('' for modes with no money). Raises ValueError on bad input."""
    allowed = PERIODS.get(mode)
    if allowed is None:
        raise ValueError('unknown mode')
    if not allowed:
        return ''
    cur = (currency or 'USD').upper()
    per = (period or allowed[0]).lower()
    if cur not in CURRENCIES:
        raise ValueError('unsupported currency')
    if per not in allowed:
        raise ValueError('unsupported period for this mode')
    return f'{cur}/{per}'


def describe_unit(unit: str) -> str:
    """Human wording: 'USD per year', 'USD' for one-off amounts, '' for none."""
    if not unit:
        return ''
    cur, _, per = unit.partition('/')
    return cur if per == 'once' else f'{cur} per {per}'
