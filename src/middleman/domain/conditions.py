from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .rules import Mode

Role = Literal['tenant', 'landlord', 'buyer', 'seller', 'employer', 'candidate', 'yes_no']


@dataclass(frozen=True)
class Condition:
    id: str
    label: str
    phrases: tuple[str, ...]


@dataclass(frozen=True)
class ModeSpec:
    mode: Mode
    roles: tuple[Role, Role]
    payer_role: Role | None
    conditions: tuple[Condition, ...]


def _c(cid: str, label: str, *phrases: str) -> Condition:
    return Condition(cid, label, phrases)


_RENT = (
    _c('pets', 'Pets allowed', 'pets', 'no pets', 'dog', 'cat', 'animal'),
    _c(
        'pay-yearly',
        'Pay yearly',
        'pay yearly',
        'annual payment',
        'year upfront',
        '12 months upfront',
    ),
    _c('caution-fee', 'Caution fee', 'caution fee', 'security deposit', 'refundable deposit'),
    _c('agent-fee', 'Agent fee', 'agent fee', 'agency fee', 'broker fee'),
    _c('parking', 'Parking', 'parking', 'car space', 'garage'),
    _c('prepaid-meter', 'Prepaid meter', 'prepaid meter', 'prepaid electricity', 'meter'),
    _c('water', 'Water supply', 'water', 'running water', 'water bill'),
    _c('generator', 'Generator', 'generator', 'power supply', 'backup power', ' NEPA'),
    _c('sublet', 'Subletting', 'sublet', 'sublease', 'short let'),
    _c('move-date', 'Move-in date', 'move in', 'move date', 'immediate', 'next month'),
    _c('furnished', 'Furnished', 'furnished', 'unfurnished', 'furniture'),
    _c('serviced', 'Serviced apartment', 'serviced', 'service charge', 'maintenance fee'),
    _c('lease-length', 'Lease length', 'one year lease', 'two years', '12 months', '24 months'),
    _c('bathrooms', 'Bathrooms', 'toilet', 'bathroom', 'ensuite', 'wc'),
    _c('security', 'Estate security', 'security', 'guard', 'gated estate'),
    _c('internet', 'Internet', 'internet', 'fibre', 'wifi', 'broadband'),
    _c('storey', 'Floor level', 'ground floor', 'first floor', 'top floor', 'lift'),
    _c('renovation', 'Renovation', 'renovate', 'newly painted', 'fix up', 'repairs'),
    _c('neighbours', 'Neighbours', 'quiet neighbours', 'neighbours', 'noise'),
    _c('notice', 'Notice period', 'notice', 'one month notice', 'quit notice'),
)

_PRICE = (
    _c('delivery', 'Delivery included', 'delivery', 'free delivery', 'shipping'),
    _c('warranty', 'Warranty', 'warranty', 'guarantee', 'after sales'),
    _c('condition', 'Condition', 'brand new', 'used', 'second hand', 'fair condition'),
    _c('negotiable', 'Negotiable', 'negotiable', 'firm price', 'fixed price'),
    _c(
        'payment-plan',
        'Payment plan',
        'instalments',
        'installments',
        'pay in parts',
        'split payment',
    ),
    _c('pickup', 'Pickup', 'pick up', 'self pickup', 'collect'),
    _c('receipt', 'Receipt', 'receipt', 'invoice', 'official receipt'),
    _c('box', 'In the box', 'box', 'accessories', 'charger', 'manual'),
    _c('assembly', 'Assembly', 'assembly', 'assembled', 'set up'),
    _c('return', 'Returns', 'return', 'refund', 'exchange'),
    _c('tax', 'Tax included', 'tax', 'vat', 'levy'),
    _c('timeline', 'Timeline', 'delivery time', 'ready now', 'two weeks', 'asap'),
    _c('bulk', 'Bulk discount', 'bulk', 'wholesale', 'quantity discount'),
    _c('custom', 'Customisation', 'custom', 'personalise', 'made to order'),
    _c('installation', 'Installation', 'installation', 'install', 'fitting'),
    _c('original', 'Original parts', 'original', 'genuine', 'authentic'),
    _c('service', 'Servicing', 'service history', 'maintenance', 'recently serviced'),
    _c('location', 'Location', 'location', 'area', 'pickup point'),
    _c('escrow', 'Escrow', 'escrow', 'buyer protection', 'hold payment'),
    _c('trade-in', 'Trade-in', 'trade in', 'exchange for'),
)

_SALARY = (
    _c('remote', 'Remote', 'remote', 'work from home', 'hybrid'),
    _c('relocation', 'Relocation', 'relocation', 'relocate', 'moving'),
    _c('bonus', 'Bonus', 'bonus', 'yearly bonus', 'performance bonus'),
    _c('health', 'Health insurance', 'health insurance', 'medical', 'hmo'),
    _c('leave', 'Annual leave', 'leave', 'vacation', 'holiday', 'days off'),
    _c('pension', 'Pension', 'pension', 'retirement', '401k'),
    _c('hours', 'Working hours', 'hours', '9 to 5', 'flexible hours', 'overtime'),
    _c('probation', 'Probation', 'probation', 'trial period'),
    _c('training', 'Training', 'training', 'learning budget', 'course', 'certification'),
    _c('equipment', 'Equipment', 'laptop', 'equipment', 'company phone'),
    _c('commute', 'Commute', 'commute', 'onsite', 'office', 'transport'),
    _c('title', 'Job title', 'title', 'role', 'level', 'seniority'),
    _c('start-date', 'Start date', 'start date', 'join', 'immediately', 'next month'),
    _c('stock', 'Equity', 'equity', 'stock', 'shares', 'options'),
    _c('allowance', 'Allowance', 'allowance', 'transport allowance', 'lunch'),
    _c('contract', 'Contract type', 'contract', 'permanent', 'full time', 'part time'),
    _c('travel', 'Travel', 'travel', 'business trip', 'field work'),
    _c('team', 'Team size', 'team', 'report to', 'manager'),
    _c('notice', 'Notice period', 'notice', 'resignation', 'exit'),
    _c('review', 'Salary review', 'salary review', 'raise', 'increment', 'appraisal'),
)

_MISTLETOE = (
    _c('kissing', 'Mistletoe kiss', 'mistletoe', 'kiss'),
    _c('coffee', 'Coffee', 'coffee', 'cafe', 'drink'),
    _c('dinner', 'Dinner', 'dinner', 'meal', 'food'),
    _c('holiday', 'Holidays', 'holiday', 'christmas', 'new year'),
    _c('music', 'Music', 'music', 'carol', 'song'),
    _c('sweater', 'Ugly sweater', 'sweater', 'jumper', 'ugly sweater'),
    _c('gifts', 'Gifts', 'gift', 'present', 'exchange'),
    _c('party', 'Party', 'party', 'celebration', 'guests'),
    _c('family', 'Family', 'family', 'meet the parents'),
    _c('friends', 'Friends', 'friends', 'group'),
)

MODES: dict[Mode, ModeSpec] = {
    'rent': ModeSpec('rent', ('tenant', 'landlord'), 'tenant', _RENT),
    'price': ModeSpec('price', ('buyer', 'seller'), 'buyer', _PRICE),
    'salary': ModeSpec('salary', ('employer', 'candidate'), 'employer', _SALARY),
    'mistletoe': ModeSpec('mistletoe', ('yes_no', 'yes_no'), None, _MISTLETOE),
}


def conditions_for(mode: Mode) -> tuple[Condition, ...]:
    return MODES[mode].conditions


def condition_ids(mode: Mode) -> frozenset[str]:
    return frozenset(c.id for c in MODES[mode].conditions)


SUGGESTION_THRESHOLD = 0.45


def suggest_conditions(
    mode: Mode, matches: list[tuple[str, float]], threshold: float = SUGGESTION_THRESHOLD
) -> list[str]:
    valid = condition_ids(mode)
    out: list[str] = []
    for condition_id, score in matches:
        if condition_id in valid and score >= threshold and condition_id not in out:
            out.append(condition_id)
    return out


def match_conditions(mode: Mode, text: str) -> list[str]:
    """Match words against the fixed public phrase list. Runs in the room; no third party.

    This is the default for condition suggestions, so ordinary use sends nothing
    off the Sprite. It matches whole words/phrases, case-insensitively.
    """
    lowered = f' {" ".join(text.lower().split())} '
    out: list[str] = []
    for cond in MODES[mode].conditions:
        for phrase in cond.phrases:
            needle = phrase.strip().lower()
            if needle and f' {needle} ' in lowered.replace(',', ' ').replace('.', ' '):
                out.append(cond.id)
                break
    return out
