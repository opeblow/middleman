from __future__ import annotations

from playwright.sync_api import expect, sync_playwright

from .conftest import LocalApp, launch_browser

OVERLAP_JS = """() => {
  const a = document.getElementById('status-art-image').getBoundingClientRect();
  const els = [...document.querySelectorAll(
    '#headline,#body,#links .pill:not([hidden]),.life,#banner:not([hidden])')];
  return els.filter(e => { const r = e.getBoundingClientRect();
    return r.width && !(r.right <= a.left || r.left >= a.right || r.bottom <= a.top || r.top >= a.bottom);
  }).map(e => e.id || e.className);
}"""


def test_room_status_shows_lifecycle_without_overlap_at_every_width(local_app: LocalApp) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page()
        errors: list[str] = []
        page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda x: errors.append(str(x)))
        page.goto(local_app.desk_url + '/auth/login?next=%2Fcreate')
        page.get_by_label('Choose a demo account name').fill('layout-user')
        page.get_by_role('button', name='Continue to the demo').click()
        page.get_by_role('button', name='Rent Find a monthly range').click()
        page.get_by_role('button', name='Tenant').click()
        page.get_by_role('button', name='Make your computer').click()
        page.wait_for_url('**/room/**')
        expect(page.locator('#invite-url')).to_be_visible()
        states = page.locator('#lifecycle li').evaluate_all('e => e.map(x => x.dataset.state)')
        assert states == ['done', 'active', 'pending', 'pending', 'pending']
        assert page.locator('#privacy').is_hidden()  # no receipt before there is a verdict
        for width, height in (
            (1440, 900),
            (1101, 800),
            (1024, 768),
            (768, 900),
            (390, 844),
            (360, 800),
        ):
            page.set_viewport_size({'width': width, 'height': height})
            assert page.evaluate(OVERLAP_JS) == [], width
            assert page.evaluate('document.documentElement.scrollWidth === innerWidth'), width
        assert not errors, errors
        browser.close()
