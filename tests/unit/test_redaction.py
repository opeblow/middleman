from __future__ import annotations

import pytest

from middleman.domain.redaction import redact_amounts
from middleman.room.services import RoomService


@pytest.mark.parametrize(
    'text',
    [
        '850,000 a year, no more',
        '₦850,000 per year',
        '$2,400 a month no pets',
        '2.4k monthly',
        '1.5 million',
        'twelve hundred',
        'two thousand five hundred dollars',
        'NGN 800000 remote only',
        'max 1900',
    ],
)
def test_no_digit_or_number_word_survives(text: str) -> None:
    out = redact_amounts(text)
    assert not any(ch.isdigit() for ch in out)
    for word in ('thousand', 'million', 'hundred', 'twelve', 'two', 'five'):
        assert word not in out.lower().split()


def test_condition_words_survive() -> None:
    assert redact_amounts('$2,400 a month, no pets, remote only') == 'a month, no pets, remote only'


def test_room_sends_redacted_text_to_pinecone() -> None:
    seen: list[str] = []

    class Spy:
        def suggest(self, mode: str, text: str) -> list[tuple[str, float]]:
            seen.append(text)
            return []

    svc = RoomService.__new__(RoomService)
    svc.pinecone = Spy()  # type: ignore[assignment]
    svc._suggest('rent', 'my max is 1900 and no pets')
    assert seen == ['my max is and no pets']
