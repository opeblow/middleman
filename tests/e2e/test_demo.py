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


def _watch(page, local_app, errors, foreign):  # type: ignore[no-untyped-def]
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda x: errors.append(str(x)))
    page.on(
        'request',
        lambda r: foreign.append(r.url) if not r.url.startswith(local_app.desk_url) else None,
    )


def _hold(page) -> None:  # type: ignore[no-untyped-def]
    box = page.locator('#seal-btn').bounding_box()
    assert box is not None
    page.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    page.mouse.down()
    page.wait_for_timeout(1200)  # longer than the 900 ms hold
    page.mouse.up()


def test_solo_demo_journey_desktop_and_mobile(local_app: LocalApp, tmp_path: Path) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        for width, height in ((1440, 900), (390, 844)):
            ctx = browser.new_context(viewport={'width': width, 'height': height})
            page = ctx.new_page()
            errors: list[str] = []
            foreign: list[str] = []
            _watch(page, local_app, errors, foreign)
            page.goto(local_app.desk_url + '/demo')
            expect(page.get_by_text('SIMULATION').first).to_be_visible()
            # the first action is on screen without scrolling, even on a phone
            assert page.evaluate(
                "document.getElementById('seal-btn').getBoundingClientRect().bottom <= innerHeight"
            )
            # a short press must NOT seal (the commitment needs a deliberate hold)
            page.fill('#amount', '$82,000')
            page.locator('#seal-btn').click(delay=100)
            assert page.locator('#scene-room').is_hidden()
            # invalid input is explained and nothing is sealed
            page.fill('#amount', 'lots')
            page.keyboard.press('Enter')
            expect(page.locator('#amount-error')).to_contain_text('whole yearly amount')
            assert page.locator('#scene-room').is_hidden()
            # "just tell Jordan" shows the cost of saying it, and seals nothing
            page.fill('#amount', '$82,000')
            page.get_by_role('button', name='Just tell Jordan').click()
            expect(page.locator('#scene-told')).to_be_visible()
            page.get_by_role('button', name='Put it in a room instead').click()
            # the room path: 499,000 is above every synthetic budget, so the verdict is certain
            page.fill('#amount', '499,000')
            _hold(page)
            expect(page.locator('#scene-room')).to_be_visible()
            expect(page.locator('#machine[data-sim="true"]')).to_be_visible()
            expect(page.locator('#scene-verdict')).to_be_visible(timeout=20_000)
            expect(page.locator('#verdict-title')).to_have_text('No overlap.')
            labels = page.locator('#lifecycle .lc-label').all_text_contents()
            assert labels[-1] == 'Destruction simulated, not confirmed'
            assert page.locator('#machine .mc-tomb-1').text_content() == 'Simulated'
            assert page.locator('#machine .mc-stamp').is_visible()
            assert page.locator('#amount').input_value() == ''  # number not retained
            assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
            page.screenshot(path=str(tmp_path / f'demo-{width}.png'), full_page=True)
            # second room allowed, third is blocked by the illustrative guard
            page.get_by_role('button', name='Try another number').click()
            page.fill('#amount', '499,000')
            _hold(page)
            expect(page.locator('#scene-verdict')).to_be_visible(timeout=20_000)
            page.get_by_role('button', name='Try another number').click()
            expect(page.locator('#scene-guard')).to_be_visible()
            expect(page.locator('#scene-guard')).to_contain_text('2 times per 24 hours')
            expect(page.locator('#scene-guard')).to_contain_text('not a security control')
            page.get_by_role('button', name='Reset demo').last.click()
            expect(page.locator('#seal-btn')).to_be_visible()
            assert not errors, errors
            assert not foreign, foreign
            ctx.close()
        browser.close()


def test_demo_respects_reduced_motion_and_keyboard(local_app: LocalApp) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page(reduced_motion='reduce')
        page.goto(local_app.desk_url + '/demo')
        page.fill('#amount', '499000')
        page.keyboard.press('Enter')  # one keypress seals: no hold needed
        expect(page.locator('#scene-verdict')).to_be_visible(timeout=3000)  # no staged delays
        expect(page.locator('#verdict-title')).to_be_focused()  # focus moves to the result
        browser.close()


def test_demo_verdict_matches_rules_and_reveals_only_demo_data(local_app: LocalApp) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page(reduced_motion='reduce')
        page.goto(local_app.desk_url + '/demo')
        page.fill('#amount', '20000')  # below every synthetic budget, no conditions
        page.keyboard.press('Enter')
        expect(page.locator('#scene-verdict')).to_be_visible(timeout=3000)
        # 20,000 is under all three synthetic budgets; only the remote-refusing employer
        # needs a condition, and Maya did not ask for remote, so the rules say overlap.
        expect(page.locator('#verdict-title')).to_have_text('You overlap.')
        expect(page.locator('#led-demo')).to_contain_text(
            'Shown here only because Jordan is synthetic'
        )
        browser.close()


def test_landing_hero_leads_to_the_solo_demo_above_the_fold(local_app: LocalApp) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        for width, height in ((1440, 900), (390, 844)):
            page = browser.new_page(viewport={'width': width, 'height': height})
            errors: list[str] = []
            page.on('console', lambda m, e=errors: e.append(m.text) if m.type == 'error' else None)
            page.goto(local_app.desk_url + '/')
            cta = page.get_by_role('link', name='Try it in 60 seconds')
            expect(cta).to_be_visible()
            assert page.evaluate(
                "document.querySelector('.hero-cta').getBoundingClientRect().bottom <= innerHeight"
            )
            # the hero art is the labelled Room illustration, and it is alive
            expect(page.locator('#hero-room .mc-svg')).to_be_visible()
            assert page.locator('#hero-room .mc-stamp-text').text_content() == 'ILLUSTRATION'
            page.wait_for_timeout(3500)
            assert page.locator('.life-strip li.on').count() == 1
            assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
            assert not errors, errors
            if width == 1440:
                cta.click()
                expect(
                    page.get_by_role(
                        'heading', name='Say a number first, and it becomes your salary.'
                    )
                ).to_be_visible()
            page.close()
        browser.close()


def test_landing_respects_reduced_motion(local_app: LocalApp) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page(reduced_motion='reduce')
        page.goto(local_app.desk_url + '/')
        assert page.locator('#hero-room .mc-svg').get_attribute('data-phase') == 'destroy_pending'
        before = page.locator('.life-strip li.on').get_attribute('data-step')
        page.wait_for_timeout(2500)
        assert page.locator('.life-strip li.on').get_attribute('data-step') == before  # no loop
        browser.close()
