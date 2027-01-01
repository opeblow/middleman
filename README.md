# The Middleman

![The Middleman logo](assets/middleman-logo.svg)

![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Runtime: standard library](https://img.shields.io/badge/runtime-Python%20standard%20library-2F855A)
![Browser checks: Playwright](https://img.shields.io/badge/browser%20checks-Playwright-45BA4B?logo=playwright&logoColor=white)
![License: MIT](https://img.shields.io/badge/license-MIT-blue)

Brand assets: [SVG logo](assets/middleman-logo.svg) · [SVG favicon](assets/favicon.svg)

**A computer that is born to hear two secrets, answer one question, and be destroyed.**

Live site: https://mm-desk-catam.sprites.app

**Say your number without saying it.** Each person seals a private limit into a computer built for one question; it answers only *do you overlap?*, then it is deleted.

**Try it alone in 60 seconds (no account, simulated, synthetic data):** `/demo`, see [docs/DEMO.md](docs/DEMO.md). Architecture and trust boundaries: [docs/architecture.svg](docs/architecture.svg).
Final independent assessment: [docs/review/JUDGE-003.md](docs/review/JUDGE-003.md). Earlier reviews: [ASSESSMENT](docs/review/ASSESSMENT.md), [FINAL-002](docs/review/FINAL-002.md).
Agent qualification: [docs/review/AGENT-QUALIFICATION.md](docs/review/AGENT-QUALIFICATION.md). Security and operations review: [docs/review/SECURITY-003.md](docs/review/SECURITY-003.md).
Live checks still owed (owner-run, gated): [docs/review/LIVE-QUALIFICATION.md](docs/review/LIVE-QUALIFICATION.md), with a read-only `scripts/live_check.py`.

## Screens

Captured from the final build in real Chrome against a local instance with fake adapters (synthetic data). Desktop 1440×900; phone 390×844 versions are beside them in `docs/review/screens/`.

| | |
|---|---|
| ![Landing](docs/review/screens/final3-d-01-landing.png) | ![Solo hypothetical](docs/review/screens/final3-d-03-solo-hypothetical.png) |
| **Landing.** The Room loops through its life, labelled ILLUSTRATION. | **Solo demo.** The "$82,000" outcome is a labelled hypothetical. |
| ![Real room entry](docs/review/screens/final3-d-06-real-entry-b.png) | ![Verdict, steward log and receipt](docs/review/screens/final3-d-09-real-verdict-journal.png) |
| **Real room (two accounts).** Same machine, same language. | **Verdict, steward log, privacy receipt** ("not a forensic wipe"). |
| ![Destruction not confirmed](docs/review/screens/final3-d-10-failure-destroy-not-confirmed.png) | ![Recovered](docs/review/screens/final3-d-11-failure-recovered-receipt.png) |
| **Failure:** destruction is *not confirmed*, so the page does not say gone. | **Recovery:** retry, a 404, then the receipt. |

## Contents

- [About](#about)
- [The problem](#the-problem)
- [How we solve it](#how-we-solve-it)
- [Live site](#live-site)
- [How it works](#how-it-works)
- [Built with the sponsors](#built-with-the-sponsors)
- [How it meets the Hack-mas rules](#how-it-meets-the-hack-mas-rules)
- [Status and evidence](#status-and-evidence)
- [Limitations](#limitations)
- [Setup and development](#setup-and-development)
- [Security](#security)
- [Thanks](#thanks)

## About

The Middleman is a privacy-preserving negotiation tool. Two parties seal their private limits into a disposable room on Fly.io Sprites, learn only whether those limits overlap, and the room is destroyed. No limit ever reaches the long-lived desk, no database, and no log. The room runs deterministic Python rules — no LLM makes the decision.

Built for the Fly.io Hack-mas 2026 hackathon, The Middleman tackles a real problem in salary, rent, and price negotiations: whoever reveals their number first loses leverage. By sealing limits into an ephemeral room that destroys itself after reporting a single signed verdict, both parties keep their cards close while still discovering whether a deal exists.

## The problem

In negotiations over rent, price, salary, or a private yes/no, whoever reveals their limit first loses bargaining power or risks embarrassment. Sharing a number with the other party — or even with a shared server — changes the negotiation. The Middleman exists so two parties can learn whether their limits overlap without either side revealing what their limit actually is.

## How we solve it

Each sponsor contributes one piece of the privacy-preserving flow:

- **Fly.io Sprites** — the disposable room. `scripts/deploy_desk.py` deploys `mm-desk` through the Sprites HTTP API. `src/middleman/desk/services.py` creates a disposable `mm-room-*` Sprite, writes only the room files, and starts `middleman.room.server`. `src/middleman/room/services.py` runs the interaction and the room Sprite is destroyed after the signed answer is reported.
- **WorkOS AuthKit** — two distinct accounts sign in to the desk. `src/middleman/adapters/workos.py` and `src/middleman/desk/routes.py` handle PKCE login, callback, and session.
- **Deepgram** — speech-to-text and text-to-speech inside the room. `src/middleman/adapters/deepgram.py` calls the Deepgram gateway with no API key in our code.
- **Pinecone** — optional semantic condition suggestions, **opt-in per request**. By default suggestions are matched inside the room against the fixed public list and nothing leaves it. If a person ticks "Also ask Pinecone", `src/middleman/adapters/pinecone.py` queries the `middleman-conditions` index with their words, amounts removed (names and places are **not** removed, and the page says so).
- **Box** — receipt storage after the verdict. `src/middleman/adapters/box.py` uploads receipts to Box via the connector gateway.

Limits travel browser to room only. The desk never receives, stores, or logs them.

## Live site

https://mm-desk-catam.sprites.app

## How it works

### Components and trust boundaries

- **Desk** (`mm-desk`, long-lived): serves the landing page, handles WorkOS auth, creates and destroys rooms, polls room health, receives only the signed verdict.
- **Room** (`mm-room-*`, disposable): receives limits directly from browsers, runs deterministic rules, reports only the signed answer, then is destroyed.
- **Browser**: sends limits directly to the room over HTTPS. Never sends a limit to the desk.

### Room workflow

1. Party A creates a room and shares a single-use invite link.
2. Party B joins with a different account.
3. Each party seals a private limit (spoken or typed) directly to the room.
4. The room applies deterministic overlap and condition rules.
5. The room reports only the signed verdict to the desk.
6. The room Sprite is destroyed.

### Room state and deletion

Room state lives only in a plain JSON file (`state.json`) on the room Sprite's disk, unencrypted, until the Sprite is destroyed. After the verdict is reported the desk destroys the room and only then, when the Sprites API answers 404, shows it as destroyed. The desk never holds the limits. Before and after screenshots of this review are in `docs/review/screens/`.

### Verification and audit report

The Desk exposes a public verification page at `/tests` (and JSON at `/api/tests`) documenting automated suite results (`pytest`, `mypy`, `ruff`), honest live sponsor status, and the audit remediation register. Regenerate the bundled report with `python scripts/generate_test_report.py`.

## Built with the sponsors

| Sponsor | Role | Implementing files |
|---|---|---|
| Fly.io Sprites | Disposable rooms, desk host | `scripts/deploy_desk.py`, `src/middleman/desk/services.py`, `src/middleman/room/services.py` |
| WorkOS AuthKit | Two-account sign-in | `src/middleman/adapters/workos.py`, `src/middleman/desk/routes.py` |
| Deepgram | Speech-to-text and text-to-speech | `src/middleman/adapters/deepgram.py` |
| Pinecone | Condition suggestions | `src/middleman/adapters/pinecone.py`, `scripts/seed_pinecone.py` |
| Box | Receipt storage | `src/middleman/adapters/box.py` |

## How it meets the Hack-mas rules

| Rule | How we meet it | Evidence | Status |
|---|---|---|---|
| Built during Dec 26 to Jan 1 | Commit history starts 28 Dec 2026 and continues through 30 Dec 2026 | `git log`, `docs/PRD.md` | Done |
| Agent running on Fly.io Sprites | Desk deployed to a Sprites 2 sprite; rooms are disposable Sprites created and destroyed at runtime | `scripts/deploy_desk.py`, `src/middleman/desk/services.py`, `src/middleman/room/services.py` | Verified live (desk); rooms tested with fakes |
| Uses Sprites connectors | Deepgram, Pinecone, and Box gateways resolved inside mm-desk via `sprite-env connectors find`; no provider API key in our code | `src/middleman/desk/launch.py`, `src/middleman/adapters/deepgram.py`, `src/middleman/adapters/pinecone.py`, `src/middleman/adapters/box.py`, `docs/SETUP.md` | Implemented, tested with fakes; Deepgram connector not yet verified connected live |
| Code, demo, and short description | Code in this repo; short description in `docs/SUBMISSION.md`; final film plan in `production/launch-film-v2/STORYBOARD.md` (older `production/launch-film/` cut is superseded); local captures in `docs/review/video/final3-*.mp4` | `docs/SUBMISSION.md`, `production/launch-film-v2/STORYBOARD.md`, `docs/review/video/` | Code and description ready; final film needs live shots (owner); social post: drafted, not posted |

### Why it is an agent (and what it is not)

The **Steward** is a background thread on `mm-desk` (`src/middleman/desk/steward.py`, rules in `src/middleman/domain/steward.py`). With no visitor present it wakes on a timer,
reads persisted state (a secret-free journal), **decides** from fixed rules what each room needs (expire, clean a half-built room, delete, retry with backoff that survives a restart),
**acts** on outside resources (Sprites API DELETE, then polls until 404; receipt upload through the Box connector) and explains itself in a "What the steward did" log on the room page.
Inside each room, deterministic code applies the overlap rules (`src/middleman/domain/rules.py`) and reports one signed bit.

**It is not an LLM agent.** No model decides anything and none sees a limit: adding one would add a leak to a product whose point is that nothing probabilistic or third-party touches the secret.
Whether that satisfies "a personal agent that lives on a Sprite" is for the organizers; see [docs/review/AGENT-QUALIFICATION.md](docs/review/AGENT-QUALIFICATION.md). Live observation of the Steward is still owed (class U).

## Status and evidence

### Pass/fail table (real-site evidence only)

| Item | Result | Evidence | Date / commit |
|---|---|---|---|
| Room created | Pass | `production/launch-film/shots.json`: `room_id "2008b3628e90a0f2"`; `record.py` created a room at `https://mm-desk-catam.sprites.app` and navigated to its `**/room/**` URL | 30 Dec 2026 / commit `1ffdd66` |
| Invite and second sign-in | Pass | `production/launch-film/record.py`: B joins via invite URL and seals (`film_05_b_entry.png`) | 30 Dec 2026 / commit `1ffdd66` |
| Typed limit | Pass | `production/launch-film/record.py`: `natural_type("#audio", "850,000")` and `natural_type("#audio", "800,000")` | 30 Dec 2026 / commit `1ffdd66` |
| Verdict | Pass | `production/launch-film/shots.json`: `verdict "You overlap"`; `film_06_verdict.png`, `film_06_verdict_b.png` | 30 Dec 2026 / commit `1ffdd66` |
| Room destroyed | Partial | Desk showed "gone" page (`film_07_gone.png`), but direct sprite GET returned `sprite_status 200` (not 404) at check time — destruction not confirmed via 404 | 30 Dec 2026 / commit `1ffdd66` |
| Voice input | Not yet verified live | Film used typed input (`natural_type`), no voice/audio uploaded | — |
| Deepgram speech | Not yet verified live | No voice/audio in film; no Deepgram transcription observed live | — |
| Pinecone suggestions | Not yet verified live | No evidence of a real Pinecone query returning suggestions (only full-list fallback possible) | — |
| Box receipt | Not yet verified live | No evidence of a receipt visible in the Box folder | — |
| Mistletoe flow | Not yet verified live | Film used `rent` mode, not `mistletoe` | — |

### Tested with fakes

- 265 tests pass on the review branch, merged with upstream `7a8b874` (247 unit and integration with fake adapters, 18 browser tests in real Chrome; baseline at `1ffdd66`: 133 unit and integration).
- mypy: no issues found in 41 source files.
- ruff: all checks passed.
- The review branch additions (solo demo, lifecycle states, privacy receipt, retry-destroy, inference guard) are verified locally and with fakes only; none has been run against live Fly.io.
- CI: latest run on master (commit `1ffdd66`) completed success.
- Two-person flow, secrecy (amounts absent from desk DB, logs, receipt, and desk responses), 404 after destroy, phone-width checks — all with fakes/localhost.

### Not yet verified live

- Room destruction confirmed via 404 on the real Sprite (sprite returned 200 at check time).
- Voice input and Deepgram speech on the real site.
- Pinecone condition suggestions from a real query on the real site.
- Box receipt visible in the Box folder.
- Mistletoe flow on the real site.

A separate live-site attempt (`rent2_log.txt`) recorded `CREATE FAILED` with `room_id None` on `https://mm-desk-catam.sprites.app`, showing live operation is not yet reliable.


## Limitations

- The Sprites API token on mm-desk is **org-wide** (prefix-restricted tokens are refused when connectors cover the name). It expires in 30 days and should be revoked after the event.
- The free Sprites tier allows **2 concurrent rooms**.
- Trial credit is limited; no paid plan is used.
- Real-provider and live Sprite operation for rooms, voice, Pinecone, and Box have not been verified.
- Do not use for binding financial, employment, housing, or personal decisions.

## Setup and development

### Requirements

- Python 3.11+
- `pytest`, `ruff`, `mypy` (dev dependencies in `pyproject.toml`)

### Start the local app

```bash
python scripts/local_run.py
```

Desk: http://127.0.0.1:8765 · Room: http://127.0.0.1:8766 (set `MM_LOCAL_DESK_PORT` / `MM_LOCAL_ROOM_PORT` if those are taken). Solo demo: http://127.0.0.1:8765/demo

Browser tests can use an installed Chrome: `MM_BROWSER_CHANNEL=chrome pytest tests/e2e`.

### Try a two-person flow

1. Open http://127.0.0.1:8765 in two browsers (or one normal + one incognito).
2. Sign in as two different fake users.
3. Create a room, share the invite link, seal limits, get the verdict.

### Tests and checks

```bash
python -m pytest tests/unit tests/integration -q
python -m mypy src
python -m ruff check src tests scripts
python -m ruff format --check src tests scripts
```

## Security

- HttpOnly, Secure, SameSite=Lax session cookie; CSRF on POSTs; OAuth state.
- 128-bit invite, stored hashed, single use; B must differ from A; all user text escaped.
- Audio capped at 2 MB, never written to disk; request bodies never logged; one seal per role.
- `ROOM_KEY`: random per-room signing secret. It is written to the room Sprite **and held in the desk database** until destruction is confirmed (so the desk operator is trusted; see the privacy receipt). Never logged; erased from the desk DB upon confirmed destruction, leaving only a one-way digest of the verdict signature so an authentic late replay can be recognised without exposing the outcome.
- No API key in any file, env var on a Sprite, log, or git.
- Limits travel browser to room only; desk never receives, stores, or logs them.
- Never show "destroyed" unless the Sprites API `GET /v1/sprites/{name}` returns 404. Otherwise the room shows "Destruction NOT confirmed" with a retry.
- Condition suggestions are matched inside the room; text goes to Pinecone only if the person opts in, with amounts (not names or places) removed.
- Each verdict leaks one bit, so answered rooms are capped: the same two accounts 2 per topic and 4 in total per 24 h, and each account 4 per topic across all counterparts. A determined attacker with many willing counterparts still learns one bit per room.
- Not claimed: end-to-end encryption, zero-knowledge, cryptographic erasure.

## Thanks

Thanks to Fly.io for Hack-mas and to Box, Pinecone, WorkOS, and Deepgram for the sponsor services that make The Middleman possible.
