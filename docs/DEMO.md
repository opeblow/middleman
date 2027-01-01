# Judge experience: 60 to 90 seconds, no account, no second person

URL: `/demo` (local: `python scripts/local_run.py`, then http://127.0.0.1:8765/demo; live once the desk is redeployed:
https://mm-desk-catam.sprites.app/demo). It is also the second button on the landing page:
**"What are you expecting? Try it · 60 s, no account"**.

Everything on `/demo` is **synthetic and simulated**, and says so permanently: a dashed SIMULATION badge in the header, a
hatched, dashed, stamped drawing of the room, and a last step that reads "Destruction simulated, not confirmed". The page makes
no network requests (a test asserts it).
**Real:** the overlap rules (the same shared test vectors run against the Python room and the browser). **Simulated:** the room,
the recruiter Jordan, Northwind's budget, and the destruction.

## The scene

You are Maya in a final interview. Jordan, a recruiter (synthetic), asks the most expensive question in hiring:
*"Before I send the offer… what are you expecting?"* If you say your real minimum, it becomes your salary. If you stay silent
you look evasive. The product's answer is a third option.

## Script (60 to 90 s)

| Time | You do | What happens | What to notice |
|---|---|---|---|
| 0–8 s | Landing page → **What are you expecting? Try it** | The demo opens, no sign-in | The dilemma is on screen before any explanation |
| 8–20 s | Type `82,000`, press **Just tell Jordan** | "Jordan offers exactly $82,000. Their budget was $96,000. You left $14,000 on the table." | The cost of saying it first is felt, not explained. It is labelled a simulation of one plausible outcome, not a statistic |
| 20–25 s | **Put it in a room instead** | Back to the number | |
| 25–45 s | **Press and hold** "Hold to seal it in a room" (about 1 s) | A gold coin drops into your slot, Jordan's follows, the core thinks, the verdict glyph appears, the chassis dissolves | Every part of the drawing is a lifecycle state. Only the verdict survives |
| 45–60 s | Read **You overlap.** and the two cards | *Revealed:* "You overlap." *Stayed private:* your number and Jordan's budget | The number of bits that left the room: one |
| 60–75 s | Open **The room's life** and **Privacy receipt** | Five steps, last one "Destruction simulated, not confirmed". The receipt lists what is **not** claimed | Honesty is part of the product |
| 75–90 s | **Try another number** twice | The third attempt stops: "That is your limit for today" | It says outright that this counter is a browser-tab illustration, **not** a security control. Real rooms enforce it on the server |

Keyboard and assistive tech: **Enter** seals in one press (no hold). `prefers-reduced-motion` skips all staged delays.
Sound is **off by default** (toggle under the drawing); the whole experience is complete without it.

## Shot-by-shot recording plan (new launch film, ~75 s, 1080p + 9:16 cut)

Clips already captured from the final candidate in real Chrome (frame-by-frame screen capture, 25 s each):
`docs/review/video/solo-demo-desktop.mp4`, `solo-demo-mobile.mp4`. Use them as the solo segment; record the rest on the live desk once it passes qualification.

| # | Sec | Shot | On-screen line | Source |
|---|---|---|---|---|
| 1 | 0–5 | Close-up of Jordan's bubble; cursor in the number box | "What are you expecting?" | demo, record now |
| 2 | 5–14 | Type 82,000, press **Just tell Jordan**, the $14,000 card | "Say it first and it becomes your salary." | demo, exists |
| 3 | 14–30 | Back; press and hold; coin drops; core thinks; verdict glyph | "Or put it in a room." | demo, exists |
| 4 | 30–38 | Body dissolves, glyph remains, tombstone "Simulated" | "Only the answer survives." | demo, exists |
| 5 | 38–48 | Ledger: Revealed / Stayed private; receipt's *not claimed* list | "One bit out. Here is what we don't claim." | demo, exists |
| 6 | 48–62 | **Real room**, two accounts, phone on the right: invite, seal, verdict | "Now with two real people." | **live desk, not yet recorded** |
| 7 | 62–72 | Real room page: lifecycle reading *Destruction confirmed*; terminal showing the API's 404 | "Gone: the API says 404." | **live desk, only after step 3 of `LIVE-QUALIFICATION.md` passes** |
| 8 | 72–78 | Logo, "Two secrets in. One answer out." | tagline | exists |

Shots 6 and 7 must be the real thing. If destruction is not confirmed live, cut shot 7 and the word "gone" from the film.

## Is the existing launch film still suitable?

`production/launch-film/middleman-launch.mp4` (85 s): **no, not as the main submission video.** Reasons:
1. It shows the older build (rent flow, envelope hero, checklist lifecycle) and none of the new experience.
2. Its narration ends "then it self-destructs", a claim not verified live. The new lifecycle refuses to say "destroyed" without a 404.
3. It opens with the mechanism instead of a human dilemma.
Keep it as a fallback only if the new shots cannot be recorded, and then cut the self-destruct line. Nothing has been published or re-rendered.

## Two-account path (real rooms)

Sign in, **Salary → Candidate**, choose currency and period (both people see the same unit), **Make your computer**, send the invite to a
second browser/phone, each types a limit. Both watch the same machine and lifecycle; at the end the privacy receipt appears. This path needs a live desk and two accounts; see `docs/review/LIVE-QUALIFICATION.md`.
