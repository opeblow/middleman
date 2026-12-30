# Setup - The Middleman (Sprites 1)

**Status (local-first):** Fly account creation and any real Sprites/connector calls are delayed until **Dec 30** so the $1 credit stays active during judging. Until then, build and verify everything locally using fake adapters (same interfaces as real adapters, switched by config). Do **not** mark anything that depends on a real service as verified.

## Dec 30 checklist (in order, riskiest first)

Do these on Dec 30 only. Keep Sprite usage minimal ($1 credit / 7 days). Stop and reassess on any failure.

1. **[RISKIEST] Spike: custom `sprites-api` connector (inside `mm-desk`)**
   - Goal: prove the custom connector can proxy `api.sprites.dev` for create/write/start/delete/get.
   - Run: `sprite exec -s mm-desk -- python3 /home/sprite/app/spike_sprites.py` (after copying spike).
   - Pass: POST create, PUT fs write, PUT service, DELETE, GET->404 all succeed with real output.
   - Fallback if blocked: create rooms from Ope's laptop with a small script; never put Sprites token on a Sprite.
2. **Create Fly/Sprites account (last before spikes) [OPE]**
   - `sprite login`, `sprite create mm-desk`, `sprite url update --auth public`, record desk URL.
   - Never enable always-on. Do not create extra Sprites.
3. **Configure connectors in Fly dashboard only [OPE]**
   - `sprites-api` (custom, base `https://api.sprites.dev`, allow `/v1/sprites` and `/v1/sprites/*`, name prefix `mm-desk`).
   - `deepgram` (bring-your-own-key, allow `/v1/listen` `/v1/speak`, name prefix `mm-`).
   - `pinecone` (bring-your-own-key, allow required index endpoints only, name prefix `mm-`).
   - `box` (OAuth, allow `/upload/files/content` and `/files/*`, name prefix `mm-desk`).
   - Confirm access policies/endpoint allow-lists before running spikes.
4. **Spike: sponsor connectors from inside a Sprite**
   - Run: `sprite exec -s mm-desk -- python3 /home/sprite/app/spike_sponsors.py`.
   - Pass: real Deepgram/Pinecone/Box responses through gateways (no tokens in code/env/logs).
5. **Spike: WorkOS AuthKit PKCE (local + desk callback)**
   - Run locally: `python spikes/spike_workos.py` (no client secret). Then verify desk `/auth/login` callback on real desk URL.
   - Pass: real login completes; no client secret anywhere.
6. **Deploy desk to real Sprite (minimal)**
   - Push only needed desk files; start service; verify `GET /health` and landing page.
   - Do not leave stray room Sprites running; destroy after each test.
7. **Live lifecycle test (one room max at a time)**
   - Create room -> seal A/B -> verdict -> DELETE -> GET 404 before showing destroyed.
   - Record evidence (status codes/output). Destroy any half-made room on failure.

---
## 0. Clone and install

1. `git clone` this repo, then `cd middleman`.
2. `python -m venv .venv && .venv\Scripts\Activate.ps1` (Windows) or `source .venv/bin/activate`.
3. `pip install -e ".[dev]"` â€” installs pytest, ruff, mypy and Playwright from `pyproject.toml`. Ask before installing anything else.
4. Copy `.env.example` to `.env` and fill in names only. Never paste real secrets into this file outside your local machine; never commit it.
5. Install the Sprites CLI (Sprites 1):

   **Windows (x86-64):**
   ```powershell
   Invoke-WebRequest -Uri "https://sprites-binaries.t3.storage.dev/client/v0.0.1-rc48/sprite-windows-amd64.zip" -OutFile "sprite-windows-amd64.zip"
   Expand-Archive sprite-windows-amd64.zip -DestinationPath $env:USERPROFILE\bin
   [Environment]::SetEnvironmentVariable("Path", $env:Path + ";$env:USERPROFILE\bin", "User")
   sprite upgrade
   sprite --help
   ```
   For ARM64 Windows, replace `amd64` with `arm64` in the URL above.
   Official command reference: https://docs.fly.io/sprites/sprites-1/cli/commands.md

## 1. Sponsor accounts and keys (done first)

Get these accounts and copy the IDs/keys into your private env. None of them are Sprites connectors yet â€” they're just credentials you'll paste into the Fly dashboard connectors in step 4.

### WorkOS (staging) â€” sign-in
**[OPE]** Create a WorkOS staging app at https://dashboard.workos.com.
- Create an AuthKit configuration. No client secret (PKCE).
- Redirect URIs: `<mm-desk-sprite-url>/auth/callback` (learned after step 3 creates mm-desk) and `http://localhost:8765/auth/callback` (for the spike).
- Keep only the **Client ID** and **AuthKit URL**; WorkOS is not a Sprites connector here â€” no access policy or allow-list in the Fly dashboard.

| Config | Where to find it |
|---|---|
| `WORKOS_CLIENT_ID` | WorkOS dashboard â†’ AuthKit â†’ Configuration â†’ Client ID |
| `WORKOS_AUTHKIT_URL` | WorkOS dashboard â†’ AuthKit â†’ Configuration â†’ AuthKit URL |

Verify: after step 3, the real mm-desk `/auth/login` flow; locally via the spike in step 6.

### Deepgram â€” speech-to-text and TTS
**[OPE]** Create a Deepgram project at https://dashboard.deepgram.com.
- Create an API key with `listen` and `speak` scopes.

| Config | Where to find it |
|---|---|
| `DEEPGRAM_API_KEY` | Deepgram dashboard â†’ API keys (paste into Fly dashboard only, step 4) |

### Pinecone Starter â€” condition suggestions
**[OPE]** Create a Pinecone Starter index at https://console.pinecone.io.
- Free starter index. Model: `llama-text-embed-v2` (hosted inference â€” confirm the exact embed path in Pinecone console; not yet confirmed against Pinecone docs).
- Name the index `middleman-conditions`.

| Config | Where to find it |
|---|---|
| `PINECONE_API_KEY` | Pinecone console â†’ API keys (paste into Fly dashboard only, step 4) |
| `PINECONE_INDEX_HOST` | Pinecone console â†’ index â†’ Endpoint |
| `PINECONE_INDEX_NAME` | `middleman-conditions` |

### Box â€” receipt storage
**[OPE]** Create a Box folder for receipts. Note the folder ID.

| Config | Where to find it |
|---|---|
| `BOX_RECEIPTS_FOLDER_ID` | Box: open the receipts folder, the ID is in the URL |

## 2. Sprites account â€” **[OPE] â€” create LAST**

Create the Sprites account just before the spikes, after WorkOS, Deepgram, Pinecone and Box. The $1 credit lasts 7 days. Never enable always-on.

1. `sprite login` â€” authenticate with Fly.io (official: https://docs.fly.io/sprites/sprites-1/cli/authentication.md).
2. `sprite create mm-desk` â€” creates the long-lived desk Sprite (official: https://docs.fly.io/sprites/sprites-1/cli/commands.md).
3. `sprite url update --auth public` â€” make the desk URL publicly accessible.
4. `sprite info mm-desk` â€” record the desk URL; it becomes the WorkOS redirect base (`<desk-url>/auth/callback`).

| Config | Where to find it |
|---|---|
| `SPRITES_API_URL` | `https://api.sprites.dev` (Sprites 1 gateway base) |
| `DESK_URL` | `sprite info mm-desk` â†’ sprite URL |

Verify: `curl <desk-url>/health` returns `{"ok":true}` once the desk is deployed.

## 3. Connectors in the Fly dashboard

Open your organization â†’ Connectors â†’ Add connection for each provider. Enter credentials in the dashboard only. Then set access policies on each connector's detail page.

### sprites-api (custom API connector)
**[OPE]** Add connection â†’ **Custom API**.
- **name:** `sprites-api`
- **base_api_url:** `https://api.sprites.dev`
- **access_token:** your Sprites API token (from your Fly org; pasted in the dashboard only â€” never in code or env)
- **auth_method:** `header` (default), **auth_header_prefix:** `Bearer`
- **test_url:** `https://api.sprites.dev/v1/sprites` (verify before saving)
- **Access policy:** Name Prefix `mm-desk` (desk only). Allowed endpoints: `/v1/sprites` and `/v1/sprites/*` (set via the Connectors API: `PUT /v1/oauth/connections/<id>`, official: https://docs.fly.io/sprites/api/connectors/list-connectors.md).

### deepgram (bring-your-own-key)
**[OPE]** Add connection â†’ **Deepgram**, paste `DEEPGRAM_API_KEY`.
- **Access policy:** Name Prefix `mm-` (room Sprites need Deepgram too). Allowed endpoints: `/v1/listen` and `/v1/speak`.

### pinecone (bring-your-own-key)
**[OPE]** Add connection â†’ **Pinecone**, paste `PINECONE_API_KEY`.
- **Access policy:** Name Prefix `mm-` (room Sprites need Pinecone too). Allowed endpoints: your index host paths (`/v1/embed`, `/v1/query` â€” confirm exact Pinecone hosted-inference paths in Pinecone console).

### box (OAuth connector)
**[OPE]** Add connection â†’ **Box** (OAuth flow: consent screen in a new tab; approve; Sprites stores the token encrypted). No JWT, no keypair, no custom app unless the detail page requires one.
- **Access policy:** Name Prefix `mm-desk` (desk only). Allowed endpoints: `/upload/files/content` and `/files/*`.

Box does not forward deletion or sharing changes, so the desk streams receipts itself.

## 4. Run the spikes (gate: all green)

Copy the spike scripts into mm-desk and run them there (no tokens anywhere):

```powershell
# Copy spikes into mm-desk
sprite file push -s mm-desk spikes/spike_sprites.py spikes/spike_sponsors.py /home/sprite/app/
sprite file push -s mm-desk spikes/spike_workos.py /home/sprite/app/

# spike_sprites.py and spike_sponsors.py run INSIDE mm-desk:
sprite exec -s mm-desk -- python3 /home/sprite/app/spike_sprites.py
sprite exec -s mm-desk -- python3 /home/sprite/app/spike_sponsors.py

# spike_workos.py runs LOCALLY (real PKCE login + code exchange, no client secret):
set WORKOS_CLIENT_ID=...
set WORKOS_AUTHKIT_URL=...
python spikes/spike_workos.py
```

`spike_sprites.py` and `spike_sponsors.py` discover gateways with `curl https://api.sprites.dev/v1/gateway/list` inside the Sprite â€” no Sprites/Deepgram/Pinecone/Box tokens in the scripts or environment. `spike_workos.py` opens the WorkOS authorization URL in your browser, catches the redirect on `localhost:8765`, then exchanges the code + `code_verifier` for tokens with no client secret.

Report real output. If any spike fails, propose a fallback and ask before proceeding.

## 5. Deploy (unverified)

After `sprite login`, set `MM_SECRET`, `WORKOS_CLIENT_ID`, and `WORKOS_AUTHKIT_URL`, then run `python scripts/deploy_desk.py` (or `python scripts/tasks.py deploy`). The helper asks for confirmation, creates `mm-desk`, uploads `src/` including templates and static assets, marks the URL public, reads its URL with the CLI, and starts the desk service. The desk resolves its Sprites, Deepgram, Pinecone, and Box gateway URLs inside the Sprite with `sprite-env connectors find`.

**UNVERIFIED:** this deployment helper has only been tested with a recording fake. Do not treat it as a verified Sprites API path until the API spike is run and the resulting desk is checked in a browser.

After a verified deployment: `curl <desk-url>/` â†’ landing page renders; sign in with WorkOS; create a room; two browsers reach a verdict; the room URL returns 404.

## Common errors

| Error | Fix |
|---|---|
| WorkOS `redirect_uri mismatch` | Add `<desk-url>/auth/callback` and `http://localhost:8765/auth/callback` in WorkOS dashboard. |
| Box `401 unauthorized` | Re-run Box OAuth consent in dashboard; no JWT/keypair needed. |
| Pinecone index not found | Create the index in Starter tier first; confirm host and index name. |
| Deepgram `401` | Confirm API key has `listen`+`speak` scopes, entered in dashboard only. |
| `403 forbidden â€” connection denies all sprites by default` | Grant connector access to name prefix `mm-desk` (or `mm-` for Deepgram/Pinecone) in dashboard. |
| `403 forbidden â€” endpoint not allowed` | Add missing path to connector's allowed endpoints via Connectors API. |
| `401 unauthorized` from the gateway | Call must originate from inside a running Sprite, not your laptop. |
| Sprites credit exhausted | You created the account too early; destroy stray Sprites and ask before adding a card. |

