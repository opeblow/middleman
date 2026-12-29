from __future__ import annotations

from playwright.sync_api import sync_playwright

from .conftest import LocalApp


def test_landing_loads(local_app: LocalApp) -> None:
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.goto(local_app.desk_url + '/')
        assert 'Two secrets in.' in page.content() or page.title() == ''
        # The app script tag must be present.
        assert page.locator('script[src="/static/js/app.js"]').count() == 1
        browser.close()
