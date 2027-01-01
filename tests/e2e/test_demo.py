from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from .conftest import LocalApp, launch_browser

VECTORS = json.loads(
    (Path(__file__).resolve().parents[1] / 'fixtures' / 'rules_vectors.json').read_text()
)


def test_browser_rules_match_python_vectors(local_app: LocalApp) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page()
        page.goto(local_app.desk_url + '/demo')
        results = page.evaluate(
            """(vectors) => vectors.map(v => window.MMRules.decideMoney(v.payer, v.receiver))""",
            VECTORS,
        )
        assert results == [v['outcome'] for v in VECTORS]
        browser.close()


def test_solo_demo_journey_desktop_and_mobile(local_app: LocalApp, tmp_path: Path) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        for width, height in ((1440, 900), (390, 844)):
            ctx = browser.new_context(viewport={'width': width, 'height': height})
            page = ctx.new_page()
            errors: list[str] = []
            foreign: list[str] = []
            page.on('console', lambda m, e=errors: e.append(m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda x, e=errors: e.append(str(x)))
            page.on(
                'request',
                lambda r, f=foreign: (
                    f.append(r.url) if not r.url.startswith(local_app.desk_url) else None
                ),
            )
            page.goto(local_app.desk_url + '/demo')
            expect(page.get_by_text('DEMO DATA').first).to_be_visible()
            # first action is on screen without scrolling, even on a phone
            btn = page.get_by_role('button', name='Seal it')
            assert page.evaluate(
                "document.getElementById('seal-btn').getBoundingClientRect().top < innerHeight"
            )
            # negative path: empty and nonsense input are explained, nothing is sealed
            btn.click()
            expect(page.locator('#amount-error')).to_contain_text('whole amount')
            page.fill('#amount', 'lots')
            btn.click()
            expect(page.locator('#amount-error')).to_contain_text('whole amount')
            assert page.locator('#room-card').is_hidden()
            # happy path; $1,000 can never clear any demo landlord, so the verdict is certain
            page.fill('#amount', '$1,000')
            btn.click()
            expect(page.locator('#verdict-card')).to_be_visible(timeout=10_000)
            expect(page.locator('#verdict-title')).to_have_text('No overlap.')
            labels = page.locator('#lifecycle .lc-label').all_inner_texts()
            assert labels[-1] == 'Destruction simulated, not confirmed'
            assert all(
                'destroyed' not in t.lower() or 'not' in t.lower() or 'simulated' in t.lower()
                for t in labels
            )
            assert page.locator('#amount').input_value() == ''  # number not retained
            assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
            page.screenshot(path=str(tmp_path / f'demo-{width}.png'), full_page=True)
            # second room allowed, third is blocked by the inference guard
            page.get_by_role('button', name='Try another number').click()
            page.fill('#amount', '1,000')
            page.get_by_role('button', name='Seal it').click()
            expect(page.locator('#verdict-card')).to_be_visible(timeout=10_000)
            page.get_by_role('button', name='Try another number').click()
            expect(page.locator('#guard-card')).to_be_visible()
            expect(page.locator('#guard-card')).to_contain_text('2 times per 24 hours')
            page.get_by_role('button', name='Reset demo').last.click()
            expect(page.get_by_role('button', name='Seal it')).to_be_visible()
            assert not errors, errors
            assert not foreign, foreign
            ctx.close()
        browser.close()


def test_demo_respects_reduced_motion_and_keyboard(local_app: LocalApp) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page(reduced_motion='reduce')
        page.goto(local_app.desk_url + '/demo')
        page.fill('#amount', '5000')
        page.keyboard.press('Enter')  # submit from the keyboard
        expect(page.locator('#verdict-card')).to_be_visible(timeout=3000)  # no staged delays
        expect(page.locator('#verdict-title')).to_be_focused()  # focus moves to the result
        browser.close()


def test_landing_offers_the_solo_demo_without_moving_the_hero(local_app: LocalApp) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        page.goto(local_app.desk_url + '/')
        box = page.locator('.landing-hero .hero-cta').bounding_box()
        assert box is not None
        assert (round(box['x']), round(box['y'])) == (72, 594)  # reference position kept
        page.get_by_role('link', name='Try it solo · 60 seconds, no account').click()
        expect(page.get_by_role('heading', name='Try it alone. Sixty seconds.')).to_be_visible()
        browser.close()
