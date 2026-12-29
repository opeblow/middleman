from __future__ import annotations

import re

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


def _normalize_number_token(raw: str, scale: str | None) -> int:
    cleaned = raw.replace(',', '').strip()
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', cleaned):
        raise AmountError('not a number')
    if '.' in cleaned:
        whole, frac = cleaned.split('.', 1)
        if frac.strip('0'):
            # only allow decimals when a scale is present (e.g. 1.2 million)
            if not scale:
                raise AmountError('decimals require a scale')
            base = float(cleaned)
            value = int(base * _SCALE[scale.lower()])
            return value
        cleaned = whole
    value = int(cleaned)
    if scale:
        value *= _SCALE[scale.lower()]
    return value


def _words_to_number(text: str) -> int | None:
    if re.search(r'[0-9]', text):
        return None
    tokens = re.findall(r'[a-z]+', text.lower())
    if not tokens:
        return None
    # only attempt if it contains actual number words
    if not any(t in _WORDS for t in tokens):
        return None
    total = 0
    current = 0
    seen = False
    for t in tokens:
        if t == 'and':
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
            # ignore filler words around number phrases; if mixed badly, bail
            if seen:
                # allow common trailing currency/commentary words
                if t in {
                    'naira',
                    'ngn',
                    'no',
                    'more',
                    'only',
                    'year',
                    'month',
                    'annum',
                    'per',
                    'maximum',
                    'minimum',
                    'cap',
                    'limit',
                }:
                    continue
                return None
            continue
    if not seen:
        return None
    return total + current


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

    # word-based parse (whole string / phrase)
    word_val = _words_to_number(text)
    if word_val is not None:
        candidates.append(word_val)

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
