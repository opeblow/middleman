from __future__ import annotations

import io
import json
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from middleman.adapters.box import BoxAdapter
from middleman.adapters.factory import AdapterBundle, build_adapters
from middleman.adapters.fakes import (
    FakeBoxAdapter,
    FakeDeepgramAdapter,
    FakePineconeAdapter,
    FakeSpritesAdapter,
    FakeWorkOSAdapter,
)
from middleman.config import Config
from middleman.desk.repository import Repository
from middleman.desk.routes import _safe_next
from middleman.desk.services import DeskService, ServiceError
from middleman.desk.test_report import render_tests_page
from middleman.domain.amounts import AmountError, parse_amount
from middleman.domain.conditions import MODES
from middleman.http_util import HttpError, read_body
from middleman.room.routes import _ENTRY_HTML
from middleman.security.csrf import csrf_token
from middleman.security.sessions import sign_session, verify_session_claims
from middleman.security.signatures import sign_body
from scripts import destroy_rooms


def _make_service(tmp_path: Path) -> tuple[DeskService, FakeSpritesAdapter]:
    config = Config(
        mode='fake',
        desk_url='http://desk.test',
        room_base_url='http://room.test',
        secret=b'test-secret-key-32-bytes-long!!',
        db_path=str(tmp_path / 'desk.db'),
    )
    fake_sprites = FakeSpritesAdapter(config.room_base_url)
    bundle = AdapterBundle(
        sprites=fake_sprites,
        deepgram=FakeDeepgramAdapter(),
        pinecone=FakePineconeAdapter(),
        box=FakeBoxAdapter(),
        workos=FakeWorkOSAdapter(config.desk_url),
        fake_sprites=fake_sprites,
    )
    return DeskService(config, bundle, Repository(config.db_path)), fake_sprites


@pytest.mark.unit
def test_post_destroy_verdict_requires_signature(tmp_path: Path) -> None:
    service, _ = _make_service(tmp_path)
    created = service.create_room('rent', 'tenant', 'alice')
    row = service.repo.get(created.id)
    assert row is not None
    key = bytes.fromhex(row.room_key)

    body = json.dumps({'room': created.id, 'outcome': 'overlap'}, separators=(',', ':')).encode()
    sig = sign_body(body, key)
    service.verdict(created.id, 'overlap', sig, body)

    # Wait for async finalize to complete destroy.
    for _ in range(50):
        cur = service.repo.get(created.id)
        if cur is not None and cur.destroyed_at is not None:
            break
        time.sleep(0.02)
    destroyed = service.repo.get(created.id)
    assert destroyed is not None and destroyed.destroyed_at is not None and destroyed.room_key == ''

    # Unauthenticated / forged probes for BOTH outcomes must get uniform 401 (no oracle).
    for candidate in ('overlap', 'no_overlap'):
        probe = json.dumps(
            {'room': created.id, 'outcome': candidate}, separators=(',', ':')
        ).encode()
        with pytest.raises(ServiceError) as exc:
            service.verdict(created.id, candidate, 'forged-sig', probe)
        assert exc.value.status == 401

    # Authentic replay with the original valid signature remains idempotent.
    service.verdict(created.id, 'overlap', sig, body)


@pytest.mark.unit
def test_destroy_room_is_serialized_per_room(tmp_path: Path) -> None:
    service, sprites = _make_service(tmp_path)
    created = service.create_room('rent', 'tenant', 'alice')
    calls = 0
    in_flight = 0
    overlap_seen = False
    orig_destroy = sprites.destroy_room

    def slow_destroy(name: str) -> None:
        nonlocal calls, in_flight, overlap_seen
        in_flight += 1
        if in_flight > 1:
            overlap_seen = True
        calls += 1
        time.sleep(0.05)
        in_flight -= 1
        orig_destroy(name)

    sprites.destroy_room = slow_destroy  # type: ignore[method-assign]
    threads = [threading.Thread(target=service.destroy_room, args=(created.id,)) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=5)

    assert not overlap_seen
    assert calls == 1


@pytest.mark.unit
def test_verdict_returns_before_slow_destroy(tmp_path: Path) -> None:
    service, sprites = _make_service(tmp_path)
    created = service.create_room('rent', 'tenant', 'alice')
    row = service.repo.get(created.id)
    assert row is not None
    key = bytes.fromhex(row.room_key)

    release = threading.Event()
    orig_destroy = sprites.destroy_room

    def blocked_destroy(name: str) -> None:
        release.wait(timeout=2)
        orig_destroy(name)

    sprites.destroy_room = blocked_destroy  # type: ignore[method-assign]
    body = json.dumps({'room': created.id, 'outcome': 'overlap'}, separators=(',', ':')).encode()
    sig = sign_body(body, key)

    start = time.monotonic()
    service.verdict(created.id, 'overlap', sig, body)
    elapsed = time.monotonic() - start
    assert elapsed < 0.5
    release.set()


@pytest.mark.unit
def test_box_folder_id_defaults_to_root_and_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('BOX_RECEIPTS_FOLDER_ID', raising=False)
    assert Config.from_env().box_folder_id == '0'
    assert BoxAdapter('https://box.example').folder_id == '0'
    assert BoxAdapter('https://box.example', '').folder_id == '0'

    monkeypatch.setenv('MM_MODE', 'real')
    monkeypatch.setenv('MM_SECRET', 'ab' * 32)
    monkeypatch.setenv('DESK_URL', 'https://desk.example')
    monkeypatch.setenv('DEEPGRAM_GATEWAY', 'https://dg.example')
    monkeypatch.setenv('PINECONE_GATEWAY', 'https://pc.example')
    monkeypatch.setenv('BOX_GATEWAY', 'https://box.example')
    monkeypatch.setenv('BOX_RECEIPTS_FOLDER_ID', '123456')
    monkeypatch.setenv('WORKOS_CLIENT_ID', 'cid')
    monkeypatch.setenv('WORKOS_AUTHKIT_URL', 'https://api.workos.com')

    cfg = Config.from_env()
    assert cfg.box_folder_id == '123456'
    bundle = build_adapters(cfg)
    assert isinstance(bundle.box, BoxAdapter)
    assert bundle.box.folder_id == '123456'


@pytest.mark.unit
def test_read_body_rejects_negative_and_bad_lengths() -> None:
    class DummyHandler:
        def __init__(self, header: str, data: bytes = b'') -> None:
            self.headers = {'Content-Length': header}
            self.rfile = io.BytesIO(data)

    for bad in ('-1', 'abc', '-999'):
        with pytest.raises(HttpError) as exc:
            read_body(DummyHandler(bad), 1024)  # type: ignore[arg-type]
        assert exc.value.status == 400

    with pytest.raises(HttpError) as exc_large:
        read_body(DummyHandler('2048', b'x' * 2048), 1024)  # type: ignore[arg-type]
    assert exc_large.value.status == 413


@pytest.mark.unit
def test_session_bound_csrf_and_safe_next_redirect() -> None:
    secret = b'k' * 32
    t1 = sign_session('alice', secret, now=1000)
    t2 = sign_session('alice', secret, now=1000)
    u1, sid1 = verify_session_claims(t1, secret, now=1001)
    u2, sid2 = verify_session_claims(t2, secret, now=1001)
    assert u1 == u2 == 'alice'
    assert sid1 and sid2 and sid1 != sid2
    assert csrf_token(u1, secret, sid1) != csrf_token(u2, secret, sid2)

    assert _safe_next('/create') == '/create'
    assert _safe_next('/r/abc?i=123') == '/r/abc?i=123'
    for unsafe in ('//evil.com', '/\\evil.com', 'https://evil.com', '/ok\r\nX-Inject: 1', ''):
        assert _safe_next(unsafe) == '/'


@pytest.mark.unit
def test_amount_precision_and_condition_cleanliness() -> None:
    assert parse_amount('4.1 million') == 4_100_000
    assert parse_amount('1.15 million') == 1_150_000
    assert parse_amount('eight hundred thousand and no pets') == 800_000
    with pytest.raises(AmountError):
        parse_amount('850,00')

    for spec in MODES.values():
        for cond in spec.conditions:
            assert cond.id == cond.id.strip(), f'whitespace in id: {cond.id!r}'
            for phrase in cond.phrases:
                assert phrase == phrase.strip(), f'whitespace in phrase: {phrase!r}'


@pytest.mark.unit
def test_destroy_failed_counts_active_and_prunes_invites(tmp_path: Path) -> None:
    service, sprites = _make_service(tmp_path)
    created = service.create_room('rent', 'tenant', 'alice')
    service.invites[(created.id, 'alice')] = created.invite

    service.repo.update(created.id, status='destroy_failed')
    assert service.repo.active_count() == 1
    assert service.active_room('alice') is not None

    # Destroy confirmation clears active status and prunes in-memory invite.
    sprites.rooms.pop(f'mm-room-{created.id}', None)
    assert service.destroy_room(created.id) is True
    assert service.repo.active_count() == 0
    assert (created.id, 'alice') not in service.invites


@pytest.mark.unit
def test_room_page_avoids_base64_and_double_escape() -> None:
    assert "createTextNode(' '+c.label+' ')" in _ENTRY_HTML
    assert "createTextNode(' '+esc(c.label)" not in _ENTRY_HTML
    assert 'data:image/webp;base64' not in _ENTRY_HTML


@pytest.mark.unit
def test_destroy_rooms_script_dry_run_default(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    service, _ = _make_service(tmp_path)
    created = service.create_room('rent', 'tenant', 'alice')

    rc = destroy_rooms.main([str(tmp_path / 'desk.db')])
    assert rc == 0
    out = capsys.readouterr().out
    assert f'would destroy: mm-room-{created.id}' in out
    row = service.repo.get(created.id)
    assert row is not None and row.destroyed_at is None


@pytest.mark.unit
def test_render_tests_page_escapes_and_summarizes() -> None:
    sample: dict[str, Any] = {
        'generated_at': '2027-01-01T00:00:00Z',
        'commit': '<script>bad</script>',
        'python_version': '3.12.3',
        'summary': {
            'automated_passed': 10,
            'automated_failed': 1,
            'automated_skipped': 0,
            'checks_passed': 4,
            'checks_total': 5,
            'audit_fixed': 13,
            'audit_total': 13,
        },
        'checks': [
            {
                'id': 'unit',
                'name': 'Unit tests',
                'command': 'python -m pytest tests/unit -q',
                'status': 'fail',
                'passed': 10,
                'failed': 1,
                'skipped': 0,
                'duration_seconds': 0.5,
                'details': '1 failed',
                'suites': [
                    {
                        'file': 'tests/unit/test_demo.py',
                        'passed': 10,
                        'failed': 1,
                        'skipped': 0,
                        'failures': ['test_x: AssertionError'],
                    }
                ],
            }
        ],
        'live_verification': [],
        'audit_findings': [],
        'security_invariants': [],
    }
    html = render_tests_page(sample)
    assert '&lt;script&gt;bad&lt;/script&gt;' in html
    assert '<script>bad</script>' not in html
    assert '4/5' in html
    assert '13/13' in html
    assert 'test_x: AssertionError' in html
