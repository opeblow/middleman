<div align="center">

<img src="assets/middleman-logo.svg" alt="The Middleman" width="360">

### Say your number without saying it.

A computer that is born to hear two secrets, answer one question, and be destroyed.

[![CI](https://github.com/opeblow/middleman/actions/workflows/ci.yml/badge.svg)](https://github.com/opeblow/middleman/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Runtime: standard library](https://img.shields.io/badge/runtime-Python%20standard%20library-2F855A)
![License: MIT](https://img.shields.io/badge/license-MIT-blue)

**[Live site](https://mm-desk-catam.sprites.app)** · **[60-second demo](https://mm-desk-catam.sprites.app/demo)** (simulated, no account) · **[Tests & audit](https://mm-desk-catam.sprites.app/tests)**

</div>

![The Middleman landing page](docs/review/screens/final3-d-01-landing.png)

## Contents

- [The problem](#the-problem)
- [How it works](#how-it-works)
- [Screens](#screens)
- [Built with](#built-with)
- [Why it is an agent](#why-it-is-an-agent)
- [Tests and audit](#tests-and-audit)
- [Run it locally](#run-it-locally)
- [Security and privacy](#security-and-privacy)
- [Limitations](#limitations)
- [Documentation](#documentation)

## The problem

In a negotiation over rent, salary or price, whoever says their number first loses leverage. The Middleman lets two people find out whether their limits overlap without either one revealing theirs. It also has a Mistletoe mode for a private yes or no.

## How it works

1. One person makes a room and shares a single-use invite link.
2. The other person joins with a different account.
3. Each seals a private limit, spoken or typed, straight into the room.
4. Plain Python rules compare the two limits. No AI model makes the decision.
5. Both people learn only the answer: *you overlap*, or *no overlap*.
6. The room is destroyed. The site only says "destroyed" once the Sprites API answers 404.

![Architecture: who sees what](docs/architecture.svg)

| Part | Lifetime | What it does | Sees the limits? |
|---|---|---|---|
| **Browser** | One visit | Sends a limit directly to the room | Its own only |
| **Room** (`mm-room-*`) | Minutes | Applies the rules and reports one signed answer | Yes, until it is destroyed |
| **Desk** (`mm-desk`) | Long-lived | Sign-in, invites, creating and destroying rooms, receipts | Never |

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Screens

Captured in Chrome from a local run with stand-in services and made-up data.

| | |
|---|---|
| ![A new room with its invite link](docs/review/screens/final3-d-05-real-waiting.png) | ![Entering a limit in a room](docs/review/screens/final3-d-06-real-entry-b.png) |
| **A new room.** It comes with a single-use invite link. | **Your side.** Each person seals a limit in private. |
| ![Solo demo](docs/review/screens/final3-d-03-solo-hypothetical.png) | ![Solo demo answer](docs/review/screens/final3-d-04-solo-verdict.png) |
| **Solo demo.** Try the idea alone, with a simulated room. | **The answer.** What was revealed, and what stayed private. |

Longer pages: [a finished room, with its log and privacy receipt](docs/review/screens/final3-d-09-real-verdict-journal.png) · [what you see when deletion can't be confirmed](docs/review/screens/final3-d-10-failure-destroy-not-confirmed.png)

## Built with

| Service | What it does here | Code |
|---|---|---|
| **Fly.io Sprites** | Hosts the desk and every disposable room | [`adapters/sprites.py`](src/middleman/adapters/sprites.py), [`deploy_desk.py`](scripts/deploy_desk.py) |
| **WorkOS AuthKit** | Signs in two separate accounts | [`adapters/workos.py`](src/middleman/adapters/workos.py) |
| **Deepgram** | Hears a spoken limit and reads the verdict aloud | [`adapters/deepgram.py`](src/middleman/adapters/deepgram.py) |
| **Pinecone** | Suggests conditions such as "pets allowed", only if the person opts in | [`adapters/pinecone.py`](src/middleman/adapters/pinecone.py) |
| **Box** | Stores the receipt, which never contains an amount | [`adapters/box.py`](src/middleman/adapters/box.py) |

Deepgram, Pinecone and Box are called through Sprites connectors, so their keys are never in the code or on a Sprite. The app itself uses only the Python standard library, with plain HTML, CSS and JavaScript.

## Why it is an agent

The **Steward** runs in the background on the desk. On a timer, without waiting for a page visit, it checks every room, decides what each one needs, and acts: it expires old rooms, deletes finished ones, checks for the 404, retries failures, and uploads receipts. Each room page shows a log of what it did. An idle Sprite can go to sleep, so the timer may pause until the desk wakes up again.

It follows fixed rules and is **not an LLM agent**. No model ever sees a limit. The full reasoning is in [AGENT-QUALIFICATION.md](docs/review/AGENT-QUALIFICATION.md).

## Tests and audit

Results are published on the site, so you can check them without cloning the repo.

| Report | What it shows |
|---|---|
| [Automated checks](https://mm-desk-catam.sprites.app/tests#automated) | Unit and integration tests, type checks, linting |
| [Live checks](https://mm-desk-catam.sprites.app/tests#live) | What has been seen working on the real site, service by service, and what has not |
| [Audit fixes](https://mm-desk-catam.sprites.app/tests#audit) | Each audit finding, how it was fixed, and the check behind it |
| [Security controls](https://mm-desk-catam.sprites.app/tests#invariants) | The privacy and security rules, including the partial ones |
| [Raw JSON](https://mm-desk-catam.sprites.app/api/tests) | The same report as data |

The page is a snapshot and names the commit it was made from. For the newest commit, see [CI](https://github.com/opeblow/middleman/actions/workflows/ci.yml), which also runs the browser tests. To refresh the snapshot, run `python scripts/generate_test_report.py`, then redeploy.

**Not yet confirmed live:** voice, Pinecone suggestions, Box receipts, Mistletoe mode, and a 404 from a destroyed room. These are tested with stand-in services only.

## Run it locally

You need Python 3.11 or newer. The local app uses stand-in services, so no accounts or keys are needed.

```bash
git clone https://github.com/opeblow/middleman.git
cd middleman
python scripts/local_run.py
```

Open http://127.0.0.1:8765 for the app, or http://127.0.0.1:8765/demo for the solo demo. To try a full deal, open the app in a normal window and a private one, and sign in with two different names.

If the ports are taken, set `MM_LOCAL_DESK_PORT` and `MM_LOCAL_ROOM_PORT`.

### Run the checks

```bash
pip install -e ".[dev]"
python -m pytest tests/unit tests/integration -q
python -m mypy src
python -m ruff check src tests scripts
python -m ruff format --check src tests scripts
```

For the browser tests, run `playwright install chromium`, then `python -m pytest tests/e2e -q`.

To deploy your own copy, follow [docs/SETUP.md](docs/SETUP.md).

## Security and privacy

- **Limits go from the browser to the room only.** The desk never receives, stores or logs them.
- **Rooms are short-lived.** A room keeps limits unencrypted on its own disk until it is destroyed.
- **Invites work once.** They are stored hashed, and the second person must use a different account.
- **Audio is never written to disk**, and request bodies are never logged.
- **Pinecone is off by default.** If you turn it on, amounts are removed from your words first, but names and places are not.
- **Repeat rooms are capped,** because every answer reveals one bit. The same two accounts get 2 answered rooms per topic and 4 in total every 24 hours.
- **Not claimed:** end-to-end encryption, zero-knowledge proofs, or forensic erasure. You are trusting whoever runs the desk, and Fly.io as the host.

Full details: [SECURITY.md](SECURITY.md) and [PRIVACY.md](PRIVACY.md).

## Limitations

- This is a hackathon prototype. Don't use it for binding financial, housing or job decisions.
- Only two rooms can be open at once on the free Sprites tier.
- The desk's Sprites token covers the whole organization. It expires after 30 days and should be revoked after the event.

## Documentation

| Document | What's in it |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | Components, sequence diagrams, trust boundaries |
| [Setup](docs/SETUP.md) | Accounts, connectors and deployment |
| [Demo guide](docs/DEMO.md) | A 60 to 90 second walkthrough |
| [Submission notes](docs/SUBMISSION.md) | The Hack-mas description and evidence for each claim |
| [Security review](docs/review/SECURITY-003.md) | Security and operations findings |
| [Live checklist](docs/review/LIVE-QUALIFICATION.md) | Steps for checking the real site |
| [Independent assessment](docs/review/JUDGE-003.md) | The final review of the project |
| [Contributing](CONTRIBUTING.md) | How to help |

## Thanks

Built for [Fly.io Hack-mas 2026](https://fly.io/hackmas), between 28 December and 1 January. Thank you to Fly.io, Box, Pinecone, WorkOS and Deepgram.

Released under the [MIT License](LICENSE).
