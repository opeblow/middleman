from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

_MAX = 10**12
_WORDS = {
    'zero': 0,
    'one': 1,
    'two': 2,
    'three': 3,
    'four': 4,
    'five': 5,
    'six': 6,
    'seven': 7,
    'eight': 8,
    'nine': 9,
    'ten': 10,
    'eleven': 11,
    'twelve': 12,
    'thirteen': 13,
    'fourteen': 14,
    'fifteen': 15,
    'sixteen': 16,
    'seventeen': 17,
    'eighteen': 18,
    'nineteen': 19,
    'twenty': 20,
    'thirty': 30,
    'forty': 40,
    'fifty': 50,
    'sixty': 60,
    'seventy': 70,
    'eighty': 80,
    'ninety': 90,
    'hundred': 100,
}
_SCALE = {
    'thousand': 1_000,
    'million': 1_000_000,
    'billion': 1_000_000_000,
    'k': 1_000,
    'm': 1_000_000,
}

_NUM_RE = re.compile(
    r'(?<![A-Za-z0-9.,\-+])(?:₦|N|NGN)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*'
    r'(thousand|million|billion|k|m)?(?![A-Za-z])',
    re.IGNORECASE,
)


class AmountError(ValueError):
    pass


_COMMA_RE = re.compile(r'^[0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?$')


def _normalize_number_token(raw: str, scale: str | None) -> int:
    stripped = raw.strip()
    if ',' in stripped and not _COMMA_RE.fullmatch(stripped):
        raise AmountError('malformed commas')
    cleaned = stripped.replace(',', '')
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', cleaned):
        raise AmountError('not a number')
    if '.' in cleaned:
        whole, frac = cleaned.split('.', 1)
        if frac.strip('0'):
            # only allow decimals when a scale is present (e.g. 1.2 million)
            if not scale:
                raise AmountError('decimals require a scale')
            try:
                scaled = Decimal(cleaned) * Decimal(_SCALE[scale.lower()])
            except InvalidOperation as exc:
                raise AmountError('not a number') from exc
            if scaled != scaled.to_integral_value():
                raise AmountError('fractional amount')
            return int(scaled)
        cleaned = whole
    value = int(cleaned)
    if scale:
        value *= _SCALE[scale.lower()]
    return value


def _extract_word_numbers(text: str) -> list[int]:
    if re.search(r'[0-9]', text):
        return []
    tokens = re.findall(r'[a-z]+', text.lower())
    if not tokens:
        return []
    results: list[int] = []
    total = 0
    current = 0
    seen = False
    for idx, t in enumerate(tokens):
        if t == 'a' and not seen and idx + 1 < len(tokens):
            nxt = tokens[idx + 1]
            if nxt == 'hundred' or nxt in _SCALE:
                current = 1
                seen = True
                continue
        if t == 'and' and seen:
            continue
        if t in _WORDS:
            n = _WORDS[t]
            if n == 100:
                current = (current or 1) * 100
            else:
                current += n
            seen = True
        elif t in _SCALE:
            scale = _SCALE[t]
            total += (current or 1) * scale
            current = 0
            seen = True
        else:
            if seen:
                results.append(total + current)
                total = 0
                current = 0
                seen = False
    if seen:
        results.append(total + current)
    return results


def parse_amount(text: str) -> int:
    if not text or not text.strip():
        raise AmountError('empty')

    candidates: list[int] = []

    for m in _NUM_RE.finditer(text):
        raw = m.group(1)
        scale = m.group(2)
        # avoid capturing bare small numbers that are part of words? regex already guards
        # skip if this is just a year-like fragment inside a larger context? keep; caller confirms
        try:
            val = _normalize_number_token(raw, scale)
        except AmountError:
            continue
        candidates.append(val)

    # word-based parse (extract all spoken number phrases so multiple are flagged ambiguous)
    candidates.extend(_extract_word_numbers(text))

    # dedupe while preserving order
    uniq: list[int] = []
    for c in candidates:
        if c not in uniq:
            uniq.append(c)

    # if numeric and word parse yield same value, that's fine (deduped)
    # if multiple different numbers, ambiguous
    if not uniq:
        raise AmountError('no amount found')
    if len(uniq) > 1:
        raise AmountError('ambiguous')
    value = uniq[0]
    if value < 1 or value > _MAX:
        raise AmountError('out of range')
    return value
