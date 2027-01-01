"""The Room drawing may only show what the lifecycle phase justifies."""

from __future__ import annotations

from playwright.sync_api import sync_playwright

from .conftest import LocalApp, launch_browser

PROBE = """(cases) => {
  const out = [];
  cases.forEach((c, i) => {
    const host = document.createElement('div'); host.id = 'probe' + i; document.body.appendChild(host);
    const m = MMMachine.mount(host); m.update(c);
    const q = (s) => host.querySelector(s);
    const op = (s) => parseFloat(getComputedStyle(q(s)).opacity);
    out.push({
      phase: c.phase, sim: !!c.simulated,
      tomb: op('.mc-tomb'), hazard: op('.mc-hazard'), stamp: op('.mc-stamp'),
      body: op('.mc-body'), caption: q('.mc-caption').textContent,
      tombWord: q('.mc-tomb-1').textContent, tombNote: q('.mc-tomb-3').textContent
    });
  });
  return out;
}"""

REAL = [
    {'phase': p, 'sealed': 2, 'outcome': 'overlap', 'name': 'mm-room-abc'}
    for p in ('destroy_pending', 'destroy_failed', 'destroyed')
] + [{'phase': 'creating'}, {'phase': 'sealing', 'sealed': 1}, {'phase': 'failed'}]
SIM = [
    {'phase': p, 'sealed': 2, 'outcome': 'overlap', 'simulated': True, 'name': 'mm-room-demo'}
    for p in ('destroy_pending', 'destroyed')
]


def test_machine_never_shows_gone_before_confirmation_and_labels_simulation(
    local_app: LocalApp,
) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page(reduced_motion='reduce')  # no animation: read final styles
        page.goto(local_app.desk_url + '/demo')
        page.add_style_tag(content='.mc-tomb,.mc-body,.mc-hazard{transition:none!important}')
        rows = {(r['phase'], r['sim']): r for r in page.evaluate(PROBE, REAL + SIM)}
        pend = rows[('destroy_pending', False)]
        assert pend['tomb'] == 0 and pend['body'] == 1  # nothing is "gone" while we wait
        assert 'Waiting for the Sprites API to answer 404' in pend['caption']
        fail = rows[('destroy_failed', False)]
        assert fail['hazard'] == 1 and fail['tomb'] == 0
        assert 'NOT confirmed gone' in fail['caption']
        gone = rows[('destroyed', False)]
        assert gone['tomb'] == 1 and gone['body'] == 0
        assert gone['tombWord'] == 'Gone' and '404' in gone['tombNote']
        assert 'Confirmed gone' in gone['caption']
        for key, row in rows.items():
            assert (row['stamp'] == 1) == key[1], key  # stamp exactly when simulated
        sim_gone = rows[('destroyed', True)]
        assert sim_gone['tombWord'] == 'Simulated' and 'nothing was deleted' in sim_gone['tombNote']
        assert 'Simulated destruction' in sim_gone['caption']
        sim_pend = rows[('destroy_pending', True)]
        assert sim_pend['caption'].startswith('Simulated')
        assert rows[('failed', False)]['caption'] == 'Never built. Nothing was stored.'
        browser.close()
