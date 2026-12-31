# Submission — The Middleman

## One-sentence description
"A computer that is born to hear two secrets, answer one question, and be destroyed."

## Short description (social post, tag @flydotio)
Built The Middleman for Fly.io Hack-mas 2026: two people seal their private limits into a disposable Fly.io Sprites room, learn only whether they overlap, and the room is destroyed. An agent running on Sprites listens with Deepgram, suggests conditions from Pinecone, applies deterministic rules (no LLM decision), reports the signed answer, and destroys its own temporary room. WorkOS sign-in, Box receipt, Sprites connectors. Demo video: production/launch-film/middleman-launch.mp4 (recorded on the live site). Live site: https://mm-desk-catam.sprites.app. @flydotio #Hackmas

## How it meets the Hack-mas rules

| Rule | Evidence | Status |
|---|---|---|
| Built Dec 26 to Jan 1 | Commit history from 28 to 30 December 2026 (`git log`); PRD dated 28 December 2026 (`docs/PRD.md`). | Within the build window; remaining work through 1 January: pending. |
| An agent running on Fly.io Sprites | `scripts/deploy_desk.py` deploys `mm-desk` through the Sprites HTTP API; `src/middleman/desk/services.py` creates a disposable `mm-room-*` Sprite; `src/middleman/room/services.py` listens, suggests conditions, applies rules, and reports the signed answer before the room is destroyed. No LLM makes the decision (`src/middleman/domain/rules.py`). | Desk verified live (30 Dec 2026); full two-person flow recorded live (`production/launch-film/shots.json`); rooms tested with fakes. |
| Uses Sprites connectors | `src/middleman/desk/launch.py` resolves Deepgram, Pinecone, and Box gateway URLs; `src/middleman/adapters/deepgram.py`, `pinecone.py`, and `box.py` call them without provider API keys in our code. | Implemented, tested with fakes; Deepgram connector not yet verified connected live. |
| Code, demo, and short description | Code in this repository; one-sentence description and social post above; local fake-mode screenshots in `assets/`; demo video at `production/launch-film/middleman-launch.mp4`. | Code, short description, and demo video present; social post and public repo link: pending. Live site: https://mm-desk-catam.sprites.app |

## Services

| Service | What it does here | Implementation | Status |
|---|---|---|---|
| Sprites | Desk calls `https://api.sprites.dev` directly with a desk-only token file; creates and destroys `mm-room-*` rooms. | `src/middleman/adapters/sprites.py`, `src/middleman/desk/services.py`, `scripts/deploy_desk.py` | Desk verified live (30 Dec 2026); room creation + verdict recorded live; sprite 404 destruction not confirmed. |
| Box | Stores and retrieves a receipt with room metadata and outcome, not private limits. | `src/middleman/adapters/box.py` | Tested with fakes; verified live: pending. |
| Pinecone | Suggests conditions from spoken or typed text against the seeded fixed list, one namespace per mode. | `src/middleman/adapters/pinecone.py`, `scripts/seed_pinecone.py` | Tested with fakes (fake HTTP); verified live: pending. |
| WorkOS | Authenticates users with an authorization code and PKCE, no client secret. | `src/middleman/adapters/workos.py` | Tested with fakes; verified live: pending (sign-in flow reached `/create` on live site during filming). |
| Deepgram | Transcribes uploaded audio and synthesizes verdict speech. | `src/middleman/adapters/deepgram.py` | Tested with fakes; connector verified connected live: pending (film used typed input only). |

## Status and evidence

### Verified live, 30 Dec 2026

- Deployed to a Sprites 2 sprite (`mm-desk-catam.sprites.app`).
- Public landing page loads.
- Full two-person rent flow recorded live: room created, invite shared, typed limits sealed, verdict "You overlap" displayed, gone page shown.
- Demo video: `production/launch-film/middleman-launch.mp4` (85.93s), recorded on `https://mm-desk-catam.sprites.app`.

### Tested with fakes

- 133 unit and integration tests pass (pytest, commit `1ffdd66`).
- mypy: no issues found in 35 source files.
- ruff: all checks passed, 70 files formatted.
- CI: latest run on master (commit `1ffdd66`) completed success.

### Not yet verified live

- Room destruction confirmed via 404 on the real Sprite (sprite returned 200 at check time).
- Voice input and Deepgram speech on the real site.
- Pinecone condition suggestions from a real query on the real site.
- Box receipt visible in the Box folder.
- Mistletoe flow on the real site.

A separate live-site attempt (`rent2_log.txt`) recorded `CREATE FAILED` with `room_id None` on `https://mm-desk-catam.sprites.app`, showing live operation is not yet reliable.

## Limitations

- The Sprites API token on mm-desk is org-wide (prefix-restricted tokens are refused when connectors cover the name). It expires in 30 days and should be revoked after the event.
- The free Sprites tier allows 2 concurrent rooms.
- Trial credit is limited; no paid plan is used.
- Real-provider and live Sprite operation for rooms, voice, Pinecone, and Box have not been verified.

Nothing in this document is marked "verified live" pending explicit confirmation from the project owner. No calls were made to Fly or any provider for these changes.

