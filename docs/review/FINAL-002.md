# MIDDLEMAN-002: product excellence, creative transformation, competitive finalization

> **Superseded by [JUDGE-003.md](JUDGE-003.md) and [SECURITY-003.md](SECURITY-003.md)** for the final candidate (MIDDLEMAN-003). Kept for the record of the Mission 2 state.

Branch `review/middleman-independent-final`. Nothing pushed, merged, deployed or published; no account, paid service or
external resource touched. All testing is local: real Google Chrome driven by Playwright, fake adapters.
Evidence classes: **L** verified locally in real Chrome · **F** verified with fakes/tests · **P** previously reported live · **N** newly verified live (none) · **U** unverified.

## 1. Verdicts (separate, as asked)

**Local product quality: READY FOR OWNER VALIDATION.** The product now has one distinctive, coherent idea that is visible in ten seconds
(a drawing of the disposable computer whose every part is a real lifecycle state), a human dilemma as its first interaction, and
honest, tested failure states. What this verdict is *not*: nobody other than me has used it, so "memorable" and "immediately
understood" are my judgement, not measurements. See §8 for the weaknesses I would fix next.

**Live submission readiness: CONDITIONAL, and closer to NOT READY until the owner runs the checklist.** The deployed site is still the older build.
Destruction has never been observed to return 404, room creation failed once live, no connector has been seen working live, and
"personal agent" may be read as "LLM agent". None of these can be settled from this machine. The shortest safe path is in
`docs/review/LIVE-QUALIFICATION.md`; the submission text (`docs/SUBMISSION.md`) is written so that it stays true if those checks fail.

## 2. The product and creative direction, reopened

I evaluated the running app in Chrome before changing anything (`02-selection.md` §1). Honest findings:

| Question | Before | After |
|---|---|---|
| Remembered after 50 submissions? | A polished 3D envelope that says "secure messaging". Nothing said *disposable computer*. | A drawn machine you watch being born, filled, and dissolved; only the verdict glyph survives. |
| Understood without paragraphs? | Three text cards, a form, a checklist. | The dilemma is a chat bubble; the mechanism is an animation. |
| First interaction creates curiosity? | "Sign in". | "What are you expecting?", two buttons: *Just tell Jordan* or *Hold to seal it in a room*. |
| Why a disposable computer matters? | Stated. | Felt: the room is built, fed coins, and deleted in front of you. |
| Visually distinctive? | Restrained, but the art was generic. | One original object and a strict colour grammar: gold = something private is inside; red hazard = not confirmed; dashed + hatched + stamp = simulated. |
| Useful beyond the hackathon? | Four modes, no opinion. | Salary is the chosen wedge, rooms are fixed to a currency and period. |

**Preserved:** wordmark, palette, Inter Display type scale, "Two secrets in. One answer out.", the gold M coin (now the thing you drop in the slot).
**Not changed, deliberately:** the landing hero geometry and art. The design-kit hero is the strongest static asset and pixel-tested;
the differentiation belongs one click in, so I rewrote the *link* to the demo ("What are you expecting? Try it · 60 s, no account") rather than re-art the hero.
With more time I would replace the hero art with the Room drawing. I did not, and I am saying so rather than pretending it was fully reopened.

### Directions explored (frozen before criticism: `creative/01-divergence-pool.md`)
D1 **The Room** (physical object), D2 the erasing page (typographic redaction), D3 the heartbeat (time/sound), D4 the scroll film, D5 the combination dial.
**Chosen D1**, the only one that passes all five tests (every visual state is a real state; works silent, on a phone, with reduced motion; the
computer is the hero; feasible locally; a simulation cannot be mistaken for the real thing). **Rejected:** D2 hides text that still exists (the
opposite of the truth); D3 is a blank dot when muted; D4 watches instead of acts and cannot honestly show "destruction failed"; D5's lock implies a secret combination,
not a comparison. Sound survives only as an opt-in, default-off layer on D1. References consulted were thin (academic work on privacy explainers and a few design write-ups); I cite none as a winning site (`01-divergence-pool.md`).
Single-author pool: mechanism separation was enforced structurally, not by agent count.

## 3. The solo experience ("The offer call")

Scenario chosen by scoring five candidates (`02-selection.md` §4): an offer call, because everyone has been asked the question and the
disadvantage of answering first is obvious and two-sided. Mistletoe is the more original story but leaks a "no" to a yes-sayer, so it is a poor *lead* demo.

Flow: dilemma → choose *tell* (you see $14,000 left on the table, labelled a one-outcome simulation) or *room* → **press and hold** to seal (a deliberate commitment; Enter seals at once for keyboard and assistive tech) → coin drops, Jordan's coin drops, the core thinks → verdict → body dissolves, glyph remains → ledger: **Revealed** vs **Stayed private** → life of the room and the receipt (with *not claimed*).
Labelling: permanent dashed SIMULATION badge, stamped drawing, "Destruction simulated, not confirmed". The page makes no requests (test).
The attempt counter is stated on-screen to be a browser-tab illustration, **not** a security control.

## 4. The lifecycle contract (every visual is a real state)

`docs/review/creative/02-selection.md` §3 is the table; `tests/e2e/test_machine.py` enforces: no tombstone while destruction is pending; red hazard on failure;
"Gone" only for a confirmed 404; the SIMULATION stamp appears *exactly* when the room is simulated.
Honest merges: *both sealed* and *computing* are one state from the desk's side; *destruction requested* and *pending* are one, because the desk sends DELETE and polls for the 404 inside one call (I had invented a `destroy_requested` status in my first draft and removed it when I checked the code).
Contact sheet of all states: `docs/review/screens/final-01-machine-states.png`.

## 5. The real-use wedge

Salary (candidate floor vs employer ceiling) chosen over rent, private sale, commercial negotiation and Mistletoe (`02-selection.md` §5).
Rules support it (one amount + need/refuse conditions). Commercial negotiation is **out of scope**: the rules cannot express many terms, legal force or audit, and saying otherwise would be an unsupported claim.
Built for completeness: rooms fixed to a currency and period (a real correctness bug before: one "naira" label for every mode, and month-vs-year compared as equals), shown to both people; salary card first on the create page.
Still missing for a real wedge: ranges, email invitations, recruiter-friendly wording to send along. None added; adding features was not the goal.

## 6. Technical red team: result per question

| Question | Finding | Action | Test |
|---|---|---|---|
| Can amount redaction be bypassed (spelled-out, ranges, currencies)? | **No for amounts** (battery of 14 forms incl. Arabic/full-width digits, NBSP, "eighty-five grand", "85k-95k"). **Yes for magnitude slang** ("a couple grand", "six figures") and, more importantly, context. | documented as known limits | `test_redaction.py` (both directions) |
| Can Pinecone receive other sensitive information? | **Yes.** Redaction removes amounts, not names, employers, places: `my landlord John Smith at 12 Oak Street` went out intact. | **Removed the exposure by default.** Suggestions now match locally; Pinecone is opt-in per request and the UI says names/places are not removed | `test_default_typing_never_calls_pinecone`, `test_opt_in_sends_only_amount_free_text` |
| Can data minimisation eliminate third-party exposure altogether? | For suggestions, **yes** (local matcher). For voice, **no**: Deepgram must hear the audio. | disclosed in UI, receipt, PRIVACY.md | receipt text |
| Is the pair guard effective across topics, accounts, day boundaries? | **Topics: no** (switching topic reset it). **Accounts: no** (a victim probed by fresh accounts). **Day boundary:** it is a sliding 24 h window, not a calendar day, so there is no midnight reset. | added a cross-topic pair total (4) and a **per-account** cap (4 per topic across all counterparts); documented that a willing-counterpart attacker still gets one bit per room | `test_pair_limit.py` (3 new tests) |
| Is the demo's attempt guard mistaken for a control? | It was described as "a demo of the real inference guard" but lives in `sessionStorage`. | UI and docs now say it is **not** a security control | `test_demo.py` asserts the copy |
| Does a Sprites 404 prove erasure? | **No.** It shows the resource no longer exists. Unverified live what the API returns at all. | receipt and docs say so; a failed or unconfirmed destruction is shown as failed | `test_machine.py`, `test_lifecycle_api.py` |
| Is cleanup correct across restarts? | Verdict stored + crash, half-built room, destroy-failed room: all recovered by the sweep and never falsely "destroyed". **New gap:** the creator's invite link is unrecoverable after a restart (stored only as a hash) and the page showed nothing. | page now explains and says to cancel and recreate | `test_restart.py` (4) |
| Does the receipt describe every data boundary? | It omitted that suggestions could leave the room, and Pinecone text had been described as "numbers removed" only. | rewritten | `test_lifecycle_api.py` privacy receipt |
| Do previously tracked runtime files need attention? | Two SQLite files and two room-state JSON files from commit `5eab384`. Contents: one synthetic local room (`alex`), a fake local key, no amount. No key or token pattern appears in any commit; `.env.example` holds empty placeholders. | none needed; untracked and ignored since the last mission | inspection (no test) |

## 7. Verification

| Check | Result | Class |
|---|---|---|
| Full suite (`MM_BROWSER_CHANNEL=chrome pytest tests`) | 230 passed (213 unit and integration, 17 browser) | F + L |
| ruff, ruff format, mypy | clean (38 source files) | F |
| Solo demo, desktop 1440×900 and phone 390×844 | journey incl. hold gesture, told path, guard, reset; no console errors; zero non-local requests | L |
| Real two-account room with the machine, desktop and phone | lifecycle + machine agree (1 of 2 sealed, coin dropped) | L |
| Component states contact sheet | 10 states rendered from the real CSS | L |
| Screen recordings | `docs/review/video/solo-demo-desktop.mp4`, `-mobile.mp4` (frame capture, 25 s each; Playwright's own video recorder needs a binary download, which I did not do) | L |
| Anything against Fly, WorkOS, Deepgram, Pinecone, Box | **not run** | U |
| Real touch device, screen reader, sound actually heard | **not run** | U |

Before/after: `docs/review/screens/before-*` (original build) · `after-*`, `demo-*`, `rec-*` (mission 1) · `final-*` (this mission).

## 8. Remaining weaknesses (ranked)

1. **Live evidence is zero for the three claims that matter** (destroy 404, creation reliability, a connector). Everything above the line is local.
2. **"Agent" interpretation risk.** A deterministic room with no model may be judged "not an agent". It is framed honestly; it may still cost points. I cannot reduce it without adding an LLM, which would not serve the product.
3. **No user testing.** Comprehension and memorability are unmeasured.
4. **Landing hero unchanged** (§2): the first five seconds are still an envelope render.
5. **The "just tell Jordan" outcome is a scripted illustration** (the employer offers exactly what you name). It is labelled as such, but it is one assumption, not data.
6. **Hold-to-seal is verified with a mouse in emulated viewports**, not on a physical touch screen; keyboard and reduced-motion paths are tested.
7. **Sound** is implemented (opt-in) but I have not listened to it; a headless browser cannot confirm it.
8. **Operator trust is unchanged:** the desk ships the room code and holds the key; limits sit in plaintext on the room disk. Honestly labelled, not fixed.
9. **Adoption friction:** both people must sign in; no ranges; the overlap size is never shown by design.
10. **Accessibility** beyond keyboard, focus and reduced motion is unaudited (no screen-reader pass, contrast not measured).

## 9. Owner actions required (none done by me)

1. Read and run `docs/review/LIVE-QUALIFICATION.md` (about 25 min): deploy, one real salary room, confirm the 404 independently, observe one connector. Ask before anything marked 💲 or 🗑.
2. Decide whether to record the two live shots in `docs/DEMO.md` and re-cut the film (the existing film is not suitable as the main video).
3. Decide whether to email Fly about the meaning of "personal agent".
4. Revoke the org-wide Sprites token after judging; use a dedicated org if you can.
5. Push / open a PR only when you decide to; I did not.
