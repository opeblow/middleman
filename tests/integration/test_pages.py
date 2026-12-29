from __future__ import annotations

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

    status, script = _get(local_app.desk_url + '/static/js/app.js')
    assert status == 200
    assert '/create' in script
