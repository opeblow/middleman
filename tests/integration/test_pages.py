from __future__ import annotations

import json
import urllib.request

from .conftest import LocalApp


def _get(url: str) -> tuple[int, str]:
    with urllib.request.urlopen(url, timeout=10) as resp:
        return resp.status, resp.read().decode('utf-8')


def test_landing_is_valid_html_and_loads_app_script(local_app: LocalApp) -> None:
    status, body = _get(local_app.desk_url + '/')
    assert status == 200
    assert '<html' in body
    assert '</html>' in body
    assert '<script src="/static/js/app.js"></script>' in body
    assert '<a class="start-link" href="/create">' in body
    assert 'href="/tests"' in body
    for section in ('how-it-works', 'privacy', 'mistletoe-mode'):
        assert f'href="#{section}"' in body

    status, script = _get(local_app.desk_url + '/static/js/app.js')
    assert status == 200
    assert 'IntersectionObserver' in script


def test_security_headers_are_present(local_app: LocalApp) -> None:
    with urllib.request.urlopen(local_app.desk_url + '/', timeout=10) as response:
        assert response.headers['X-Content-Type-Options'] == 'nosniff'
        assert response.headers['Referrer-Policy'] == 'no-referrer'
        assert response.headers['X-Frame-Options'] == 'DENY'
        assert "frame-ancestors 'none'" in response.headers['Content-Security-Policy']


def test_tests_and_audit_routes_return_report(local_app: LocalApp) -> None:
    with urllib.request.urlopen(local_app.desk_url + '/tests', timeout=10) as response:
        assert response.status == 200
        assert response.headers['X-Frame-Options'] == 'DENY'
        html = response.read().decode('utf-8')
    assert 'What passed.' in html
    assert 'Audit fixes' in html
    assert '/api/tests' in html
    assert 'H-01' in html

    status, raw = _get(local_app.desk_url + '/api/tests')
    assert status == 200
    payload = json.loads(raw)
    assert 'summary' in payload
    assert 'checks' in payload
    assert 'live_verification' in payload
    assert 'audit_findings' in payload
