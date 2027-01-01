"""Remove anything that looks like an amount before text leaves the room.

Condition suggestions only need words such as "no pets" or "remote". The limit
itself must never be sent to a third-party search provider, so digits, currency
marks and spelled-out numbers are dropped. This is a best-effort filter for
typed or transcribed text; it is not a guarantee against an adversarial phrasing.
"""

from __future__ import annotations

import re

from .amounts import _SCALE, _WORDS

_NUMERIC = re.compile(
    r'[₦$€£¥]?\s*\d[\d,.\s]*\d(?:\s*(?:k|m|thousand|million|billion)\b)?'
    r'|[₦$€£¥]?\s*\d(?:\s*(?:k|m|thousand|million|billion)\b)?',
    re.IGNORECASE,
)
_SYMBOLS = re.compile(r'[₦$€£¥]|\b(?:ngn|usd|eur|gbp)\b', re.IGNORECASE)
_NUMBER_WORDS = re.compile(
    r'\b(?:'
    + '|'.join(sorted({*_WORDS, *(w for w in _SCALE if len(w) > 1)}, key=len, reverse=True))
    + r')\b',
    re.IGNORECASE,
)


def redact_amounts(text: str) -> str:
    cleaned = _NUMERIC.sub(' ', text)
    cleaned = _SYMBOLS.sub(' ', cleaned)
    cleaned = _NUMBER_WORDS.sub(' ', cleaned)
    return re.sub(r'\s+', ' ', cleaned).strip()
