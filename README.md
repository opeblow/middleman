# The Middleman

![The Middleman logo](assets/middleman-logo.svg)

![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Runtime: standard library](https://img.shields.io/badge/runtime-Python%20standard%20library-2F855A)
![Browser checks: Playwright](https://img.shields.io/badge/browser%20checks-Playwright-45BA4B?logo=playwright&logoColor=white)
![License: MIT](https://img.shields.io/badge/license-MIT-blue)

Brand assets: [SVG logo](assets/middleman-logo.svg) · [SVG favicon](assets/favicon.svg)

**A computer that is born to hear two secrets, answer one question, and be destroyed.**

The Middleman helps two people check whether their private limits overlap without either person sending a limit to the long-lived desk. Each browser sends its limit directly to a temporary room. The room applies deterministic rules and reports the result to the desk. This repository is a Hack-mas 2026 prototype; real-provider and live Sprite operation have not been verified, so do not use it for binding financial, employment, housing, or personal decisions.

## How it meets the Hack-mas rules

| Rule | Evidence here | Status |
|---|---|---|
| Built during Dec 26 to Jan 1 | Commit history starts on 28 December 2026 and continues through 30 December 2026 (`git log`); the PRD is dated 28 December 2026 (`docs/PRD.md`). | Within the build window; remaining work through 1 January: pending. |
| An agent running on Fly.io Sprites | `scripts/deploy_desk.py` deploys `mm-desk` through the Sprites HTTP API. `src/middleman/desk/services.py` creates a disposable `mm-room-*` Sprite, writes only the room files, and starts `middleman.room.server`; `src/middleman/room/services.py` runs the interaction and deletes the Sprite after the signed answer is reported. | Implemented, tested with fakes; verified live: pending. |
| Uses Sprites connectors | `src/middleman/desk/launch.py` resolves Deepgram, Pinecone, and Box gateway URLs; `src/middleman/adapters/deepgram.py`, `src/middleman/adapters/pinecone.py`, and `src/middleman/adapters/box.py` call those gateways with no provider API key in our code. `docs/SETUP.md` records the dashboard connector setup. | Implemented, tested with fakes; verified live: pending. |
| Code, demo, and short description | Code is this checkout; the one-sentence description and social post are in `docs/SUBMISSION.md`; local fake-mode screenshots are under `assets/`. | Code and short description: present; public repo link, live app, and demo video: pending. |

### Why it is an agent

The Middleman acts on its own inside a disposable Sprite: it **listens** to a spoken limit (Deepgram), **suggests** relevant conditions from a fixed list (Pinecone), **applies** deterministic overlap and condition rules (Python), **reports** only the signed answer to the desk, and then has its temporary room **destroyed**. **No LLM makes the decision** — the outcome comes from pure deterministic code in `src/middleman/domain/rules.py`.

## Contents

- [How it meets the Hack-mas rules](#how-it-meets-the-hack-mas-rules)
  - [Why it is an agent](#why-it-is-an-agent)
- [What it does](#what-it-does)
  - [Modes and outcomes](#modes-and-outcomes)
  - [What it does not do](#what-it-does-not-do)
- [Current status](#current-status)
  - [Verification labels](#verification-labels)
  - [Screenshots and demo](#screenshots-and-demo)
- [Application screens](#application-screens)
- [How it works](#how-it-works)
  - [Components and trust boundaries](#components-and-trust-boundaries)
  - [Room workflow](#room-workflow)
  - [Room state and deletion](#room-state-and-deletion)
- [Sponsor services](#sponsor-services)
- [Run locally](#run-locally)
  - [Requirements](#requirements)
  - [Start the local app](#start-the-local-app)
  - [Try a two-person flow](#try-a-two-person-flow)
- [Tests and checks](#tests-and-checks)
  - [What the tests cover](#what-the-tests-cover)
  - [Run browser tests](#run-browser-tests)
- [Configuration](#configuration)
  - [Desk settings](#desk-settings)
  - [Room settings](#room-settings)
- [Deploy and cleanup](#deploy-and-cleanup)
- [Privacy and security](#privacy-and-security)
  - [Data handled by each component](#data-handled-by-each-component)
  - [Security controls and limits](#security-controls-and-limits)
- [Limitations and roadmap](#limitations-and-roadmap)
- [Project structure](#project-structure)
- [Project documentation](#project-documentation)
- [License](#license)

## What it does

For rent, price, and salary, one person enters the most they will pay and the other enters the least they will accept. The room reports whether the numbers overlap, subject to the selected conditions. Mistletoe mode asks each person for an explicit yes or no and reports whether both said yes. Matching rules are deterministic Python code; there is no LLM decision-making.

The intended flow is: create a room, share a one-use invitation, each person enters and confirms their own private response, receive the result, and remove the temporary room. The local fake mode exercises this flow without contacting cloud providers.

### Modes and outcomes

| Mode | First response | Second response | Result |
|---|---|---|---|
| Rent | Tenant's maximum | Landlord's minimum | `overlap` or `no_overlap` |
| Price | Buyer's maximum | Seller's minimum | `overlap` or `no_overlap` |
| Salary | Employer's maximum | Candidate's minimum | `overlap` or `no_overlap` |
| Mistletoe | Yes or no | Yes or no | `mutual` only when both answer yes; otherwise `not_this_time` |

In money modes, conditions can prevent an otherwise overlapping pair from receiving `overlap`. Each participant selects a need/refuse stance for conditions. The room returns only the outcome and does not explain which condition caused a no-overlap result.

### What it does not do

The prototype has no chat, counter-offers, payment processing, or more-than-two-party negotiation. It does not use an LLM to make decisions. Local demo sign-in is only a development helper; it does not provide real account authentication.

## Current status

Status below distinguishes local evidence from live service evidence. Passing fake-adapter tests does not verify a provider contract or a deployed service.

### Verification labels

- **Tested locally** means application behavior was exercised by automated tests in this checkout.
- **Tested with fakes** means the service boundary was exercised using a repository fake adapter. It does not prove the real service accepts the same request or response.
- **Live unverified** means no real provider request or live Sprite lifecycle was completed as part of this work.
- **Not operational** means a real implementation for that path is still missing.

| Area | Status | Evidence / limitation |
|---|---|---|
| Domain matching and Mistletoe yes/no outcomes | Tested locally | Unit and integration tests use deterministic data. |
| Desk and room flow | Tested with fakes | Local tests exercise room creation, joining, sealing, result delivery, and secrecy checks. |
| Audio upload and transcription adapter | Implemented; live unverified | Sends raw bytes with their content type and requests Deepgram smart formatting; no real request has been made. |
| WorkOS AuthKit adapter | Implemented; live unverified | No real sign-in has been completed against WorkOS. |
| Pinecone suggestions | Implemented; live unverified | Uses the 2026-10 Records API search and NDJSON upsert against the connector gateway with fake HTTP tests; no live request has been made. |
| Box receipts | Implemented; live unverified | No real upload or read has been confirmed. |
| Sprites room lifecycle | Implemented; live unverified | No live Sprite has been created or destroyed in this verification. |
| Production operation | Not verified | No production deployment, monitoring, or recovery exercise is claimed. |

## Screenshots and demo

- **Running app:** these browser screenshots show the local fake-mode landing page at desktop and mobile sizes. The local demo does not contact cloud providers.
- **Live application:** not deployed; link pending.
- **Demo video:** not recorded; link pending.

| Desktop · 1440 × 900 | Mobile · 390 × 844 |
|---|---|
| ![The Middleman landing page in a desktop browser](assets/landing-desktop.png) | ![The Middleman landing page in a mobile browser](assets/landing-mobile.png) |

### Application screens

The running app has these screens. The room status page updates as the room progresses, so its ready, verdict, and confirmed-destroyed views are states of one page. A destroyed state is shown only after the room endpoint confirms it is gone.

| Screen | What it does |
|---|---|
| Landing | Introduces the private-limit flow, explains how it works and privacy, presents Mistletoe mode, and links to start. It scrolls to the information sections and adapts to desktop and phone widths. |
| Local demo access | Lets a person choose a local demo name. This is only for running the fake local app and does not create a real account or authenticate with WorkOS. |
| Setup | Shows the signed-in demo name, lets the person choose rent, price, salary, or Mistletoe, then select the participant role and create a room. |
| Room ready and invitation | Shows room preparation/status, gives the creator a link to enter their room, and exposes the invitation to share with the other participant. |
| Private response | The screenshot below shows the room entry screen. A participant can speak or type a limit, review the parsed value, choose optional conditions, and seal it. Mistletoe instead presents explicit Yes/No choices. The page uses the supplied speak artwork and stacks the response panel on narrow screens. |
| Verdict and receipt | The room status page presents the outcome after both people seal. It offers a receipt and optional spoken verdict when available. The desk stores the outcome, not the limits. |
| Confirmed room end | After the room endpoint confirms a 404, the status page switches to the supplied gone artwork and says the disposable room URL no longer exists. A cleanup request alone does not trigger this state. |

| Room entry · Desktop · 1440 × 900 | Room entry · Mobile · 390 × 844 |
|---|---|
| ![Private response screen at desktop width](assets/room-entry-desktop.png) | ![Private response screen at mobile width](assets/room-entry-mobile.png) |

The desktop and phone captures are from the local fake-mode app. They show the UI and local flow; they do not verify real-provider authentication, transcription, receipt upload, or live Sprite operation.

### Approved UI references

The PNGs show still frames. Each linked WebP is the supplied animated companion for that screen. The corresponding WebP files are also bundled under `src/middleman/web/static/assets` and referenced by the current page templates. These design references do not prove that every runtime page matches the approved layouts or responsive specification pixel for pixel.

#### Hero / landing

The landing screen introduces the private-limit idea and invites one person to start. The sealed envelope is the visual for sending a secret into the temporary room.

![Approved hero / landing UI reference](design-kit/assets/hero.png)

[View the hero animation](design-kit/assets/hero.webp)

#### Speak / enter

The entry screen represents speaking or entering a private limit. The microphone object is the visual anchor for the hold-to-speak interaction.

![Approved speak / enter UI reference](design-kit/assets/speak.png)

[View the speak animation](design-kit/assets/speak.webp)

#### Verdict

The verdict screen represents two limits meeting at a single outcome. The interlocking rings are the visual for an overlap result.

![Approved verdict UI reference](design-kit/assets/verdict.png)

[View the verdict animation](design-kit/assets/verdict.webp)

#### Gone / destroyed

The final screen represents the temporary room's lifecycle ending after it has answered. The loose silver and gold cubes are the visual for the room dispersing.

![Approved gone / destroyed UI reference](design-kit/assets/gone.png)

[View the gone animation](design-kit/assets/gone.webp)

## How it works

```mermaid
flowchart LR
    A[Browser A] -->|sign-in, room metadata| D[Desk and SQLite]
    B[Browser B] -->|sign-in, room metadata| D
    A -->|private response and audio| R[Temporary room]
    B -->|private response and audio| R
    R -->|signed outcome only| D
    R -->|transcription request| G[Deepgram]
    R -.->|condition suggestions| P[Pinecone]
    D -->|receipt metadata; adapter unverified live| X[Box]
    D -->|create and destroy room; unverified live| S[Sprites API]
```

The intended trust boundary keeps amounts, answers, and selected conditions in the room. The desk code stores room metadata and the reported outcome. The room persists sealed responses in its own `state.json` while it is active. A disposable Sprite limits retention, but it does not prevent its infrastructure operator from accessing data before deletion. The detailed design and current implementation gaps are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [SECURITY.md](SECURITY.md).

### Components and trust boundaries

- **Browser:** collects one participant's response. Amounts and answers are sent to the room endpoint, not to the desk's room-creation endpoint.
- **Desk:** serves the web UI, handles sessions and invitations, tracks room lifecycle metadata in SQLite, verifies the signed verdict callback, and serves status and receipts to room participants.
- **Room:** accepts participant tickets, parses typed text or audio transcripts, records each sealed response, and calculates the outcome with deterministic domain rules.
- **Provider adapters:** isolate requests to Sprites, WorkOS, Deepgram, Pinecone, and Box. A fake adapter can validate local application handling; it cannot validate a provider's current API contract.

The desk and room are separate processes in the intended deployment. The local runner connects fake room services to the desk within the local test setup. The real Sprites deployment path has not been completed or verified.

### Room workflow

1. A signed-in person asks the desk to create a room with a mode and role.
2. The desk reserves a room slot in SQLite, generates a room key and invitation token, then asks its Sprites adapter to create and start a room.
3. The creator shares the invitation with a different account. The joiner receives a ticket for the other role.
4. Each browser submits a private response directly to the room. The person checks the parsed amount or chooses a Mistletoe answer before sealing.
5. After both seals, the room returns a seal response to the browser, then reports the signed outcome to the desk.
6. The desk attempts room deletion and checks whether the Sprite is absent. Fakes cover this flow; live deletion has not been confirmed.

### Room state and deletion

The desk reserves at most two active room rows. A user who is already active in a room cannot create another or join a different room. Invitation validation and assignment of the second participant now happen in one SQLite transaction; the same participant can retry the invite idempotently. An active room is currently given a 30-minute expiry. Destruction failures and interrupted workflows still need durable reconciliation and retry work; the project does not claim exactly-once network delivery.

## Sponsor services

| Service | What it does here | Implementation | Status |
|---|---|---|---|
| Sprites | Desk calls `https://api.sprites.dev` directly using a token file on `mm-desk`; creates and destroys `mm-room-*` Sprite rooms. | `src/middleman/adapters/sprites.py`, `src/middleman/desk/services.py`, `scripts/deploy_desk.py` | Tested with fakes; verified live: pending. |
| Box | Stores and retrieves a receipt containing room metadata and outcome, not private limits. | `src/middleman/adapters/box.py` | Tested with fakes; verified live: pending. |
| Pinecone | Suggests conditions from spoken or typed text against the seeded fixed list, one namespace per mode. | `src/middleman/adapters/pinecone.py`, `scripts/seed_pinecone.py` | Tested with fakes (fake HTTP); verified live: pending. |
| WorkOS | Authenticates users with an authorization code and PKCE, no client secret. | `src/middleman/adapters/workos.py` | Tested with fakes; verified live: pending. |
| Deepgram | Transcribes uploaded audio and synthesizes verdict speech. | `src/middleman/adapters/deepgram.py` | Tested with fakes; verified live: pending. |

Deepgram, Pinecone, and Box use connector gateway URLs resolved inside `mm-desk`. The desk calls `https://api.sprites.dev` directly with a bearer token stored at `/home/sprite/.mm/sprites_token` with mode `600`. That token must be restricted to Sprite names beginning `mm-` and expire within 30 days. It is supplied through hidden `getpass` input during desk deployment and is not placed in a command argument, service environment, room Sprite, logs, git, or app responses. The real API flow and token-file permissions still need live verification.

## Run locally

### Requirements

Use Python 3.11 or newer. Runtime application code uses the Python standard library. The optional development extra installs pytest, Ruff, mypy, and Playwright. A fresh environment may need a separate Playwright browser install.

### Start the local app

The default `MM_MODE=fake` uses local fake adapters and does not make cloud calls.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python scripts/tasks.py run
```

The local desk is served at `http://127.0.0.1:8765`; the fake room service uses `http://127.0.0.1:8766`. Local demo sign-in is a test helper, not WorkOS authentication. No credentials are needed for fake mode.

If another local app is already using those ports, start this checkout on alternate ports:

```powershell
$env:MM_MODE = 'fake'
$env:MM_LOCAL_DESK_PORT = '18765'
$env:MM_LOCAL_ROOM_PORT = '18766'
$env:DESK_URL = 'http://127.0.0.1:18765'
$env:ROOM_BASE_URL = 'http://127.0.0.1:18766'
python scripts/tasks.py run
```

### Try a two-person flow

1. Open the desk URL and choose **Start a secret**.
2. Sign in using the local demo account page.
3. Choose a mode and role, then create a room.
4. Copy the invitation URL and open it in a second browser context. Sign in as a different test user.
5. Each participant opens their room page and submits a response. For money modes, use a typed amount or the audio control; for Mistletoe, choose Yes or No.
6. Check each browser's verdict or the room status. This local flow uses fake provider adapters and is not a live-service demonstration.

## Tests and checks

Run the suite and static checks with:

```powershell
python scripts/tasks.py test
python scripts/tasks.py lint
python -m mypy src
```

Browser tests are available through `python scripts/tasks.py e2e` when Playwright and its browser are installed. Test outcomes depend on the local environment; this README intentionally contains no fixed test count or claim that a command has passed on every platform.

### What the tests cover

- Domain matching and spoken amount parsing, including number words and ambiguous input.
- Typed requests do not call the Deepgram transcription method.
- Local room creation, invitation joining, sealing, outcome reporting, and secrecy assertions against the desk database and responses.
- The 2 MiB audio request cap and per-role hear/typed request caps.
- All four Mistletoe Yes/No combinations in unit, integration, and browser tests.
- Local demo sign-in and signed-in room setup render without horizontal overflow at desktop, tablet, 390 px, and 360 px browser widths.
- Room capacity reservation under concurrent local creation attempts.
- Concurrent invite claims permit one second participant; per-user room creation has a local rate cap.
- Cancellation requires the creator's signed-in session and a valid CSRF token.
- Receipt download can be retried after Box recovers; verdict reporting resumes from persisted seals after a room process restart.
- Pinecone Records API search and NDJSON condition seeding use fake HTTP tests, including redacted error handling and fallback warning logs.

These tests do not prove provider compatibility, cloud access policy, or Sprite deletion on a live account.

### Run browser tests

After installing Playwright and its browser, run `python scripts/tasks.py e2e`. The e2e tests use local fake adapters and open isolated browser contexts; they do not connect to the live providers.

## Configuration

The application reads these names in `src/middleman/config.py`:

### Desk settings

| Variable | Purpose |
|---|---|
| `MM_MODE` | `fake` (default) or `real`. |
| `MM_SECRET` | Hex-encoded desk signing secret; required in real mode. |
| `DESK_URL` | Public desk base URL. |
| `ROOM_BASE_URL` | Local fake room base URL. |
| `MM_DB_PATH` | Desk SQLite path. |
| `DEEPGRAM_GATEWAY` | Deepgram connector gateway URL. |
| `PINECONE_GATEWAY` | Pinecone connector gateway URL. |
| `PINECONE_TEXT_FIELD` | Record field name used for the seeded condition text; defaults to `text`. |
| `BOX_GATEWAY` | Box connector gateway URL. |
| `WORKOS_CLIENT_ID` | WorkOS client ID. |
| `WORKOS_AUTHKIT_URL` | WorkOS AuthKit base URL; defaults to `https://api.workos.com`. |

### Room settings

`ROOM_ID`, `ROOM_KEY`, `MODE`, `DESK_URL`, `DEEPGRAM_GATEWAY`, `PINECONE_GATEWAY`, and `PINECONE_TEXT_FIELD` are supplied to each room by the desk when it starts the service. `ROOM_KEY` is a per-room signing key. Do not commit actual secrets. Real mode is not a supported production deployment while provider contracts remain unverified.

## Deploy and cleanup

`scripts/deploy_desk.py` calls the Sprites HTTP API at `https://api.sprites.dev` directly from the Python standard library; no `sprite` or `fly` CLI is needed and it works on Windows PowerShell. It asks for the restricted Sprites token with hidden `getpass` input and `WORKOS_CLIENT_ID` with `input()`, uses `MM_SECRET` from the environment or generates one with `secrets.token_hex(32)`, defaults `WORKOS_AUTHKIT_URL` to `https://api.workos.com`, and asks for confirmation before calling the API. It creates or reuses `mm-desk`, uploads every file under `src/middleman`, uploads the token to `/home/sprite/.mm/sprites_token` with mode `0600`, starts the desk service, polls `/health`, and prints `<desk-url>/auth/callback` for WorkOS. Its HTTP flow is covered by fake HTTP tests but is not verified against a real account. The token is org-wide (name-prefix restricted tokens are refused when connectors cover the name), expires in 30 days, and should be revoked after the event. `scripts/destroy_rooms.py` currently lists candidate rooms and does not delete them. `scripts/seed_pinecone.py` and `mm-desk` startup seed `middleman-conditions` with the fixed condition list via the 2026-10 NDJSON upsert (one namespace per mode, never user text). No live cloud resource was created for these changes.

No live cloud resource was created as part of this repository verification. Do not run live deployment or destructive cleanup until the scripts and provider contracts are corrected and reviewed.

## Privacy and security

### Data handled by each component

- The design sends private responses from browser to room; the desk should receive only the outcome. Local secrecy tests cover desk database and responses, but this is not a guarantee about every live provider or infrastructure operator.
- Room state and signing material exist on the room/desk during the workflow. A Sprite operator may be able to inspect room data before deletion.
- Audio is sent to Deepgram in real mode. Provider retention and processing are governed by that provider's terms and settings.
- User text is sent to Pinecone as a search query for condition suggestions; only the fixed condition list is seeded. Pinecone live behavior is unverified.
- Receipt content is intended to contain room ID, mode, outcome, and timestamps, not limits. Box behavior has not been verified live.
- The code has security controls such as signed tickets, CSRF checks, bounded audio, and session cookies, but a full independent security review has not been completed.

See [PRIVACY.md](PRIVACY.md) and [SECURITY.md](SECURITY.md). This project does not claim legal compliance, end-to-end secrecy from infrastructure operators, or production readiness.

### Security controls and limits

The code uses signed session cookies, CSRF checks on desk writes, room-scoped tickets, signed room-to-desk verdict callbacks, and SQLite transactions for room capacity and invitation joins. Responses include CSP, `nosniff`, `no-referrer`, and `frame-ancestors 'none'`; inline script and style remain allowed for current pages. Audio is capped by the room request handler. These controls reduce specific risks but do not protect against a compromised host, a malicious infrastructure operator, unverified provider behavior, or every denial-of-service attack. The threat model in [SECURITY.md](SECURITY.md) lists known gaps.

## Limitations and roadmap

Known gaps include live provider verification, durable recovery for interrupted room creation and destruction, per-IP and provider-usage controls, and operational monitoring. Room capacity reservation and invitation joining use SQLite write transactions; creation also has an in-process per-user rate cap. Receipt retry occurs when a participant retries the receipt request, not from a separate background worker. Login state and the creator's ability to retrieve an invitation are in memory; the UI gives a clear restart message when the invite cannot be recovered. Verdict reporting retries and resumes after a room process restart when both seals are persisted, but this is not a complete workflow journal.

Planned work, subject to verification and available time:

- Verify real Sprites, WorkOS, Deepgram, Pinecone, and Box contracts without exposing secrets.
- Make creation, joining, sealing, callbacks, receipts, and destruction safe under retries and concurrent requests.
- Verify the deployment, seeding, and cleanup scripts against a live Sprites account.
- Add monitoring, alerting, abuse protection, and recovery procedures.
- Support more than two concurrent rooms only when the infrastructure plan supports it.
- Evaluate a managed database and multiple desk instances when there is a measured need.
- Consider more currencies and languages after the core workflow is reliable.
- Obtain qualified legal review for applicable markets before real-user launch.

## Project documentation

- [Product requirements](docs/PRD.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Setup notes](docs/SETUP.md)
- [Engineering tasks](docs/TASKS.md)
- [Demo script](docs/DEMO.md)
- [Submission notes](docs/SUBMISSION.md)
- [Privacy notice](PRIVACY.md)
- [Security and threat model](SECURITY.md)
- [Contributor guide](CONTRIBUTING.md)

## Project structure

```text
middleman/
├── assets/                         Logo, favicon, and desktop/mobile landing screenshots
├── docs/                           PRD, setup, architecture, demo, submission, decisions
├── scripts/                        Local run, test/lint tasks, deployment and maintenance tools
├── spikes/                         Throwaway integration experiments
├── src/middleman/
│   ├── adapters/                   Sprites, WorkOS, Deepgram, Pinecone, Box, and fakes
│   ├── desk/                       Long-lived HTTP desk, routes, services, SQLite repository
│   ├── domain/                     Amount parsing, conditions, and deterministic rules
│   ├── room/                       Disposable-room HTTP service and state
│   ├── security/                   Sessions, CSRF, tickets, and signatures
│   └── web/
│       ├── static/                 CSS, JavaScript, favicon, PNG stills, and WebP animations
│       └── templates/              Landing, local login, room setup, and screen reference pages
├── tests/
│   ├── e2e/                        Playwright browser flows and responsive layout checks
│   ├── fakes/                      Test support
│   ├── integration/                Desk/room workflows and secrecy checks
│   └── unit/                       Domain, adapter, and security checks
├── AGENTS.md                      Repository-specific engineering instructions
├── PRIVACY.md                     Data handling and privacy notes
├── README.md
├── SECURITY.md                    Security notes and known gaps
└── pyproject.toml                 Python and development-tool configuration
```

## License

MIT. See [LICENSE](LICENSE).
