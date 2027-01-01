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


class _Spy:
    def __init__(self) -> None:
        self.seen: list[str] = []

    def suggest(self, mode: str, text: str) -> list[tuple[str, float]]:
        self.seen.append(text)
        return []


def _svc(spy: _Spy) -> RoomService:
    svc = RoomService.__new__(RoomService)
    svc.pinecone = spy  # type: ignore[assignment]
    return svc


def test_default_suggestions_send_nothing_to_any_third_party() -> None:
    spy = _Spy()
    out = _svc(spy)._suggest('rent', 'my max is 1900, landlord John Smith, 12 Oak Street, no pets')
    assert spy.seen == []  # matched locally, nothing left the room
    assert 'pets' in out


def test_opt_in_sends_only_amount_free_text() -> None:
    spy = _Spy()
    _svc(spy)._suggest('rent', 'my max is 1900 and no pets', semantic=True)
    assert spy.seen == ['my max is and no pets']


def test_opt_in_falls_back_to_local_matches_when_pinecone_fails() -> None:
    class Down:
        def suggest(self, mode: str, text: str) -> list[tuple[str, float]]:
            raise RuntimeError('down')

    svc = RoomService.__new__(RoomService)
    svc.pinecone = Down()  # type: ignore[assignment]
    assert 'pets' in svc._suggest('rent', 'no pets please', semantic=True)


@pytest.mark.parametrize(
    'text',
    [
        'eighty five thousand',
        'eighty-five grand',
        '85k-95k',
        'between 80 and 90 thousand',
        'a hundred and twenty k',
        '1.5 million',
        '$85 000',
        '85,000.00',
        'N85000',
        '2.5K',
        'fifteen hundred bucks',
        '٨٥٠٠٠',
        '８５０００',
        'eighty\u00a0five thousand',
    ],
)
def test_redaction_removes_numeric_digits_and_number_words(text: str) -> None:
    out = redact_amounts(text)
    assert not any(ch.isdigit() for ch in out)
    for word in ('eighty', 'hundred', 'thousand', 'million', 'fifteen', 'twenty'):
        assert word not in out.lower()


def test_known_redaction_limits_are_documented_not_hidden() -> None:
    """Things the filter does NOT remove. If one of these starts failing, update the docs."""
    kept = {
        'a couple grand': 'grand',  # magnitude slang
        'six figures': 'figures',  # magnitude hint
        'I earn 85000 at Google in Toronto': 'Google',  # employer
        'my landlord John Smith at 12 Oak Street': 'Smith',  # names and places
    }
    for text, survivor in kept.items():
        assert survivor in redact_amounts(text)
