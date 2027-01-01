"""The steward's rules: what the desk's custodian does next for each room.

Pure and deterministic. The steward is the part of Middleman that acts on its own:
it wakes on a timer (not only when someone visits), looks at every room, decides
from facts alone, and acts. It never sees a limit and no model is involved.
"""

from __future__ import annotations

from dataclasses import dataclass

STALE_CREATE_SECONDS = 600
RETRY_BASE_SECONDS = 20
RETRY_CAP_SECONDS = 300

Action = str  # 'none' | 'finish_verdict' | 'retry_destroy' | 'expire' | 'clean_orphan'


@dataclass(frozen=True)
class RoomFacts:
    status: str
    has_outcome: bool
    created_at: int
    expires_at: int
    destroyed: bool
    failures: int  # confirmed-destruction attempts that did not end in a 404
    last_failure_at: int | None


def backoff_seconds(failures: int) -> int:
    """20 s, 40 s, 80 s, 160 s, then every 5 minutes: calm against a struggling API."""
    if failures <= 0:
        return 0
    return min(RETRY_BASE_SECONDS * 2 ** (failures - 1), RETRY_CAP_SECONDS)


def next_action(f: RoomFacts, now: int) -> Action:
    if f.destroyed or f.status == 'failed':
        return 'none'
    if f.status == 'destroy_failed' or (f.status == 'deciding' and f.has_outcome):
        if (
            f.failures
            and f.last_failure_at is not None
            and now < f.last_failure_at + backoff_seconds(f.failures)
        ):
            return 'none'  # calm: not yet time to try again
        return 'retry_destroy' if f.status == 'destroy_failed' else 'finish_verdict'
    if f.status == 'creating' and now > f.created_at + STALE_CREATE_SECONDS:
        return 'clean_orphan'
    if f.status in ('waiting_a', 'waiting_b', 'deciding') and now >= f.expires_at:
        return 'expire'
    return 'none'


_TEXT = {
    'room_created': 'Room built on its own Sprite.',
    'room_joined': 'Second person joined.',
    'sealed': 'Seal received: {detail} of 2.',
    'verdict': 'Signed verdict received. Nothing but one word.',
    'delete_sent': 'Delete sent to the Sprites API.',
    'verify_404': 'Sprites API answered 404: the room no longer exists.',
    'verify_failed': 'Could not confirm the room is gone. {detail}',
    'expired': 'Room expired unused. Closing it.',
    'orphan_cleaned': 'Found a half-built room. Cleaning it up.',
    'creation_failed': 'Room could not be built. Nothing was stored.',
    'cancelled': 'Creator cancelled the room.',
}


def describe_event(kind: str, detail: str = '') -> str:
    template = _TEXT.get(kind, kind.replace('_', ' '))
    return template.format(detail=detail).strip()
