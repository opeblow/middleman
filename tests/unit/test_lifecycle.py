from __future__ import annotations

from middleman.domain.lifecycle import LifecycleInput, phase_of, stages_of


def _i(**kw: object) -> LifecycleInput:
    base: dict[str, object] = {
        'status': 'waiting_a',
        'has_partner': False,
        'sealed_count': 0,
        'outcome': None,
        'destroyed': False,
    }
    base.update(kw)
    return LifecycleInput(**base)  # type: ignore[arg-type]


def _states(i: LifecycleInput) -> dict[str, str]:
    return {s['id']: s['state'] for s in stages_of(i)}


def test_phase_progression() -> None:
    assert phase_of(_i(status='creating')) == 'creating'
    assert phase_of(_i()) == 'waiting_partner'
    assert phase_of(_i(status='waiting_b', has_partner=True)) == 'sealing'
    assert phase_of(_i(status='waiting_b', has_partner=True, sealed_count=2)) == 'deciding'
    assert phase_of(_i(status='deciding', outcome='overlap')) == 'destroy_pending'
    assert phase_of(_i(status='destroy_failed', outcome='overlap')) == 'destroy_failed'
    assert phase_of(_i(status='done', outcome='overlap', destroyed=True)) == 'destroyed'
    assert phase_of(_i(status='done', destroyed=True)) == 'closed_unused'
    assert phase_of(_i(status='failed')) == 'failed'


def test_destroyed_only_when_confirmed() -> None:
    pending = _states(_i(status='deciding', has_partner=True, sealed_count=2, outcome='overlap'))
    assert pending['decided'] == 'done'
    assert pending['destroyed'] == 'active'
    failed = _states(_i(status='destroy_failed', has_partner=True, sealed_count=2, outcome='x'))
    assert failed['destroyed'] == 'failed'
    confirmed = _states(
        _i(status='done', has_partner=True, sealed_count=2, outcome='x', destroyed=True)
    )
    assert set(confirmed.values()) == {'done'}


def test_sealing_label_counts_without_values() -> None:
    labels = {
        s['id']: s['label']
        for s in stages_of(_i(status='waiting_b', has_partner=True, sealed_count=1))
    }
    assert labels['sealed'] == 'Limits sealed (1 of 2)'


def test_creation_failure_marks_first_stage_failed() -> None:
    s = _states(_i(status='failed'))
    assert s['created'] == 'failed'
    assert s['destroyed'] == 'pending'


def test_closed_unused_has_no_active_stage() -> None:
    s = _states(_i(status='done', destroyed=True, has_partner=True))
    assert 'active' not in s.values()
    assert s['decided'] == 'pending'
