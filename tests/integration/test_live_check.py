"""The owner's read-only live check, exercised against the local build only."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from .conftest import LocalApp

_SPEC = importlib.util.spec_from_file_location(
    'live_check', Path(__file__).resolve().parents[2] / 'scripts' / 'live_check.py'
)
assert _SPEC and _SPEC.loader
live_check = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(live_check)


def test_refuses_without_owner_approval(capsys: pytest.CaptureFixture[str]) -> None:
    assert live_check.main(['--base', 'http://127.0.0.1:1']) == 2
    assert 'owner-approved' in capsys.readouterr().err


def test_sprite_and_token_file_go_together() -> None:
    assert live_check.main(['--base', 'http://x', '--owner-approved', '--sprite', 'mm-room-a']) == 2


def test_passes_against_the_local_build_and_writes_evidence(
    local_app: LocalApp, tmp_path: Path
) -> None:
    out = tmp_path / 'evidence.json'
    code = live_check.main(
        ['--base', local_app.desk_url, '--owner-approved', '--evidence', str(out)]
    )
    data = json.loads(out.read_text())
    assert code == 0, [r for r in data['results'] if not r['ok']]
    assert len(data['results']) >= 6
    assert 'token' not in out.read_text().lower()


def test_fails_loudly_when_nothing_answers() -> None:
    assert live_check.main(['--base', 'http://127.0.0.1:9', '--owner-approved']) == 1
