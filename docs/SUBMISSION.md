# Submission package: The Middleman

Nothing in this file has been posted or submitted. Every claim is tagged with the evidence behind it (legend at the end).
Read `docs/review/LIVE-QUALIFICATION.md` before you send anything: several lines below depend on a live check.

*Updated in MIDDLEMAN-003. New: the Steward (the agent claim), the living-Room landing page, the architecture diagram `docs/architecture.svg`,
the launch film v2 plan `production/launch-film-v2/STORYBOARD.md`, and `docs/review/AGENT-QUALIFICATION.md`.*

## Submission description (for the form: "a sentence or two")

> Middleman is a small agent that lives on a Fly.io Sprite and acts for two people who won't share a number: each seals a private limit
> into a disposable single-purpose Sprite, fixed rules (no model) return only *overlap / no overlap*, and a steward thread on the long-lived
> desk deletes the room and only says "gone" when the Sprites API answers 404. Receipts go through a Box connector; no provider key is on any Sprite.
> Try the simulated 60-second version, no account, at `/demo`.

(Say "live" only for what `live_check.py` and the checklist actually showed. Until step 3b of the checklist passes, drop "a steward thread ... deletes" to "the desk deletes".)

## Product promise (one sentence)

**Find out whether you can agree, without saying your number first.**

Mechanism line for the form: *a computer that is born to hear two private limits, answer one question, and be deleted.*

## Opening hook

> The most expensive question in hiring is six words long: **"What are you expecting?"**
> Say your real minimum and it becomes your salary. Say nothing and you look evasive.
> The Middleman gives you a third option: put the number in a room that exists for one question, learn only whether you overlap, and watch the room go.

## What it is, in three sentences

Two people each seal a private limit (a salary floor and a budget, a rent, a price, or a yes/no) straight from their browser into a
single-purpose Fly.io Sprite that exists for this one negotiation. Fixed rules, not a model, compare the two and report a single
signed answer, *overlap* or *no overlap*, to a long-lived desk that never receives, stores or logs either limit. The desk then
destroys the Sprite and shows "gone" only when the Sprites API answers 404, and a privacy receipt lists what was revealed, what
stayed private, which providers touched data, and what is **not** claimed.

## The primary use case (chosen, not accumulated)

**Salary: a candidate's minimum against an employer's maximum.** Universal, asymmetric (the employer nearly always asks first), one number
that matters, motivated sender (the candidate shares the link), and the rules cover it (one amount per side plus need/refuse
conditions such as remote or equity). Rooms are fixed to a currency and period that both people see, so a monthly and a yearly
figure can never be compared. Rent, price and Mistletoe remain as secondary modes. Commercial negotiation is **out of scope**: it
needs many terms, legal force and audit trails that these rules do not provide. See `docs/review/creative/02-selection.md`.

## The agent, stated plainly

A deterministic **Steward** runs on `mm-desk` on a timer with no visitor. It keeps a persisted journal, decides from fixed rules (`domain/steward.py`), and acts
on external resources: expires rooms, cleans half-built ones, calls DELETE, verifies 404, retries with backoff that survives a restart, and uploads receipts via a connector.
Its log is shown to the user ("What the steward did"). **It is not an LLM**, and no probabilistic component touches the confidential verdict. Whether the organizers count
that as a "personal agent" is their call; a drafted clarification question (not sent) is in `docs/review/AGENT-QUALIFICATION.md`.

## Demonstration

60–90 s script and a shot-by-shot recording plan: `docs/DEMO.md`. Judges can try the whole story with no account at `/demo`.

## Architecture in five lines (accurate)

1. `mm-desk` (a long-lived Sprite) handles sign-in (WorkOS, PKCE), invites, and the room lifecycle. It holds each room's signing key until destruction is confirmed.
2. For each negotiation it creates a disposable `mm-room-<id>` Sprite and ships it the room code.
3. Each browser gets a 15-minute signed ticket and sends its limit **directly to the room**; the desk never sees it.
4. The room applies pure rules and reports a signed one-bit verdict (and a signed seal count) to the desk.
5. The desk calls DELETE on the Sprite, polls the Sprites API, and only a 404 produces "gone". Deepgram, Pinecone and Box sit behind Sprites connector gateways: no provider key in code or on a Sprite.

**Trust model, stated plainly:** you trust the operator of the desk. The operator ships the room code and holds the room key, and
the room keeps limits in plaintext on its own disk while it lives. Fly can inspect a running Sprite. This is *not* end-to-end
encrypted, *not* zero-knowledge, and a 404 is *not* a forensic wipe. What it does give: the desk and its database, logs and
receipts never contain a limit, the room lives minutes, and only one bit leaves it.

## Evidence matrix

| Claim | Class | Evidence |
|---|---|---|
| Overlap rules are correct and identical in Python and the browser | **F** | 12 shared vectors run against both (`tests/fixtures/rules_vectors.json`) |
| Desk never receives, stores or logs a limit | **F** | secrecy tests on DB, logs, receipt and responses (fake adapters) |
| Limits go browser → room only | **F** | integration tests + architecture; not observed on a live Sprite |
| A room shows "gone" only after confirmed absence | **F** | lifecycle and machine tests (`tests/e2e/test_machine.py`); the *API's live behaviour is unknown* |
| Failed destruction is shown as failed and retried; survives a restart | **F** | `tests/integration/test_restart.py`, `test_lifecycle_api.py` |
| Repeat probing is bounded (pair, across topics, per account) | **F** | `tests/unit/test_pair_limit.py` (limits: a determined attacker with many partners who each accept an invite still learns one bit per room, at most 4 bits per topic per account per day) |
| Suggestions send nothing to a third party by default | **F** | `test_default_typing_never_calls_pinecone` |
| The Steward acts with no request, survives a restart, keeps a secret-free journal | **F** | `tests/unit/test_steward.py`, `tests/integration/test_steward.py` (tick cleans an expired room with no HTTP request; backoff memory survives a reborn process) |
| Landing hero is a labelled illustration of a room's life; reduced motion shows one still frame | **L** | `tests/e2e/test_demo.py` (real Chrome, 1440×900 and 390×844, no console errors, no horizontal scroll) |
| The $14,000-style outcome is unmistakably hypothetical | **L** | dashed "A HYPOTHETICAL" card; screenshot `docs/review/screens/final3-d-03-solo-hypothetical.png` |
| Read-only live check exists and passes against the local build | **F** | `scripts/live_check.py`, `tests/integration/test_live_check.py`; **not run against live** |
| Solo demo makes no network calls and is always labelled simulated | **L** | real Chrome at 1440×900 and 390×844; request log empty; recordings in `docs/review/video/` |
| Two-account flow, desktop + phone, lifecycle and receipt | **L** | walked in real Chrome against fakes (`tests/e2e/test_two_browsers.py`) |
| Desk deployed on a Sprite; two-person rent flow recorded | **P** | 30 Dec 2026 film, older build |
| A real room is destroyed and the API answers 404 | **U** | one earlier live check saw the URL still answer 200 |
| Room creation is reliable live | **U** | one earlier live attempt recorded `CREATE FAILED` |
| A Sprites connector is used live (Deepgram / Box / Pinecone) | **U** | none observed live |
| The Steward runs on the live desk and cleans up unattended | **U** | step 3b of `docs/review/LIVE-QUALIFICATION.md` |
| This branch is deployed | **U** | the live site runs the older build |

Legend: **L** verified locally in real Chrome · **F** verified with fake adapters/tests · **P** previously reported live · **N** newly verified live (none) · **U** unverified.

## Competitive positioning (no probabilities; there is no published rubric and no winners list yet)

What is distinctive: the disposable computer is the *visible trust mechanism*, not a hosting detail, and the product is unusually
honest about its limits. Its solo demo needs no account. Closest prior art: private set intersection / MPC demos (for example the
Cursive-style private-overlap work). Those are cryptographic and need a non-colluding server; Middleman is **operator-trust and not cryptographic**, and
should never be pitched as equivalent. What could hurt it: (1) "personal agent" may be read as "LLM agent", and Middleman has no model in
the loop; (2) the live evidence gaps above; (3) polished LLM-agent entries are likely to dominate the room. It should be pitched as
a small, single-purpose agent that acts for two people under fixed rules, and judged on whether the disposable-compute idea is
memorable and honestly built.

## Status line for the form (use exactly this if live checks are not finished)

"Two people each seal a private limit into a single-purpose Fly.io Sprite; fixed rules return only overlap / no overlap; the Sprite
is destroyed and the desk shows 'gone' only on a confirmed 404. Desk and two-person flow were recorded live on 30 Dec; destruction
confirmation and connector use are described in the README evidence table. A no-account simulated demo is at /demo."
After the live checks pass, replace the last sentences with what you saw, and only that.

## Social post (tag @flydotio): edit after qualification

> "What are you expecting?" is the most expensive question in hiring. I built a computer that is born to hear two private limits, answer one
> question (do you overlap?) and be deleted. A small steward agent on a @flydotio Sprite does the deleting, with no LLM in the loop, and the page says
> "gone" only when the API says 404. Try the simulated 60 s version, no account: https://mm-desk-catam.sprites.app/demo

(Do not post the link until `/demo` returns 200 on the live desk. Do not say "gone" or "destroyed" in the post unless step 3 of the live checklist passed.)

## What is honest to say, and what is not

- Say: the desk never stores a limit; one bit leaves the room; "gone" is shown only on a confirmed 404; repeat questions between accounts are capped; suggestions are matched inside the room unless you opt in.
- Do not say: end-to-end encrypted, zero-knowledge, irreversible or cryptographic deletion, that the operator cannot see limits, that the rate limits make inference impossible, or that the demo's "Jordan" or its numbers are real.

## Limitations

- Org-wide Sprites token on `mm-desk`; revoke after judging. The free plan allows two concurrent rooms.
- Unit and integration tests use fake adapters. Real-provider behaviour is unverified (class U above).
- One number per side: no ranges, and the size of any overlap is never shown, by design.
- The repeat-question cap is per account and a second account defeats a *pair* cap; the per-account cap bounds what any one person can be made to reveal.
- After a desk restart the creator's copy of an unused invite link is gone (invites are stored only as hashes); they cancel and create a new room.
