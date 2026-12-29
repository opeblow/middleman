from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Outcome = Literal['overlap', 'no_overlap', 'mutual', 'not_this_time']
Mode = Literal['rent', 'price', 'salary', 'mistletoe']
Stance = Literal['need', 'refuse']


@dataclass(frozen=True)
class MoneyOffer:
    amount: int
    conditions: tuple[tuple[str, Stance], ...] = ()


@dataclass(frozen=True)
class YesNoOffer:
    answer: bool


def _conflicts(a: tuple[tuple[str, Stance], ...], b: tuple[tuple[str, Stance], ...]) -> bool:
    a_map = dict(a)
    b_map = dict(b)
    for term, a_stance in a_map.items():
        b_stance = b_map.get(term)
        if b_stance is None:
            continue
        if (a_stance == 'need' and b_stance == 'refuse') or (
            a_stance == 'refuse' and b_stance == 'need'
        ):
            return True
    return False


def decide_money(payer_max: MoneyOffer, receiver_min: MoneyOffer) -> Outcome:
    if payer_max.amount < 1 or receiver_min.amount < 1:
        raise ValueError('amounts must be positive')
    money_ok = payer_max.amount >= receiver_min.amount
    conflict = _conflicts(payer_max.conditions, receiver_min.conditions)
    return 'overlap' if money_ok and not conflict else 'no_overlap'


def decide_mistletoe(a: YesNoOffer, b: YesNoOffer) -> Outcome:
    return 'mutual' if a.answer and b.answer else 'not_this_time'


def decide(mode: Mode, a: object, b: object) -> Outcome:
    if mode == 'mistletoe':
        if not isinstance(a, YesNoOffer) or not isinstance(b, YesNoOffer):
            raise TypeError('mistletoe expects YesNoOffer')
        return decide_mistletoe(a, b)
    if mode not in ('rent', 'price', 'salary'):
        raise ValueError('unknown mode')
    if not isinstance(a, MoneyOffer) or not isinstance(b, MoneyOffer):
        raise TypeError('money modes expect MoneyOffer')
    # convention: for rent/price buyer is payer, seller landlord receiver; for salary employer is payer
    # caller must pass (payer_max, receiver_min)
    return decide_money(a, b)
