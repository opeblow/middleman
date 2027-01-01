from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from middleman.http_util import escape

_DATA_FILE = Path(__file__).resolve().parents[1] / 'web' / 'data' / 'test_report.json'
_TEMPLATE_FILE = Path(__file__).resolve().parents[1] / 'web' / 'templates' / 'tests.html'

_STATUS_LABEL = {
    'pass': 'PASS',
    'fail': 'FAIL',
    'partial': 'PARTIAL',
    'pending': 'NOT VERIFIED LIVE',
    'skipped': 'SKIPPED',
    'fixed': 'FIXED',
    'open': 'OPEN',
}


def load_test_report(path: Path | None = None) -> dict[str, Any]:
    target = path if path is not None else _DATA_FILE
    if not target.is_file():
        return {
            'generated_at': 'unavailable',
            'commit': 'unknown',
            'python_version': 'unknown',
            'summary': {
                'automated_passed': 0,
                'automated_failed': 0,
                'automated_skipped': 0,
                'checks_passed': 0,
                'checks_total': 0,
                'audit_fixed': 0,
                'audit_total': 0,
            },
            'checks': [],
            'live_verification': [],
            'audit_findings': [],
            'security_invariants': [],
        }
    loaded: Any = json.loads(target.read_text(encoding='utf-8'))
    return loaded if isinstance(loaded, dict) else {}


def _badge(status: str) -> str:
    norm = status.lower().strip()
    label = _STATUS_LABEL.get(norm, norm.upper())
    css = norm if norm in _STATUS_LABEL else 'pending'
    return f'<span class="badge badge-{escape(css)}">{escape(label)}</span>'


def _severity_badge(severity: str) -> str:
    norm = severity.lower().strip()
    css = norm if norm in ('high', 'medium', 'low') else 'low'
    return f'<span class="sev sev-{escape(css)}">{escape(norm.upper())}</span>'


def _render_checks(checks: list[dict[str, Any]]) -> str:
    if not checks:
        return '<p class="empty">No automated check results recorded yet. Run <code>python scripts/generate_test_report.py</code>.</p>'
    blocks: list[str] = []
    for chk in checks:
        status = str(chk.get('status', 'pending'))
        passed = int(chk.get('passed', 0) or 0)
        failed = int(chk.get('failed', 0) or 0)
        skipped = int(chk.get('skipped', 0) or 0)
        dur = chk.get('duration_seconds')
        dur_str = f'{float(dur):.2f}s' if isinstance(dur, (int, float)) else '—'
        suites_html = ''
        suites = chk.get('suites')
        if isinstance(suites, list) and suites:
            rows: list[str] = []
            for suite in suites:
                if not isinstance(suite, dict):
                    continue
                s_passed = int(suite.get('passed', 0) or 0)
                s_failed = int(suite.get('failed', 0) or 0)
                s_skipped = int(suite.get('skipped', 0) or 0)
                s_status = 'fail' if s_failed else ('pass' if s_passed else 'skipped')
                failures = suite.get('failures')
                fail_note = ''
                if isinstance(failures, list) and failures:
                    items = ''.join(f'<li><code>{escape(f)}</code></li>' for f in failures[:10])
                    fail_note = f'<ul class="failure-list">{items}</ul>'
                rows.append(
                    f'<tr data-status="{escape(s_status)}">'
                    f'<td><code>{escape(suite.get("file", ""))}</code>{fail_note}</td>'
                    f'<td class="num">{s_passed}</td>'
                    f'<td class="num">{s_failed}</td>'
                    f'<td class="num">{s_skipped}</td>'
                    f'<td>{_badge(s_status)}</td>'
                    '</tr>'
                )
            suites_html = (
                '<details class="suite-details"><summary>Per-file breakdown '
                f'({len(rows)} files)</summary>'
                '<div class="table-wrap"><table class="data-table"><thead>'
                '<tr><th>Test file</th><th class="num">Passed</th><th class="num">Failed</th>'
                '<th class="num">Skipped</th><th>Status</th></tr></thead>'
                f'<tbody>{"".join(rows)}</tbody></table></div></details>'
            )
        details_text = str(chk.get('details', '') or '').strip()
        details_html = (
            f'<p class="check-details">{escape(details_text)}</p>' if details_text else ''
        )
        blocks.append(
            f'<article class="check-card" data-status="{escape(status)}">'
            '<div class="check-head">'
            f'<div><h3>{escape(chk.get("name", ""))}</h3>'
            f'<code class="cmd">{escape(chk.get("command", ""))}</code></div>'
            f'{_badge(status)}'
            '</div>'
            '<div class="check-metrics">'
            f'<span><strong>{passed}</strong> passed</span>'
            f'<span><strong>{failed}</strong> failed</span>'
            f'<span><strong>{skipped}</strong> skipped</span>'
            f'<span><strong>{escape(dur_str)}</strong></span>'
            '</div>'
            f'{details_html}'
            f'{suites_html}'
            '</article>'
        )
    return ''.join(blocks)


def _render_live(items: list[dict[str, Any]]) -> str:
    rows: list[str] = []
    for item in items:
        status = str(item.get('status', 'pending'))
        rows.append(
            f'<tr data-status="{escape(status)}">'
            f'<td><strong>{escape(item.get("item", ""))}</strong></td>'
            f'<td>{escape(item.get("sponsor", ""))}</td>'
            f'<td>{_badge(status)}</td>'
            f'<td>{escape(item.get("evidence", ""))}</td>'
            f'<td class="muted-cell">{escape(item.get("date", "—"))}</td>'
            '</tr>'
        )
    return ''.join(rows)


def _render_audit(findings: list[dict[str, Any]]) -> str:
    rows: list[str] = []
    for f in findings:
        status = str(f.get('status', 'open'))
        sev = str(f.get('severity', 'low'))
        verified = str(f.get('verified_by', '') or '')
        verified_html = (
            f'<div class="verified-ref">Verified by: <code>{escape(verified)}</code></div>'
            if verified
            else ''
        )
        rows.append(
            f'<tr data-status="{escape(status)}" data-severity="{escape(sev)}">'
            f'<td><code>{escape(f.get("id", ""))}</code></td>'
            f'<td>{_severity_badge(sev)}</td>'
            f'<td><strong>{escape(f.get("title", ""))}</strong>'
            f'<div class="loc"><code>{escape(f.get("location", ""))}</code></div></td>'
            f'<td>{escape(f.get("resolution", ""))}{verified_html}</td>'
            f'<td>{_badge(status)}</td>'
            '</tr>'
        )
    return ''.join(rows)


def _render_invariants(invariants: list[dict[str, Any]]) -> str:
    cards: list[str] = []
    for inv in invariants:
        status = str(inv.get('status', 'pending'))
        cards.append(
            '<article class="inv-card">'
            f'<div class="inv-head"><h3>{escape(inv.get("control", ""))}</h3>{_badge(status)}</div>'
            f'<p>{escape(inv.get("notes", ""))}</p>'
            '</article>'
        )
    return ''.join(cards)


def _dict_list(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def render_tests_page(report: dict[str, Any] | None = None) -> str:
    data = report if report is not None else load_test_report()
    raw_summary = data.get('summary')
    summary: dict[str, Any] = raw_summary if isinstance(raw_summary, dict) else {}
    passed = int(summary.get('automated_passed', 0) or 0)
    failed = int(summary.get('automated_failed', 0) or 0)
    skipped = int(summary.get('automated_skipped', 0) or 0)
    checks_passed = int(summary.get('checks_passed', 0) or 0)
    checks_total = int(summary.get('checks_total', 0) or 0)
    audit_fixed = int(summary.get('audit_fixed', 0) or 0)
    audit_total = int(summary.get('audit_total', 0) or 0)

    checks = _dict_list(data.get('checks'))
    live = _dict_list(data.get('live_verification'))
    audit = _dict_list(data.get('audit_findings'))
    invariants = _dict_list(data.get('security_invariants'))

    overall = (
        'fail'
        if failed > 0
        else ('pass' if checks_total > 0 and checks_passed == checks_total else 'partial')
    )

    template = _TEMPLATE_FILE.read_text(encoding='utf-8')
    replacements = {
        '__OVERALL_BADGE__': _badge(overall),
        '__COMMIT__': escape(data.get('commit', 'unknown')),
        '__GENERATED_AT__': escape(data.get('generated_at', 'unknown')),
        '__PYTHON_VERSION__': escape(data.get('python_version', 'unknown')),
        '__AUTO_PASSED__': str(passed),
        '__AUTO_FAILED__': str(failed),
        '__AUTO_SKIPPED__': str(skipped),
        '__CHECKS_RATIO__': f'{checks_passed}/{checks_total}',
        '__AUDIT_RATIO__': f'{audit_fixed}/{audit_total}',
        '__CHECKS_HTML__': _render_checks(checks),
        '__LIVE_ROWS__': _render_live(live),
        '__AUDIT_ROWS__': _render_audit(audit),
        '__INVARIANTS_HTML__': _render_invariants(invariants),
    }
    html_out = template
    for key, val in replacements.items():
        html_out = html_out.replace(key, val)
    return html_out
