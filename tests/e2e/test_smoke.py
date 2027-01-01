from __future__ import annotations

from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from .conftest import LocalApp, launch_browser


def test_landing_loads(local_app: LocalApp, tmp_path: Path) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        page.goto(local_app.desk_url + '/')
        expect(
            page.get_by_role('heading', name='Two secrets in. One answer out. No peeking across.')
        ).to_be_visible()
        # The app script tag must be present.
        assert page.locator('script[src="/static/js/app.js"]').count() == 1
        expect(page.locator('.start-link')).to_be_visible()
        expect(page.locator('.landing-hero .hero-cta')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollHeight > window.innerHeight')
        assert page.evaluate('document.documentElement.scrollWidth === window.innerWidth')
        page.screenshot(path=str(tmp_path / 'landing-desktop.png'))
        favicon = page.request.get(local_app.desk_url + '/static/assets/favicon.svg')
        assert favicon.status == 200
        assert favicon.headers['content-type'].startswith('image/svg+xml')

        for label, section in (
            ('How it works', 'how-it-works'),
            ('Privacy', 'privacy'),
            ('Mistletoe mode', 'mistletoe-mode'),
        ):
            page.get_by_role('navigation', name='Main navigation').get_by_role(
                'link', name=label
            ).click()
            assert page.url.endswith('#' + section)
            expect(page.locator('#' + section)).to_be_visible()

        mobile = browser.new_page(viewport={'width': 390, 'height': 844})
        mobile.goto(local_app.desk_url + '/')
        expect(mobile.locator('.landing-hero .hero-cta')).to_be_visible()
        assert mobile.evaluate('document.documentElement.scrollWidth === window.innerWidth')
        assert mobile.evaluate(
            "document.querySelector('.landing-hero .hero-cta').getBoundingClientRect().bottom <= window.innerHeight"
        )
        mobile.screenshot(path=str(tmp_path / 'landing-mobile.png'))
        browser.close()
