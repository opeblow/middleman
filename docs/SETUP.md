# Setup — The Middleman

Beginner-friendly numbered steps. Every step below is yours unless marked **[OPE]** (only Ope can do it). WorkOS, Box, Pinecone and Deepgram come first; the Fly account comes last because its $1 credit lasts 7 days. Do not create the Fly account until you are ready to run STEP 2 spikes.

## 0. Clone and install

1. `git clone` this repo, then `cd middleman`.
2. `python -m venv .venv && .venv\Scripts\Activate.ps1` (Windows) or `source .venv/bin/activate`.
3. `pip install -e ".[dev]"` — installs pytest, ruff, mypy and Playwright from `pyproject.toml`. Ask before installing anything else.
4. Copy `.env.example` to `.env` and fill in names only where marked. Never paste real secrets into this file outside your local machine; never commit it.

## 1. WorkOS (staging) — sign-in

**[OPE]** Create a WorkOS staging app at https://dashboard.workos.com.
- Create an AuthKit configuration. Set the redirect URI to `https://<your-fly-app>.fly.dev/auth/callback` (use `http://localhost:8080/auth/callback` locally).
- Copy the **Client ID**. There is no client secret (PKCE).
- Access policy: allow the `sprites.app` / Fly HTTPS redirect only. Deny `http://` except `localhost`.
- Endpoint allow-list: `https://api.workos.com`, `https://<your-workos-domain>.workos.com`.

Config values (put names in `.env.example`, real values in your private env):

| Config | Where to find it |
|---|---|
| `WORKOS_CLIENT_ID` | WorkOS dashboard → AuthKit → Configuration → Client ID |
| `WORKOS_AUTHKIT_URL` | WorkOS dashboard → AuthKit → Configuration → AuthKit URL |

Verify: open `http://localhost:8080/auth/login`, sign in, return to the app with a session cookie.

## 2. Box — receipt storage

**[OPE]** Create a Box developer app (Custom App, OAuth 2.0 with JWT or OAuth) at https://developer.box.com.
- Create a folder for receipts. Note the folder ID.
- Generate a public/private keypair if your app uses JWT; store the private key only in your private env / Fly secret.
- Access policy: `file` write/upload and `file` read/download in the receipts folder only. No delete/share forwarding — the desk streams receipts itself.
- Endpoint allow-list: `https://upload.box.com/api/2.0/files/content`, `https://api.box.com/api/2.0`.

Config values:

| Config | Where to find it |
|---|---|
| `BOX_CLIENT_ID` | Box developer console → app → Configuration |
| `BOX_CLIENT_SECRET` | Box developer console (keep secret) |
| `BOX_RECEIPTS_FOLDER_ID` | Box: open the receipts folder, the ID is in the URL |
| `BOX_PRIVATE_KEY` / `BOX_PRIVATE_KEY_PASSWORD` | generated keypair (JWT apps) |

Verify: from a fake desk service, upload a 1-byte file to the folder and download it back.

## 3. Pinecone Starter — condition suggestions

**[OPE]** Create a Pinecone Starter index at https://console.pinecone.io.
- Free starter index. Model: `llama-text-embed-v2` (hosted inference).
- Name the index `middleman-conditions`. Dimension matches the embedding model output.
- Access policy: `query` and `upsert` only; no metadata filtering on user text. Never store user text — only fixed condition list embeddings.
- Endpoint allow-list: your Pinecone index host (`*.svc.pinecone.io`).

Config values:

| Config | Where to find it |
|---|---|
| `PINECONE_API_KEY` | Pinecone console → API keys |
| `PINECONE_INDEX_HOST` | Pinecone console → index → Endpoint |
| `PINECONE_INDEX_NAME` | `middleman-conditions` |

Verify: run `python scripts/seed_pinecone.py` (against a fake adapter first), then query one fixed condition phrase and expect a match.

## 4. Deepgram — speech-to-text and TTS

**[OPE]** Create a Deepgram project at https://dashboard.deepgram.com.
- Create an API key with `listen` (STT) and `speak` (TTS) scopes.
- Access policy: `POST /v1/listen` and `POST /v1/speak` only.
- Endpoint allow-list: `https://api.deepgram.com/v1/listen`, `https://api.deepgram.com/v1/speak`.

Config values:

| Config | Where to find it |
|---|---|
| `DEEPGRAM_API_KEY` | Deepgram dashboard → API keys |

Verify: POST a short audio fixture to `/v1/listen` through your adapter fake and assert a transcript comes back.

## 5. Fly.io — hosting — **[OPE] — create LAST**

Create the Fly account **just before STEP 2 spikes**, after the four accounts above. The $1 credit lasts 7 days.

1. `fly auth signup` (no card → $1 credit, 7 days). Do this only when ready to build.
2. `fly apps create middleman` → picks a `<name>.fly.dev` hostname. Record it; it becomes the WorkOS redirect base.
3. Create the desk Sprite: `fly sprite create mm-desk ...` (or via the Sprites API from your laptop during spikes).
4. Set Fly secrets: `fly secrets set WORKOS_CLIENT_ID=... DEEPGRAM_API_KEY=...` etc. Never put secrets in git or in Sprite env files except `ROOM_KEY` (per-room, random, generated at create time).

Config values:

| Config | Where to find it |
|---|---|
| `FLY_APP_NAME` | `fly apps list` |
| `FLY_API_TOKEN` | `fly tokens create deploy` |
| `SPRITES_API_URL` | `https://api.sprites.dev` (read gateway URL inside a Sprite with `sprite-env connectors find sprites-api`) |

Verify: `fly status` shows the desk Sprite healthy; `curl <desk-url>/health` returns `{"ok":true}`.

## 6. Deploy

1. `python scripts/tasks.py deploy` (builds the desk image and deploys to Fly).
2. `curl https://<app>.fly.dev/` → landing page renders.
3. Sign in with WorkOS; create a room; two browsers reach a verdict; the room URL returns 404.

## Common errors

| Error | Fix |
|---|---|
| WorkOS `redirect_uri mismatch` | Add the exact `http://localhost:8080/auth/callback` and `https://<app>.fly.dev/auth/callback` URIs in the WorkOS dashboard. |
| Box `401 unauthorized` | Check the private key and config ID; JWT apps need a valid key pair. |
| Pinecone index not found | Create the index in the Starter tier first; confirm host and index name. |
| Deepgram `401` | Confirm the API key has both `listen` and `speak` scopes. |
| Fly credit exhausted | You created the account too early; destroy stray Sprites and ask before adding a card. |
