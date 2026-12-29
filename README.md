# The Middleman

**A computer that is born to hear two secrets, answer one question, and be destroyed.**

The Middleman helps two people check whether their private limits overlap without either person sending a limit to the long-lived desk. Each browser sends its limit directly to a temporary room. The room applies deterministic rules and reports the result to the desk. This repository is a Hack-mas 2026 prototype; real-provider and live Sprite operation have not been verified, so do not use it for binding financial, employment, housing, or personal decisions.

## Contents

- [What it does](#what-it-does)
- [Current status](#current-status)
- [Screenshots and demo](#screenshots-and-demo)
- [How it works](#how-it-works)
- [Sponsor services](#sponsor-services)
- [Run locally](#run-locally)
- [Tests and checks](#tests-and-checks)
- [Configuration](#configuration)
- [Deploy and cleanup](#deploy-and-cleanup)
- [Privacy and security](#privacy-and-security)
- [Limitations and roadmap](#limitations-and-roadmap)
- [Project documentation](#project-documentation)
- [License](#license)

## What it does

For rent, price, and salary, one person enters the most they will pay and the other enters the least they will accept. The room reports whether the numbers overlap, subject to the selected conditions. Mistletoe mode asks each person for an explicit yes or no and reports whether both said yes. Matching rules are deterministic Python code; there is no LLM decision-making.

The intended flow is: create a room, share a one-use invitation, each person enters and confirms their own private response, receive the result, and remove the temporary room. The local fake mode exercises this flow without contacting cloud providers.

## Current status

Status below distinguishes local evidence from live service evidence. Passing fake-adapter tests does not verify a provider contract or a deployed service.

| Area | Status | Evidence / limitation |
|---|---|---|
| Domain matching and Mistletoe yes/no outcomes | Tested locally | Unit and integration tests use deterministic data. |
| Desk and room flow | Tested with fakes | Local tests exercise room creation, joining, sealing, result delivery, and secrecy checks. |
| Audio upload and transcription adapter | Implemented; live unverified | No real Deepgram request has been made. |
| WorkOS AuthKit adapter | Implemented; live unverified | No real sign-in has been completed against WorkOS. |
| Pinecone suggestions | Not operational in real mode | Adapter intentionally reports its gateway contract as unverified. |
| Box receipts | Implemented; live unverified | No real upload or read has been confirmed. |
| Sprites room lifecycle | Implemented; live unverified | No live Sprite has been created or destroyed in this verification. |
| Production operation | Not verified | No production deployment, monitoring, or recovery exercise is claimed. |

## Screenshots and demo

- **App screenshots/GIF:** not yet captured from a running app. Add only real captures here.
- **Live application:** not deployed; link pending.
- **Demo video:** not recorded; link pending.

## How it works

```mermaid
flowchart LR
    A[Browser A] -->|sign-in, room metadata| D[Desk and SQLite]
    B[Browser B] -->|sign-in, room metadata| D
    A -->|private response and audio| R[Temporary room]
    B -->|private response and audio| R
    R -->|signed outcome only| D
    R -->|transcription request| G[Deepgram]
    R -.->|condition suggestions; adapter unverified| P[Pinecone]
    D -->|receipt metadata; adapter unverified live| X[Box]
    D -->|create and destroy room; unverified live| S[Sprites API]
```

The intended trust boundary keeps amounts, answers, and selected conditions in the room. The desk code stores room metadata and the reported outcome. The room persists sealed responses in its own `state.json` while it is active. A disposable Sprite limits retention, but it does not prevent its infrastructure operator from accessing data before deletion. The detailed design and current implementation gaps are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [SECURITY.md](SECURITY.md).

## Sponsor services

| Service | Intended use | Current evidence |
|---|---|---|
| Fly.io Sprites | Run the desk and create short-lived room Sprites through the Sprites API connector. | Adapter and local fake exist; live connector behavior is unverified. |
| WorkOS AuthKit | Authenticate users using an authorization code and PKCE. | Adapter exists; endpoint and response shape require live verification. |
| Deepgram | Transcribe uploaded audio and synthesize verdict speech. | Adapter exists; no live request verified. Typed text is handled separately by the room. |
| Pinecone Starter | Suggest fixed-list conditions from spoken or typed text. | Real adapter is intentionally unverified and currently raises an error; local fake suggestions are tested. |
| Box | Store and retrieve a receipt containing room metadata and outcome, not private limits. | Adapter exists; upload/read contract is unverified live. |

## Run locally

Requires Python 3.11 or newer. The default `MM_MODE=fake` uses local fake adapters and does not make cloud calls.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python scripts/tasks.py run
```

The local desk is served at `http://127.0.0.1:8765`; the fake room service uses `http://127.0.0.1:8766`. The local sign-in page is a test helper, not WorkOS authentication. No credentials are needed for fake mode.

## Tests and checks

Run the suite and static checks with:

```powershell
python scripts/tasks.py test
python scripts/tasks.py lint
python -m mypy src
```

Browser tests are available through `python scripts/tasks.py e2e` when Playwright and its browser are installed. Test outcomes depend on the local environment; this README intentionally contains no fixed test count or claim that a command has passed on every platform. Fake adapters verify application behavior against fakes only.

## Configuration

The application reads these names in `src/middleman/config.py`:

| Variable | Purpose |
|---|---|
| `MM_MODE` | `fake` (default) or `real`. |
| `MM_SECRET` | Hex-encoded desk signing secret; required in real mode. |
| `DESK_URL` | Public desk base URL. |
| `ROOM_BASE_URL` | Local fake room base URL. |
| `MM_DB_PATH` | Desk SQLite path. |
| `SPRITES_GATEWAY` | Sprites connector gateway URL. |
| `DEEPGRAM_GATEWAY` | Deepgram connector gateway URL. |
| `PINECONE_GATEWAY` | Pinecone connector gateway URL. |
| `BOX_GATEWAY` | Box connector gateway URL. |
| `WORKOS_CLIENT_ID` | WorkOS client ID. |
| `WORKOS_AUTHKIT_URL` | WorkOS AuthKit base URL. |

Room runtime settings (`ROOM_ID`, `ROOM_KEY`, `MODE`, `DESK_URL`, and provider gateway URLs) are supplied to each room by the desk. Do not commit actual secrets. Real mode is not a supported production deployment while provider contracts remain unverified.

## Deploy and cleanup

There is no verified deployment command yet. `scripts/deploy_desk.py` currently invokes `fly deploy`, which does not implement the documented Sprites deployment flow. `scripts/destroy_rooms.py` currently lists candidate rooms and does not delete them. `scripts/seed_pinecone.py` currently prints the fixed condition counts and does not seed a Pinecone index. Do not treat these scripts as operational deployment or cleanup tools.

No live cloud resource was created as part of this repository verification. Do not run live deployment or destructive cleanup until the scripts and provider contracts are corrected and reviewed.

## Privacy and security

- The design sends private responses from browser to room; the desk should receive only the outcome. Local secrecy tests cover desk database and responses, but this is not a guarantee about every live provider or infrastructure operator.
- Room state and signing material exist on the room/desk during the workflow. A Sprite operator may be able to inspect room data before deletion.
- Audio is sent to Deepgram in real mode. Provider retention and processing are governed by that provider's terms and settings.
- Conditions may be sent to Pinecone for suggestions if a working real adapter is configured. The current real adapter is unverified.
- Receipt content is intended to contain room ID, mode, outcome, and timestamps, not limits. Box behavior has not been verified live.
- The code has security controls such as signed tickets, CSRF checks, bounded audio, and session cookies, but a full independent security review has not been completed.

See [PRIVACY.md](PRIVACY.md) and [SECURITY.md](SECURITY.md). This project does not claim legal compliance, end-to-end secrecy from infrastructure operators, or production readiness.

## Limitations and roadmap

Known gaps include live provider verification, durable recovery for interrupted room operations, atomic invitation consumption and active-user checks during joining, retryable receipt delivery, and operational monitoring. Room creation capacity is reserved in a SQLite write transaction. The cancellation route has server-side session and CSRF checks, but its client flow still needs product review.

Planned work, subject to verification and available time:

- Verify real Sprites, WorkOS, Deepgram, Pinecone, and Box contracts without exposing secrets.
- Make creation, joining, sealing, callbacks, receipts, and destruction safe under retries and concurrent requests.
- Replace deployment and cleanup placeholders with verified Sprites operations.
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

## License

MIT. See [LICENSE](LICENSE).
