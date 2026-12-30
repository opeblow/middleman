# Submission — The Middleman

## One-sentence description
"A computer that is born to hear two secrets, answer one question, and be destroyed."

## Short description (social post, tag @flydotio)
Built The Middleman for Fly.io Hack-mas 2026: two people seal their private limits into a disposable Fly.io Sprites room, learn only whether they overlap, and the room is destroyed. An agent running on Sprites listens with Deepgram, suggests conditions from Pinecone, applies deterministic rules (no LLM decision), reports the signed answer, and destroys its own temporary room. WorkOS sign-in, Box receipt, Sprites connectors. Demo video: pending. Code: this checkout (public link pending). @flydotio #Hackmas

## How it meets the Hack-mas rules

| Rule | Evidence | Status |
|---|---|---|
| Built Dec 26 to Jan 1 | Commit history from 28 to 30 December 2026 (`git log`); PRD dated 28 December 2026 (`docs/PRD.md`). | Within the build window; remaining work through 1 January: pending. |
| An agent running on Fly.io Sprites | `scripts/deploy_desk.py` deploys `mm-desk` through the Sprites HTTP API; `src/middleman/desk/services.py` creates a disposable `mm-room-*` Sprite; `src/middleman/room/services.py` listens, suggests conditions, applies rules, and reports the signed answer before the room is destroyed. No LLM makes the decision (`src/middleman/domain/rules.py`). | Implemented, tested with fakes; verified live: pending. |
| Uses Sprites connectors | `src/middleman/desk/launch.py` resolves Deepgram, Pinecone, and Box gateway URLs; `src/middleman/adapters/deepgram.py`, `pinecone.py`, and `box.py` call them without provider API keys in our code. | Implemented, tested with fakes; verified live: pending. |
| Code, demo, and short description | Code in this repository; one-sentence description and social post above; local fake-mode screenshots in `assets/`. | Code and short description: present; public repo link, live app, and demo video: pending. |

## Services

| Service | What it does here | Implementation | Status |
|---|---|---|---|
| Sprites | Desk calls `https://api.sprites.dev` directly with a desk-only token file; creates and destroys `mm-room-*` rooms. | `src/middleman/adapters/sprites.py`, `src/middleman/desk/services.py`, `scripts/deploy_desk.py` | Tested with fakes; verified live: pending. |
| Box | Stores and retrieves a receipt with room metadata and outcome, not private limits. | `src/middleman/adapters/box.py` | Tested with fakes; verified live: pending. |
| Pinecone | Suggests conditions from spoken or typed text against the seeded fixed list, one namespace per mode. | `src/middleman/adapters/pinecone.py`, `scripts/seed_pinecone.py` | Tested with fakes (fake HTTP); verified live: pending. |
| WorkOS | Authenticates users with an authorization code and PKCE, no client secret. | `src/middleman/adapters/workos.py` | Tested with fakes; verified live: pending. |
| Deepgram | Transcribes uploaded audio and synthesizes verdict speech. | `src/middleman/adapters/deepgram.py` | Tested with fakes; verified live: pending. |

Nothing in this document is marked "verified live" pending explicit confirmation from the project owner. No calls were made to Fly or any provider for these changes.
