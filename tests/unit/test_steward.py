from __future__ import annotations

import pytest

from middleman.domain.steward import RoomFacts, backoff_seconds, describe_event, next_action

NOW = 10_000


def facts(**kw: object) -> RoomFacts:
    base: dict[str, object] = {
        'status': 'waiting_a',
        'has_outcome': False,
        'created_at': NOW - 100,
        'expires_at': NOW + 1000,
        'destroyed': False,
        'failures': 0,
        'last_failure_at': None,
    }
    base.update(kw)
    return RoomFacts(**base)  # type: ignore[arg-type]


def test_backoff_is_calm_and_capped() -> None:
    assert [backoff_seconds(n) for n in range(0, 8)] == [0, 20, 40, 80, 160, 300, 300, 300]


@pytest.mark.parametrize(
    ('kw', 'expected'),
    [
        ({}, 'none'),  # healthy waiting room
        ({'expires_at': NOW}, 'expire'),  # expiry is inclusive
        ({'status': 'waiting_b', 'expires_at': NOW - 1}, 'expire'),
        ({'status': 'deciding', 'has_outcome': True}, 'finish_verdict'),
        ({'status': 'destroy_failed', 'has_outcome': True}, 'retry_destroy'),
        ({'status': 'creating', 'created_at': NOW - 601}, 'clean_orphan'),
        ({'status': 'creating', 'created_at': NOW - 600}, 'none'),  # not yet stale
        # both sealed but the verdict callback never came: still bounded by expiry
        ({'status': 'deciding', 'expires_at': NOW - 1}, 'expire'),
        ({'status': 'deciding'}, 'none'),
        ({'status': 'failed'}, 'none'),
        ({'destroyed': True, 'status': 'done'}, 'none'),
        ({'status': 'done'}, 'none'),
    ],
)
def test_next_action_rules(kw: dict[str, object], expected: str) -> None:
    assert next_action(facts(**kw), NOW) == expected


def test_failed_destruction_waits_out_its_backoff_then_retries() -> None:
    f: dict[str, object] = {
        'status': 'destroy_failed',
        'has_outcome': True,
        'failures': 2,
        'last_failure_at': NOW - 39,
    }
    assert next_action(facts(**f), NOW) == 'none'  # 2 failures -> 40 s wait, 39 s elapsed
    f['last_failure_at'] = NOW - 40
    assert next_action(facts(**f), NOW) == 'retry_destroy'


def test_event_text_never_needs_a_secret() -> None:
    assert describe_event('sealed', '1') == 'Seal received: 1 of 2.'
    assert '404' in describe_event('verify_404')
    assert describe_event('something_new') == 'something new'
