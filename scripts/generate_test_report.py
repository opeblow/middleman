"""Run automated verification suites and emit src/middleman/web/data/test_report.json.

Uses only the Python standard library (JUnit XML parsing via xml.etree.ElementTree).
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = ROOT / 'src' / 'middleman' / 'web' / 'data' / 'test_report.json'

LIVE_VERIFICATION: list[dict[str, str]] = [
    {
        'item': 'Desk live deployment',
        'sponsor': 'Fly.io Sprites',
        'status': 'pass',
        'evidence': 'Public landing page and /create served at https://mm-desk-catam.sprites.app',
        'date': '30 Dec 2026 / commit 1ffdd66',
    },
    {
        'item': 'Room created',
        'sponsor': 'Fly.io Sprites',
        'status': 'pass',
        'evidence': 'shots.json recorded room_id 2008b3628e90a0f2 and navigation to /room/<id>',
        'date': '30 Dec 2026 / commit 1ffdd66',
    },
    {
        'item': 'Invite & second sign-in',
        'sponsor': 'WorkOS AuthKit',
        'status': 'pass',
        'evidence': 'Party B joined via invite URL and reached room entry screen (film_05_b_entry.png)',
        'date': '30 Dec 2026 / commit 1ffdd66',
    },
    {
        'item': 'Typed limit & verdict',
        'sponsor': 'Room rules (Python)',
        'status': 'pass',
        'evidence': '850,000 vs 800,000 produced verdict "You overlap" on both browsers',
        'date': '30 Dec 2026 / commit 1ffdd66',
    },
    {
        'item': 'Room destroyed (404 check)',
        'sponsor': 'Fly.io Sprites',
        'status': 'partial',
        'evidence': 'Desk showed gone screen, but direct GET returned HTTP 200 at check time (not 404)',
        'date': '30 Dec 2026 / commit 1ffdd66',
    },
    {
        'item': 'Voice input & TTS',
        'sponsor': 'Deepgram',
        'status': 'pending',
        'evidence': 'Not yet verified live (launch film used typed input only)',
        'date': '—',
    },
    {
        'item': 'Condition suggestions query',
        'sponsor': 'Pinecone',
        'status': 'pending',
        'evidence': 'Implemented and tested with fake HTTP; no live query evidence recorded yet',
        'date': '—',
    },
    {
        'item': 'Receipt upload & download',
        'sponsor': 'Box',
        'status': 'pending',
        'evidence': 'folder_id bug fixed (defaults to "0"); not yet verified against live Box folder',
        'date': '—',
    },
    {
        'item': 'Mistletoe yes/no flow',
        'sponsor': 'Room rules (Python)',
        'status': 'pending',
        'evidence': 'Verified in unit/integration/e2e fakes; live-site run used rent mode only',
        'date': '—',
    },
]

AUDIT_FINDINGS: list[dict[str, str]] = [
    {
        'id': 'H-01',
        'severity': 'high',
        'title': 'Unauthenticated post-destroy verdict oracle',
        'location': 'src/middleman/desk/services.py, repository.py',
        'status': 'fixed',
        'resolution': 'Store SHA-256 digest of verified X-Signature before erasing ROOM_KEY; reject post-destroy replays without a matching signature with 401 before comparing outcomes.',
        'verified_by': 'tests/unit/test_audit_fixes.py::test_post_destroy_verdict_requires_signature',
    },
    {
        'id': 'H-02',
        'severity': 'high',
        'title': 'Synchronous sweep() on every HTTP request & concurrent destroy storms',
        'location': 'src/middleman/desk/routes.py, services.py, server.py',
        'status': 'fixed',
        'resolution': 'Removed synchronous sweep() from HTTP dispatch and get_room(); added per-room destroy locks and a single background sweeper thread.',
        'verified_by': 'tests/unit/test_audit_fixes.py::test_destroy_room_is_serialized_per_room',
    },
    {
        'id': 'H-03',
        'severity': 'high',
        'title': 'Room self-destructs mid-verdict HTTP callback',
        'location': 'src/middleman/desk/services.py, room/routes.py',
        'status': 'fixed',
        'resolution': 'Desk verdict() persists outcome and schedules receipt upload + destruction asynchronously before returning 200; room dispatches report_if_ready() off the POST handler thread.',
        'verified_by': 'tests/unit/test_audit_fixes.py::test_verdict_returns_before_slow_destroy',
    },
    {
        'id': 'H-04',
        'severity': 'high',
        'title': 'Real-mode Box adapter sent empty parent folder_id="" and swallowed errors',
        'location': 'src/middleman/config.py, adapters/box.py, factory.py, desk/services.py',
        'status': 'fixed',
        'resolution': 'Wired BOX_RECEIPTS_FOLDER_ID into Config and RealBoxAdapter (defaulting to "0") and added sanitized warning logging on upload failure.',
        'verified_by': 'tests/unit/test_audit_fixes.py::test_box_folder_id_defaults_to_root_and_overrides',
    },
    {
        'id': 'M-01',
        'severity': 'medium',
        'title': 'Unvalidated Content-Length in _hear, /auth/logout, and _fake_login_post',
        'location': 'src/middleman/room/routes.py, desk/routes.py',
        'status': 'fixed',
        'resolution': 'Routed all three handlers through http_util.read_body() with strict size caps and negative/non-integer rejection.',
        'verified_by': 'tests/unit/test_audit_fixes.py::test_read_body_rejects_negative_and_bad_lengths',
    },
    {
        'id': 'M-02',
        'severity': 'medium',
        'title': 'Static per-user CSRF token, backslash open-redirect, unbounded OAuth map',
        'location': 'src/middleman/security/sessions.py, csrf.py, desk/routes.py',
        'status': 'fixed',
        'resolution': 'Bound CSRF tokens to per-session sid claims, rejected backslash/control-char/scheme next URLs, and capped pending OAuth states at 1,000.',
        'verified_by': 'tests/unit/test_audit_fixes.py::test_session_bound_csrf_and_safe_next_redirect',
    },
    {
        'id': 'M-03',
        'severity': 'medium',
        'title': 'Float truncation in parse_amount ("4.1 million" -> 4099999), brittle word parser & condition whitespace typos',
        'location': 'src/middleman/domain/amounts.py, conditions.py',
        'status': 'fixed',
        'resolution': 'Switched scaled decimals to exact Decimal math, validated thousand commas, fixed trailing-phrase spoken numbers, and trimmed " toilets" / " NEPA".',
        'verified_by': 'tests/unit/test_audit_fixes.py::test_amount_precision_and_condition_cleanliness',
    },
    {
        'id': 'M-04',
        'severity': 'medium',
        'title': 'ACTIVE_STATUSES omitted destroy_failed and invites dict was never pruned',
        'location': 'src/middleman/desk/repository.py, services.py',
        'status': 'fixed',
        'resolution': 'Aligned ACTIVE_STATUSES with active_room() by including destroy_failed and pruned in-memory invites on join, fail, and destroy.',
        'verified_by': 'tests/unit/test_audit_fixes.py::test_destroy_failed_counts_active_and_prunes_invites',
    },
    {
        'id': 'M-05',
        'severity': 'medium',
        'title': '1.43 MB base64-inlined room HTML, double-escaped labels, and 1.5s polling DOM clobber',
        'location': 'src/middleman/desk/bundle.py, room/routes.py, desk/routes.py',
        'status': 'fixed',
        'resolution': 'Served room artwork via GET assets/speak.{webp,png}, cached room_files() reads, removed double escaping in createTextNode, and rendered invite/verdict controls once per state transition.',
        'verified_by': 'tests/unit/test_audit_fixes.py::test_room_page_avoids_base64_and_double_escape',
    },
    {
        'id': 'L-01',
        'severity': 'low',
        'title': 'Runtime local_state SQLite DBs and room JSONs committed to git',
        'location': '.gitignore, local_state/',
        'status': 'fixed',
        'resolution': 'Untracked local_state/ artifacts and added local_state/ to .gitignore.',
        'verified_by': 'git status / .gitignore',
    },
    {
        'id': 'L-02',
        'severity': 'low',
        'title': '8 unreferenced template and CSS files in src/middleman/web/',
        'location': 'src/middleman/web/templates/, static/css/',
        'status': 'fixed',
        'resolution': 'Removed dead gone/speak/verdict templates and unused stylesheets.',
        'verified_by': 'scripts/deploy_desk.py file set',
    },
    {
        'id': 'L-03',
        'severity': 'low',
        'title': 'scripts/destroy_rooms.py was a print-only stub',
        'location': 'scripts/destroy_rooms.py',
        'status': 'fixed',
        'resolution': 'Preserved safe dry-run default and implemented --apply to destroy Sprites, verify 404, and update desk SQLite.',
        'verified_by': 'tests/unit/test_audit_fixes.py::test_destroy_rooms_script_dry_run_default',
    },
    {
        'id': 'L-04',
        'severity': 'low',
        'title': 'Documentation drift across README, SECURITY, ARCHITECTURE, and SETUP',
        'location': 'README.md, SECURITY.md, docs/ARCHITECTURE.md, docs/SETUP.md',
        'status': 'fixed',
        'resolution': 'Aligned state.json, ROOM_KEY, Pinecone status, Sprites token scope, BOX_RECEIPTS_FOLDER_ID, and background sweeper docs.',
        'verified_by': 'Manual doc review',
    },
]

SECURITY_INVARIANTS: list[dict[str, str]] = [
    {
        'control': 'Limits never reach the Desk',
        'status': 'pass',
        'notes': 'Verified in integration tests with fakes: amounts are absent from desk SQLite, desk responses, and receipts.',
    },
    {
        'control': 'Authenticated post-destroy verdict replays',
        'status': 'pass',
        'notes': 'Verdict signature digest is verified before inspecting outcomes, eliminating unauthenticated outcome probing.',
    },
    {
        'control': 'Session-bound CSRF & strict cookie flags',
        'status': 'pass',
        'notes': 'HttpOnly, SameSite=Lax (Secure in real mode), per-session sid-bound CSRF tokens, and validated next redirects.',
    },
    {
        'control': 'Atomic capacity & single-use invite claims',
        'status': 'pass',
        'notes': 'SQLite BEGIN IMMEDIATE transactions enforce max 2 concurrent rooms and prevent race conditions on invite join.',
    },
    {
        'control': 'Operator / host trust boundary',
        'status': 'partial',
        'notes': 'Honest limitation: room state and active ROOM_KEY are not encrypted against a compromised Fly/Sprites host operator.',
    },
    {
        'control': 'Live 404 destruction confirmation',
        'status': 'partial',
        'notes': 'Verified with fakes; live Sprite check recorded HTTP 200 at film time and requires re-verification after async destroy fix.',
    },
]


def _git_commit() -> str:
    try:
        out = subprocess.check_output(
            ['git', 'rev-parse', '--short', 'HEAD'],
            cwd=str(ROOT),
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return out or 'unknown'
    except Exception:
        return 'unknown'


def _parse_junit(xml_path: Path) -> tuple[int, int, int, list[dict[str, Any]]]:
    if not xml_path.is_file():
        return 0, 0, 0, []
    tree = ET.parse(xml_path)
    root = tree.getroot()
    by_file: dict[str, dict[str, Any]] = {}
    passed = 0
    failed = 0
    skipped = 0
    for tc in root.iter('testcase'):
        classname = tc.attrib.get('classname', '')
        name = tc.attrib.get('name', '')
        file_key = tc.attrib.get('file') or classname.replace('.', '/') + '.py'
        entry = by_file.setdefault(
            file_key, {'file': file_key, 'passed': 0, 'failed': 0, 'skipped': 0, 'failures': []}
        )
        failure = tc.find('failure')
        error = tc.find('error')
        skip = tc.find('skipped')
        if failure is not None or error is not None:
            failed += 1
            entry['failed'] += 1
            msg = failure if failure is not None else error
            short_msg = ''
            if msg is not None:
                short_msg = (msg.attrib.get('message') or '').splitlines()[0][:140]
            entry['failures'].append(f'{name}: {short_msg}' if short_msg else name)
        elif skip is not None:
            skipped += 1
            entry['skipped'] += 1
        else:
            passed += 1
            entry['passed'] += 1
    suites = sorted(by_file.values(), key=lambda s: str(s['file']))
    return passed, failed, skipped, suites


def _run_pytest_group(group_id: str, name: str, path: str) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmpdir:
        junit_path = Path(tmpdir) / f'{group_id}.xml'
        cmd = [sys.executable, '-m', 'pytest', path, '-q', f'--junitxml={junit_path}']
        start = time.monotonic()
        proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=False)
        duration = round(time.monotonic() - start, 2)
        passed, failed, skipped, suites = _parse_junit(junit_path)
    status = 'pass' if proc.returncode == 0 and failed == 0 else 'fail'
    tail = (proc.stdout + '\n' + proc.stderr).strip().splitlines()
    summary_line = tail[-1] if tail else ''
    return {
        'id': group_id,
        'name': name,
        'command': f'python -m pytest {path} -q',
        'status': status,
        'passed': passed,
        'failed': failed,
        'skipped': skipped,
        'duration_seconds': duration,
        'details': summary_line[:240],
        'suites': suites,
    }


def _run_tool_check(check_id: str, name: str, args: list[str], display_cmd: str) -> dict[str, Any]:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, '-m', *args], cwd=str(ROOT), capture_output=True, text=True, check=False
    )
    duration = round(time.monotonic() - start, 2)
    ok = proc.returncode == 0
    combined = (proc.stdout + '\n' + proc.stderr).strip()
    first_line = combined.splitlines()[0] if combined else ('Passed' if ok else 'Failed')
    return {
        'id': check_id,
        'name': name,
        'command': display_cmd,
        'status': 'pass' if ok else 'fail',
        'passed': 1 if ok else 0,
        'failed': 0 if ok else 1,
        'skipped': 0,
        'duration_seconds': duration,
        'details': first_line[:240],
        'suites': [],
    }


def generate_report(*, include_e2e: bool = False) -> dict[str, Any]:
    checks: list[dict[str, Any]] = [
        _run_pytest_group('unit', 'Unit tests', 'tests/unit'),
        _run_pytest_group('integration', 'Integration tests', 'tests/integration'),
    ]
    if include_e2e:
        checks.append(_run_pytest_group('e2e', 'Browser E2E tests (Playwright)', 'tests/e2e'))
    else:
        checks.append(
            {
                'id': 'e2e',
                'name': 'Browser E2E tests (Playwright)',
                'command': 'python -m pytest tests/e2e -q',
                'status': 'skipped',
                'passed': 0,
                'failed': 0,
                'skipped': 0,
                'duration_seconds': 0.0,
                'details': 'Run with --include-e2e when Playwright Chromium is available.',
                'suites': [],
            }
        )
    checks.extend(
        [
            _run_tool_check(
                'mypy', 'Type check (mypy strict)', ['mypy', 'src'], 'python -m mypy src'
            ),
            _run_tool_check(
                'ruff_lint',
                'Lint (ruff check)',
                ['ruff', 'check', 'src', 'tests', 'scripts'],
                'python -m ruff check src tests scripts',
            ),
            _run_tool_check(
                'ruff_format',
                'Format (ruff format --check)',
                ['ruff', 'format', '--check', 'src', 'tests', 'scripts'],
                'python -m ruff format --check src tests scripts',
            ),
        ]
    )

    test_checks = [c for c in checks if c['id'] in ('unit', 'integration', 'e2e')]
    auto_passed = sum(int(c['passed']) for c in test_checks)
    auto_failed = sum(int(c['failed']) for c in test_checks)
    auto_skipped = sum(int(c['skipped']) for c in test_checks)
    executed = [c for c in checks if c['status'] != 'skipped']
    checks_passed = sum(1 for c in executed if c['status'] == 'pass')
    audit_fixed = sum(1 for f in AUDIT_FINDINGS if f['status'] == 'fixed')

    return {
        'generated_at': datetime.now(UTC).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'commit': _git_commit(),
        'python_version': platform.python_version(),
        'summary': {
            'automated_passed': auto_passed,
            'automated_failed': auto_failed,
            'automated_skipped': auto_skipped,
            'checks_passed': checks_passed,
            'checks_total': len(executed),
            'audit_fixed': audit_fixed,
            'audit_total': len(AUDIT_FINDINGS),
        },
        'checks': checks,
        'live_verification': LIVE_VERIFICATION,
        'audit_findings': AUDIT_FINDINGS,
        'security_invariants': SECURITY_INVARIANTS,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Generate /tests verification JSON report.')
    parser.add_argument(
        '--include-e2e',
        action='store_true',
        help='Also run Playwright browser tests in tests/e2e.',
    )
    parser.add_argument(
        '--output',
        type=Path,
        default=OUTPUT_PATH,
        help='Destination JSON report path.',
    )
    args = parser.parse_args(argv)
    report = generate_report(include_e2e=args.include_e2e)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    summary = report['summary']
    print(
        f'Wrote {args.output} — tests: {summary["automated_passed"]} passed, '
        f'{summary["automated_failed"]} failed; checks: {summary["checks_passed"]}/{summary["checks_total"]}; '
        f'audit: {summary["audit_fixed"]}/{summary["audit_total"]} fixed'
    )
    return (
        0
        if summary['automated_failed'] == 0 and summary['checks_passed'] == summary['checks_total']
        else 1
    )


if __name__ == '__main__':
    sys.exit(main())
