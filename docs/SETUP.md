# Setup — The Middleman (Sprites only)

Beginner-friendly numbered steps. Every step below is yours unless marked **[OPE]** (only Ope can do it). WorkOS, Box, Pinecone and Deepgram come first; the Sprites account comes last because its $1 credit lasts 7 days. Do not create the Sprites account until you are ready to run STEP 2 spikes.

Connector credentials (Sprites API tokens, Deepgram/Pinecone keys, Box OAuth) are entered **in the Fly dashboard only** — open your organization → Connectors → Add connection. They never appear in `.env`, in code, in Sprite env files, or in logs.

## 0. Clone and install

1. `git clone` this repo, then `cd middleman`.
2. `python -m venv .venv && .venv\Scripts\Activate.ps1` (Windows) or `source .venv/bin/activate`.
3. `pip install -e ".[dev]"` — installs pytest, ruff, mypy and Playwright from `pyproject.toml`. Ask before installing anything else.
4. Copy `.env.example` to `.env` and fill in names only. Never paste real secrets into this file outside your local machine; never commit it.
5. Install the Sprites CLI (Sprites 1) — official install page: https://docs.fly.io/sprites/sprites-1/cli/installation.md

   **Windows (x86-64):**
   ```powershell
   Invoke-WebRequest -Uri "https://sprites-binaries.t3.storage.dev/client/v0.0.1-rc48/sprite-windows-amd64.zip" -OutFile "sprite-windows-amd64.zip"
   Expand-Archive sprite-windows-amd64.zip -DestinationPath $env:USERPROFILE\bin
   [Environment]::SetEnvironmentVariable("Path", $env:Path + ";$env:USERPROFILE\bin", "User")
   sprite upgrade
   sprite --help
   ```
   For ARM64 Windows, replace `amd64` with `arm64` in the URL above.

## 1. WorkOS (staging) — sign-in

**[OPE]** Create a WorkOS staging app at https://dashboard.workos.com.
- Create an AuthKit configuration. No client secret (PKCE).
- The redirect URI is the mm-desk Sprite URL plus `/auth/callback` (you learn the Sprite URL after creating it in step 6), plus `http://localhost:8765/auth/callback` for the spike.
- Access policy: allow the mm-desk Sprite HTTPS URL and `http://localhost:8765` only. Deny all other `http://`.
- Endpoint allow-list: `https://api.workos.com`, `https://<your-workos-domain>.workos.com`.

Config values (names in `.env.example`, real values in your private env):

| Config | Where to find it |
|---|---|
| `WORKOS_CLIENT_ID` | WorkOS dashboard → AuthKit → Configuration → Client ID |
| `WORKOS_AUTHKIT_URL` | WorkOS dashboard → AuthKit → Configuration → AuthKit URL |

Verify: open `http://localhost:8765/auth/callback` flow via the spike (step 8), then the real mm-desk `/auth/login`.

## 2. Box — receipt storage (OAuth connector, no JWT)

**[OPE]** In the Fly dashboard, open your organization → Connectors → Add connection → Box.
- Choose the **OAuth** flow: you are sent through Box's consent screen in a new tab. Approve access; Sprites stores the resulting token encrypted.
- **No JWT, no keypair, no custom app** unless the connector detail page requires one.
- Create a Box folder for receipts. Note the folder ID.
- Access policy (Connector detail page → Access Configuration): grant access to Sprites whose name starts with `mm-desk` (Name Prefix). Endpoint allow-list (set via the Connectors API, not yet editable from the dashboard): `https://upload.box.com/api/2.0/files/content` and `https://api.box.com/api/2.0`. Box does not forward deletion or sharing changes, so the desk streams receipts itself.

Config values:

| Config | Where to find it |
|---|---|
| `BOX_RECEIPTS_FOLDER_ID` | Box: open the receipts folder, the ID is in the URL |

Verify: from a fake desk service, upload a 1-byte file to the folder and download it back.

## 3. Pinecone Starter — condition suggestions

**[OPE]** In the Fly dashboard, open your organization → Connectors → Add connection → Pinecone.
- **Bring your own key**: paste your Pinecone API key.
- Name the index `middleman-conditions`. Model: `llama-text-embed-v2` (hosted inference).
- Access policy: grant access to Sprites whose name starts with `mm-desk` (Name Prefix). Endpoint allow-list: your Pinecone index host (`*.svc.pinecone.io`). Never store user text — only fixed condition list embeddings.

Config values:

| Config | Where to find it |
|---|---|
| `PINECONE_API_KEY` | Pinecone console → API keys (entered in dashboard only) |
| `PINECONE_INDEX_HOST` | Pinecone console → index → Endpoint |
| `PINECONE_INDEX_NAME` | `middleman-conditions` |

Verify: run `python scripts/seed_pinecone.py` (against a fake adapter first), then query one fixed condition phrase and expect a match.

## 4. Deepgram — speech-to-text and TTS

**[OPE]** In the Fly dashboard, open your organization → Connectors → Add connection → Deepgram.
- **Bring your own key**: paste your Deepgram API key with `listen` and `speak` scopes.
- Access policy: grant access to Sprites whose name starts with `mm-desk` (Name Prefix). Endpoint allow-list: `https://api.deepgram.com/v1/listen` and `https://api.deepgram.com/v1/speak`.

Config values:

| Config | Where to find it |
|---|---|
| `DEEPGRAM_API_KEY` | Deepgram dashboard → API keys (entered in dashboard only) |

Verify: POST a short audio fixture to `/v1/listen` through your adapter fake and assert a transcript comes back.

## 5. Sprites — hosting — **[OPE] — create LAST**

Create the Sprites account **just before STEP 2 spikes**, after WorkOS, Box, Pinecone and Deepgram. The $1 credit lasts 7 days. Never enable always-on.

1. `sprite login` — authenticate with Fly.io (official auth page: https://docs.fly.io/sprites/sprites-1/cli/authentication.md).
2. `sprite create mm-desk` — creates the long-lived desk Sprite (official command reference: https://docs.fly.io/sprites/sprites-1/cli/commands.md).
3. `sprite url update --auth public` — make the desk URL publicly accessible so browsers can reach it.
4. `sprite info mm-desk` — record the desk URL; it becomes the WorkOS redirect base (`<desk-url>/auth/callback`).

Config values:

| Config | Where to find it |
|---|---|
| `SPRITES_API_URL` | `https://api.sprites.dev` (Sprites 1 gateway base) |
| `DESK_URL` | `sprite info mm-desk` → sprite URL |

Verify: `curl <desk-url>/health` returns `{"ok":true}` once the desk is deployed.

## 6. Connectors — grant desk access and endpoint allow-lists

For each connector created in steps 2–4, open its detail page in the Fly dashboard (organization → Connectors → click the connector):

- **Access Configuration** — set **Name Prefix** to `mm-desk` so only the desk Sprite can use it. (Or use Sprite Labels / Allow all sparingly.)
- **Endpoint allow-list** — not yet editable from the dashboard; set via the Connectors API (`GET /v1/oauth/connections`, `PUT /v1/oauth/connections/<id>`). See https://docs.fly.io/sprites/api/connectors/list-connectors.md.
  - sprites-api: `/v1/sprites` and `/v1/sprites/*`
  - deepgram: `/v1/listen` and `/v1/speak`
  - pinecone: your index host paths (`/v1/embed`, `/v1/query`)
  - box: `/upload/files/content` and `/files/*`

Inside a Sprite, discover each gateway URL with `sprite-env connectors find <provider>` (Sprites 1 gateway base: `https://api.sprites.dev/v1/gateway/<provider>/<connection_id>/<path>`). No `Authorization` header — the gateway knows which Sprite is calling.

## 7. Deploy

1. Build the desk image and push it to the mm-desk Sprite (`sprite file push` to copy files, then start the `desk.server` service).
2. `curl <desk-url>/` → landing page renders.
3. Sign in with WorkOS; create a room; two browsers reach a verdict; the room URL returns 404.

## Common errors

| Error | Fix |
|---|---|
| WorkOS `redirect_uri mismatch` | Add the exact `<desk-url>/auth/callback` and `http://localhost:8765/auth/callback` URIs in the WorkOS dashboard. |
| Box `401 unauthorized` | Re-run the Box OAuth consent flow in the dashboard; no JWT/keypair needed. |
| Pinecone index not found | Create the index in the Starter tier first; confirm host and index name. |
| Deepgram `401` | Confirm the API key has both `listen` and `speak` scopes, entered in the dashboard only. |
| `403 forbidden — connection denies all sprites by default` | Grant the connector access to Sprites with name prefix `mm-desk` in the dashboard. |
| `403 forbidden — endpoint not allowed` | Add the missing path to the connector's allowed endpoints via the Connectors API. |
| `401 unauthorized` from the gateway | The call must originate from inside a running Sprite, not your laptop. |
| Sprites credit exhausted | You created the account too early; destroy stray Sprites and ask before adding a card. |
