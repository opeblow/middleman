from __future__ import annotations

from pathlib import Path

from middleman.desk.repository import Repository, RoomRow
from middleman.security.signatures import invite_hash

NOW = 1_800_000_000


def _row(room_id: str, a: str, mode: str = 'rent', *, outcome: str | None, at: int) -> RoomRow:
    return RoomRow(
        id=room_id,
        sprite_name=f'mm-room-{room_id}',
        sprite_url='',
        mode=mode,
        a_role='tenant',
        a_user=a,
        b_user=None,
        invite_hash=invite_hash(f'invite-{room_id}'),
        room_key='aa' * 32,
        status='waiting_a',
        outcome=outcome,
        box_file_id=None,
        created_at=at,
        expires_at=at + 1800,
        destroyed_at=None,
    )


def _decided(repo: Repository, room_id: str, a: str, b: str, mode: str, at: int) -> None:
    repo.insert(_row(room_id, a, mode, outcome='no_overlap', at=at))
    repo.update(room_id, b_user=b, status='done')


def test_third_decided_room_between_same_pair_is_refused(tmp_path: Path) -> None:
    repo = Repository(str(tmp_path / 'd.db'))
    _decided(repo, 'r1', 'alice', 'bob', 'rent', NOW - 3600)
    _decided(repo, 'r2', 'bob', 'alice', 'rent', NOW - 1800)  # order must not matter
    repo.insert(_row('r3', 'alice', outcome=None, at=NOW))
    assert repo.claim_join('r3', invite_hash('invite-r3'), 'bob', now=NOW) == 'pair_limit'
    assert repo.get('r3').b_user is None  # type: ignore[union-attr]


def test_other_mode_other_user_and_old_rooms_do_not_count(tmp_path: Path) -> None:
    repo = Repository(str(tmp_path / 'd.db'))
    _decided(repo, 'r1', 'alice', 'bob', 'salary', NOW - 3600)  # different mode
    _decided(repo, 'r2', 'alice', 'carol', 'rent', NOW - 3600)  # different pair
    _decided(repo, 'r3', 'alice', 'bob', 'rent', NOW - 90_000)  # outside 24h
    _decided(repo, 'r4', 'alice', 'bob', 'rent', NOW - 90_001)
    repo.insert(_row('r5', 'alice', outcome=None, at=NOW))
    assert repo.claim_join('r5', invite_hash('invite-r5'), 'bob', now=NOW) == 'joined'


def test_undecided_rooms_do_not_consume_the_budget(tmp_path: Path) -> None:
    repo = Repository(str(tmp_path / 'd.db'))
    for i in range(3):
        repo.insert(_row(f'x{i}', 'alice', outcome=None, at=NOW - 100))
        repo.update(f'x{i}', b_user='bob', status='done')
    repo.insert(_row('y', 'alice', outcome=None, at=NOW))
    assert repo.claim_join('y', invite_hash('invite-y'), 'bob', now=NOW) == 'joined'


def test_total_pair_budget_spans_topics(tmp_path: Path) -> None:
    repo = Repository(str(tmp_path / 'd.db'))
    for i, mode in enumerate(('rent', 'salary', 'price', 'rent')):
        _decided(repo, f'r{i}', 'alice', 'bob', mode, NOW - 1000 - i)
    repo.insert(_row('x', 'alice', 'salary', outcome=None, at=NOW))
    # salary has only 1 decided room, yet the pair has 4 across topics
    assert repo.claim_join('x', invite_hash('invite-x'), 'bob', now=NOW) == 'pair_total_limit'


def test_fresh_accounts_cannot_probe_one_person_past_their_budget(tmp_path: Path) -> None:
    repo = Repository(str(tmp_path / 'd.db'))
    # victim "vic" answered 4 salary rooms against 4 different throwaway accounts
    for i in range(4):
        _decided(repo, f'v{i}', f'burner{i}', 'vic', 'salary', NOW - 500 - i)
    repo.insert(_row('v9', 'burner9', 'salary', outcome=None, at=NOW))
    assert repo.claim_join('v9', invite_hash('invite-v9'), 'vic', now=NOW) == 'user_limit'
    # and the same cap applies when the victim is the inviting side
    repo.insert(_row('v10', 'vic', 'salary', outcome=None, at=NOW))
    assert repo.claim_join('v10', invite_hash('invite-v10'), 'burner10', now=NOW) == 'creator_limit'
    repo.update('v10', status='failed')
    # a different topic is a different budget
    repo.insert(_row('v11', 'burner11', 'rent', outcome=None, at=NOW))
    assert repo.claim_join('v11', invite_hash('invite-v11'), 'vic', now=NOW) == 'joined'


def test_window_is_sliding_not_a_calendar_day(tmp_path: Path) -> None:
    repo = Repository(str(tmp_path / 'd.db'))
    _decided(repo, 'r1', 'alice', 'bob', 'rent', NOW - 86_399)  # just inside 24h
    _decided(repo, 'r2', 'alice', 'bob', 'rent', NOW - 86_398)
    repo.insert(_row('r3', 'alice', outcome=None, at=NOW))
    assert repo.claim_join('r3', invite_hash('invite-r3'), 'bob', now=NOW) == 'pair_limit'
    # one second later than r1's 24h mark the oldest room falls out of the window
    assert repo.claim_join('r3', invite_hash('invite-r3'), 'bob', now=NOW + 2) == 'joined'
