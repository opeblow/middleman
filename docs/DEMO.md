# Judge experience: 60 to 90 seconds, no account, no second person

URL: `/demo` (local: `python scripts/local_run.py`, then http://127.0.0.1:8765/demo; live once the desk is redeployed:
https://mm-desk-catam.sprites.app/demo). It is also the second button on the landing page:
**"Try it in 60 seconds"** (the primary button under the headline *Say your number without saying it.*).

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
| 0–8 s | Landing page: watch the Room loop once (Born, Sealed, Answered, Gone), press **Try it in 60 seconds** | The demo opens, no sign-in | The purpose is visible before any reading |
| 8–20 s | Type `82,000`, press **Just tell Jordan** | A dashed, hatched card: "Make-believe: Jordan offers exactly $82,000." with the stated assumption and the line "Real recruiters vary; many offer more than a candidate asks." | The cost of saying it first is felt, but the card is unmistakably a hypothetical: invented numbers, not a statistic, not a prediction |
| 20–25 s | **Put it in a room instead** | Back to the number | |
| 25–45 s | **Press and hold** "Hold to seal it in a room" (about 1 s) | A gold coin drops into your slot, Jordan's follows, the core thinks, the verdict glyph appears, the chassis dissolves | Every part of the drawing is a lifecycle state. Only the verdict survives |
| 45–60 s | Read **You overlap.** and the two cards | *Revealed:* "You overlap." *Stayed private:* your number and Jordan's budget | The number of bits that left the room: one |
| 60–75 s | Open **The room's life** and **Privacy receipt** | Five steps, last one "Destruction simulated, not confirmed". The receipt lists what is **not** claimed | Honesty is part of the product |
| 75–90 s | **Try another number** twice | The third attempt stops: "That is your limit for today" | It says outright that this counter is a browser-tab illustration, **not** a security control. Real rooms enforce it on the server |

Keyboard and assistive tech: **Enter** seals in one press (no hold). `prefers-reduced-motion` skips all staged delays.
Sound is **off by default** (toggle under the drawing); the whole experience is complete without it.

## Film

The final film plan is `production/launch-film-v2/STORYBOARD.md`: a 75 s cut whose spine is the disposable computer's life
(**Born, Sealed, Answered, Gone**), with every shot tagged LIVE, LOCAL or ILLUSTRATION. Raw local captures already exist in `docs/review/video/final3-*.mp4`.
The shots that must be LIVE (real room on Fly, the 404) are still to be recorded by the owner after `docs/review/LIVE-QUALIFICATION.md` steps G0 to G4.

`production/launch-film/middleman-launch.mp4` (older build, envelope hero, narration ends "then it self-destructs", an unverified claim) is **superseded**. Keep it only
as a last-resort fallback, and cut the self-destruct line.

## Two-account path (real rooms)

Sign in, **Salary → Candidate**, choose currency and period (both people see the same unit), **Make your computer**, send the invite to a
second browser/phone, each types a limit. Both watch the same machine and lifecycle; at the end the privacy receipt appears. This path needs a live desk and two accounts; see `docs/review/LIVE-QUALIFICATION.md`.
