"""Record the real live Middleman flow at 1920x1080 with visible cursor, scrolling and zooms."""
from __future__ import annotations

import asyncio
import json
import shutil
from pathlib import Path

from playwright.async_api import BrowserContext, Page, async_playwright

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
EV = Path(r"C:\Users\USER\AppData\Local\Temp\opencode\mm-evidence")
PROFILES = Path(r"C:\Users\USER\AppData\Local\Temp\opencode\mm-profiles")
DESK = "https://mm-desk-catam.sprites.app"
VIEWPORT = {"width": 1440, "height": 900}
VIDEO_SIZE = {"width": 1920, "height": 1080}

CURSOR_JS = """
(() => {
  const c = document.createElement('div');
  c.id = '__mm_cursor';
  c.style.cssText = 'position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;width:22px;height:22px;';
  c.innerHTML = '<svg width="22" height="22" viewBox="0 0 22 22"><path d="M2 1 L2 18 L7 13 L10 20 L13 19 L10 12 L17 12 Z" fill="#0C0D10" stroke="#F6F7F9" stroke-width="1.4"/></svg>';
  document.documentElement.appendChild(c);
  const ring = document.createElement('div');
  ring.style.cssText = 'position:fixed;left:0;top:0;z-index:2147483646;pointer-events:none;width:0;height:0;border:2px solid #C8A95C;border-radius:50%;opacity:0;transition:width .35s,height .35s,opacity .35s,margin .35s;';
  document.documentElement.appendChild(ring);
  document.addEventListener('pointermove', e => {
    c.style.transform = `translate(${e.clientX}px,${e.clientY}px)`;
  });
  document.addEventListener('pointerdown', e => {
    ring.style.left = (e.clientX-24)+'px'; ring.style.top = (e.clientY-24)+'px';
    ring.style.width='48px'; ring.style.height='48px'; ring.style.opacity='1';
    setTimeout(()=>{ring.style.width='0';ring.style.height='0';ring.style.opacity='0';},220);
  });
})();
"""


async def cursor_to(page: Page, x: float, y: float, steps: int = 12) -> None:
    await page.mouse.move(x, y, steps=steps)
    await page.wait_for_timeout(120)


async def zoom(page: Page, scale: float = 1.18, origin: str = "50% 50%", ms: int = 900) -> None:
    await page.evaluate(
        """([s,o,ms]) => {
          document.documentElement.style.transition = `zoom ${ms}ms ease`;
          document.documentElement.style.transformOrigin = o;
          document.documentElement.style.zoom = String(s);
        }""",
        [scale, origin, ms],
    )
    await page.wait_for_timeout(ms + 150)


async def scroll(page: Page, delta: int, ms: int = 700) -> None:
    steps = 8
    for _ in range(steps):
        await page.mouse.wheel(0, delta / steps)
        await page.wait_for_timeout(ms / steps)
    await page.wait_for_timeout(250)


async def natural_type(page: Page, selector: str, text: str) -> None:
    await page.locator(selector).click()
    await page.wait_for_timeout(180)
    for ch in text:
        await page.keyboard.type(ch)
        await page.wait_for_timeout(65)
    await page.wait_for_timeout(250)


async def prepare_invite(page: Page) -> str:
    await page.wait_for_selector("#invite input", timeout=20000)
    val = await page.locator("#invite input").input_value()
    await page.evaluate(
        """() => {
          const i = document.querySelector('#invite input');
          if (i) i.value = 'https://mm-desk-catam.sprites.app/r/••••••••?i=••••••••••••';
        }"""
    )
    return val


async def seal_side(page: Page, amount: str, tag: str) -> None:
    await page.wait_for_selector("#audio", timeout=20000)
    await zoom(page, 1.12, "75% 40%", 700)
    await natural_type(page, "#audio", amount)
    await cursor_to(page, 1080, 470)
    await page.click("#hear")
    await page.wait_for_timeout(850)
    await zoom(page, 1.22, "75% 65%", 800)
    await cursor_to(page, 1040, 720)
    await scroll(page, 380, 600)
    await page.evaluate("""()=>document.querySelectorAll('#conditions .cond input').forEach(i=>i.checked=false)""")
    await page.wait_for_timeout(250)
    await page.screenshot(path=str(EV / f"film_{tag}_before_seal.png"))
    await cursor_to(page, 1060, 780)
    await page.click("#seal")
    await page.wait_for_timeout(1000)
    await zoom(page, 1.0, "50% 50%", 700)
    print(tag, "sealed:", await page.locator("#msg").inner_text())


async def main() -> None:
    timing = json.loads((HERE / "timing.json").read_text(encoding="utf-8"))
    if RAW.exists():
        shutil.rmtree(RAW)
    RAW.mkdir(parents=True)

    async with async_playwright() as p:
        ctx_a = await p.chromium.launch_persistent_context(
            str(PROFILES / "a"),
            channel="chrome",
            headless=False,
            viewport=VIEWPORT,
            record_video_dir=str(RAW),
            record_video_size=VIDEO_SIZE,
        )
        ctx_b = await p.chromium.launch_persistent_context(
            str(PROFILES / "b"),
            channel="chrome",
            headless=False,
            viewport=VIEWPORT,
            record_video_dir=str(RAW),
            record_video_size=VIDEO_SIZE,
        )
        await ctx_a.add_init_script(CURSOR_JS)
        await ctx_b.add_init_script(CURSOR_JS)
        pa = ctx_a.pages[0] if ctx_a.pages else await ctx_a.new_page()
        pb = ctx_b.pages[0] if ctx_b.pages else await ctx_b.new_page()
        await pa.set_viewport_size(VIEWPORT)
        await pb.set_viewport_size(VIEWPORT)

        timing["shots"] = {}

        # Scene 1: hero landing
        await pa.goto(DESK, wait_until="domcontentloaded", timeout=30000)
        await pa.wait_for_timeout(900)
        await zoom(pa, 1.14, "65% 45%", 1100)
        await cursor_to(pa, 620, 620, 18)
        await scroll(pa, 620, 900)
        await zoom(pa, 1.0, "50% 50%", 700)
        await cursor_to(pa, 1180, 240, 16)
        await pa.screenshot(path=str(EV / "film_01_hero.png"))
        timing["shots"]["hero"] = True

        # Scene 2: create page, choose rent + tenant
        await pa.click(".start-link")
        await pa.wait_for_selector(".mode-card[data-mode='rent']", timeout=20000)
        await pa.wait_for_timeout(700)
        await zoom(pa, 1.1, "50% 35%", 700)
        await cursor_to(pa, 420, 430, 16)
        await pa.click(".mode-card[data-mode='rent']")
        await pa.wait_for_timeout(600)
        await scroll(pa, 280, 500)
        await cursor_to(pa, 420, 620, 14)
        await pa.locator(".role-option", has_text="Tenant").click()
        await pa.wait_for_timeout(500)
        await pa.screenshot(path=str(EV / "film_02_create.png"))
        await cursor_to(pa, 420, 760, 14)
        await pa.click("#create-button")
        await pa.wait_for_url("**/room/**", timeout=60000)
        await pa.wait_for_timeout(1200)
        room_id = pa.url.rstrip("/").split("/")[-1]
        timing["room_id"] = room_id
        print("created room", room_id)

        # Scene 3: room ready + invite
        invite = await prepare_invite(pa)
        timing["shots"]["invite"] = True
        await zoom(pa, 1.15, "50% 60%", 800)
        await cursor_to(pa, 700, 620, 14)
        await pa.screenshot(path=str(EV / "film_03_ready.png"))
        await pa.click("a[href$='/ticket']")
        await pa.wait_for_selector("#audio", timeout=30000)
        await zoom(pa, 1.0, "50% 50%", 500)
        await pa.wait_for_timeout(500)
        await pa.screenshot(path=str(EV / "film_04_entry.png"))

        # Scene 4: A seals 850,000
        await seal_side(pa, "850,000", "a")
        await pa.wait_for_timeout(1200)

        # Scene 5: B joins with invite and seals 800,000 (overlap)
        await pb.goto(invite, wait_until="domcontentloaded", timeout=30000)
        await pb.wait_for_selector("#audio", timeout=20000)
        await zoom(pb, 1.08, "50% 40%", 700)
        await pb.wait_for_timeout(400)
        await pb.screenshot(path=str(EV / "film_05_b_entry.png"))
        await seal_side(pb, "800,000", "b")
        await pb.wait_for_timeout(2500)

        # Scene 6: verdict on both screens
        await pa.goto(f"{DESK}/room/{room_id}", wait_until="domcontentloaded", timeout=30000)
        await pb.goto(f"{DESK}/room/{room_id}", wait_until="domcontentloaded", timeout=30000)
        await pa.wait_for_timeout(2500)
        await zoom(pa, 1.18, "40% 45%", 1000)
        await cursor_to(pa, 500, 470, 14)
        verdict = await pa.locator("body").inner_text()
        timing["verdict"] = verdict[:500]
        print("VERDICT:", verdict[:400])
        await pa.screenshot(path=str(EV / "film_06_verdict.png"))
        await pb.screenshot(path=str(EV / "film_06_verdict_b.png"))
        timing["shots"]["verdict"] = True

        # Show 404 on sprite
        await zoom(pa, 1.0, "50% 50%", 600)
        r = await pa.goto("https://mm-room-" + room_id + "-catam.sprites.app/", wait_until="domcontentloaded", timeout=30000)
        timing["sprite_status"] = r.status if r else None
        print("sprite GET status", timing["sprite_status"])
        await pa.wait_for_timeout(800)
        await pa.goto(f"{DESK}/room/{room_id}", wait_until="domcontentloaded", timeout=30000)
        await pa.wait_for_timeout(1200)
        await pa.screenshot(path=str(EV / "film_07_gone.png"))

        videos = sorted(str(x) for x in RAW.glob("*.webm"))
        timing["videos"] = videos
        (HERE / "shots.json").write_text(json.dumps(timing, indent=2), encoding="utf-8")
        print("VIDEOS:", videos)
        await ctx_b.close()
        await ctx_a.close()


if __name__ == "__main__":
    asyncio.run(main())
