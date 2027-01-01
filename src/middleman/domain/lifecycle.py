"""The life of one disposable room, as a pure function of what the desk knows.

The desk never sees limits. It only knows: did the room get created, did a
second person join, how many sides have sealed (a count, signed by the room),
was a verdict reported, and what the Sprites API said about the room afterwards.
"Destroyed" is only ever reported for a confirmed 404 (`destroyed_at` set).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

StageState = Literal['done', 'active', 'pending', 'failed']

STAGE_IDS = ('created', 'joined', 'sealed', 'decided', 'destroyed')
STAGE_LABELS = {
    'created': 'Room created',
    'joined': 'Second person joined',
    'sealed': 'Both limits sealed',
    'decided': 'Verdict reached',
    'destroyed': 'Destruction confirmed',
}


@dataclass(frozen=True)
class LifecycleInput:
    status: str
    has_partner: bool
    sealed_count: int
    outcome: str | None
    destroyed: bool


def phase_of(i: LifecycleInput) -> str:
    """One word for where the room is. Never 'destroyed' unless confirmed."""
    if i.destroyed:
        return 'destroyed' if i.outcome else 'closed_unused'
    if i.status == 'failed':
        return 'failed'
    if i.status == 'creating':
        return 'creating'
    if i.outcome is not None:
        return 'destroy_failed' if i.status == 'destroy_failed' else 'destroy_pending'
    if i.status == 'destroy_failed':
        return 'destroy_failed'
    if not i.has_partner:
        return 'waiting_partner'
    if i.sealed_count >= 2:
        return 'deciding'
    return 'sealing'


def stages_of(i: LifecycleInput) -> list[dict[str, str]]:
    phase = phase_of(i)
    created = phase not in ('creating', 'failed')
    joined = i.has_partner
    sealed = i.sealed_count >= 2 or i.outcome is not None
    decided = i.outcome is not None
    destroyed = i.destroyed
    done = {
        'created': created,
        'joined': joined or decided,
        'sealed': sealed,
        'decided': decided,
        'destroyed': destroyed,
    }
    states: dict[str, StageState] = {}
    active_taken = False
    for stage in STAGE_IDS:
        if done[stage]:
            states[stage] = 'done'
        elif phase == 'failed' and stage == 'created':
            states[stage] = 'failed'
            active_taken = True
        elif phase == 'destroy_failed' and stage == 'destroyed':
            states[stage] = 'failed'
            active_taken = True
        elif not active_taken and phase != 'closed_unused':
            states[stage] = 'active'
            active_taken = True
        else:
            states[stage] = 'pending'
    label = dict(STAGE_LABELS)
    if phase == 'sealing':
        label['sealed'] = f'Limits sealed ({min(i.sealed_count, 2)} of 2)'
    if phase == 'destroy_pending':
        label['destroyed'] = 'Destroying — waiting for the 404'
    if phase == 'destroy_failed':
        label['destroyed'] = 'Destruction NOT confirmed'
    if phase == 'closed_unused':
        label['destroyed'] = 'Closed unused — destruction confirmed'
    return [{'id': s, 'label': label[s], 'state': states[s]} for s in STAGE_IDS]
