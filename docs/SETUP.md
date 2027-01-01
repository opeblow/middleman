# Setup - The Middleman (Sprites 1)

**Status (local-first):** Fly account creation and any real Sprites/connector calls are delayed until **Dec 30** so the $1 credit stays active during judging. Until then, build and verify everything locally using fake adapters (same interfaces as real adapters, switched by config). Do **not** mark anything that depends on a real service as verified.

## Dec 30 checklist (in order, riskiest first)

Do these on Dec 30 only. Keep Sprite usage minimal ($1 credit / 7 days). Stop and reassess on any failure.

1. **Direct Sprites API access from `mm-desk`**
   - Mint a token restricted to the `mm-` Sprite name prefix and a 30-day expiry.
   - `deploy_desk.py` collects it with hidden input and stores it only at `/home/sprite/.mm/sprites_token` on `mm-desk`, mode `600`.
   - The real direct API path remains unverified until the lifecycle spike passes.
2. **Create Fly/Sprites account (last before spikes) [OPE]**
   - Mint a Sprites API token restricted to the `mm-` name prefix with 30-day expiry.
   - Run `python scripts/deploy_desk.py` to create `mm-desk` through the Sprites HTTP API, upload the app and token file, start the service, and record the desk URL.
   - Never enable always-on. Do not create extra Sprites.
3. **Configure connectors in Fly dashboard only [OPE]**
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
3. `pip install -e ".[dev]"` — installs pytest, ruff, mypy and Playwright from `pyproject.toml`. Ask before installing anything else.
4. Copy `.env.example` to `.env` and fill in names only. Never paste real secrets into this file outside your local machine; never commit it.
5. No Sprites CLI install or login is needed: `scripts/deploy_desk.py` uses only the Sprites HTTP API from Python's standard library and works on Windows PowerShell.

## 1. Sponsor accounts and keys (done first)

Get these accounts and copy the IDs/keys into your private env. None of them are Sprites connectors yet — they're just credentials you'll paste into the Fly dashboard connectors in step 4.

### WorkOS (staging) — sign-in
**[OPE]** Create a WorkOS staging app at https://dashboard.workos.com.
- Create an AuthKit configuration. No client secret (PKCE).
- Redirect URIs: `<mm-desk-sprite-url>/auth/callback` (learned after step 3 creates mm-desk) and `http://localhost:8765/auth/callback` (for the spike).
- Keep only the **Client ID**; `WORKOS_AUTHKIT_URL` defaults to `https://api.workos.com`. WorkOS is not a Sprites connector here — no access policy or allow-list in the Fly dashboard.

| Config | Where to find it |
|---|---|
| `WORKOS_CLIENT_ID` | WorkOS dashboard → AuthKit → Configuration → Client ID |
| `WORKOS_AUTHKIT_URL` | `https://api.workos.com` (default; no override needed) |

Verify: after step 3, the real mm-desk `/auth/login` flow; locally via the spike in step 6.

### Deepgram — speech-to-text and TTS
**[OPE]** Create a Deepgram project at https://dashboard.deepgram.com.
- Create an API key with `listen` and `speak` scopes.

| Config | Where to find it |
|---|---|
| `DEEPGRAM_API_KEY` | Deepgram dashboard → API keys (paste into Fly dashboard only, step 4) |

### Pinecone Starter — condition suggestions
**[OPE]** Create a Pinecone Starter index at https://console.pinecone.io.
- Legacy integrated index with hosted inference (`llama-text-embed-v2`), matching the `text` record field (`PINECONE_TEXT_FIELD` default).
- Name the index `middleman-conditions`.

| Config | Where to find it |
|---|---|
| `PINECONE_API_KEY` | Pinecone console → API keys (paste into Fly dashboard only, step 4) |
| `PINECONE_INDEX_HOST` | Pinecone console → index → Endpoint |
| `PINECONE_INDEX_NAME` | `middleman-conditions` |

### Box — receipt storage
**[OPE]** Create a Box folder for receipts. Note the folder ID.

| Config | Where to find it |
|---|---|
| `BOX_RECEIPTS_FOLDER_ID` | Box: open the receipts folder, the ID is in the URL (defaults to `0` for root folder if unset) |

## 2. Sprites account — **[OPE] — create LAST**

Create the Sprites account just before the spikes, after WorkOS, Deepgram, Pinecone and Box. The $1 credit lasts 7 days. Never enable always-on.

1. Mint a restricted Sprites API token (`mm-` prefix, 30-day expiry). No Sprites CLI login is required.
2. Run `python scripts/deploy_desk.py` — it creates `mm-desk` through the Sprites HTTP API, makes the URL public, uploads the app and token file, starts the service, and prints the desk URL and WorkOS callback URI (`<desk-url>/auth/callback`).

| Config | Where to find it |
|---|---|
| `DESK_URL` | `sprite info mm-desk` → sprite URL |

Verify: `curl <desk-url>/health` returns `{"ok":true}` once the desk is deployed.

## 3. Connectors in the Fly dashboard

Open your organization → Connectors → Add connection for each provider. Enter credentials in the dashboard only. Then set access policies on each connector's detail page.

### Sprites API token (not a connector)

Create a Sprites API token with the `mm-` name-prefix restriction and a 30-day expiry. `scripts/deploy_desk.py` reads it with `getpass` and writes it to `/home/sprite/.mm/sprites_token` on `mm-desk` with mode `600`. The token is never written to a local file and is not passed in service environment. It must never be copied to a room Sprite, log, git, or application response. The scope and expiry are configured when the token is issued; the application cannot verify them.

### deepgram (bring-your-own-key)
**[OPE]** Add connection → **Deepgram**, paste `DEEPGRAM_API_KEY`.
- **Access policy:** Name Prefix `mm-` (room Sprites need Deepgram too). Allowed endpoints: `/v1/listen` and `/v1/speak`.

### pinecone (bring-your-own-key)
**[OPE]** Add connection → **Pinecone**, paste `PINECONE_API_KEY`.
- **Access policy:** Name Prefix `mm-` (room Sprites need Pinecone too). Allowed endpoints: `/indexes/middleman-conditions/records/namespaces/*/upsert` and `/indexes/middleman-conditions/records/namespaces/*/search`, with header `X-Pinecone-Api-Version: 2026-10`.

### box (OAuth connector)
**[OPE]** Add connection → **Box** (OAuth flow: consent screen in a new tab; approve; Sprites stores the token encrypted). No JWT, no keypair, no custom app unless the detail page requires one.
- **Access policy:** Name Prefix `mm-desk` (desk only). Allowed endpoints: `/upload/files/content` and `/files/*`.

Box does not forward deletion or sharing changes, so the desk streams receipts itself.

## 4. Run the spikes (gate: all green)

Copy the spike scripts into mm-desk and run them there. The direct Sprites token remains only in the desk token file; sponsor credentials remain in connectors:

```powershell
# Copy spikes into mm-desk
sprite file push -s mm-desk spikes/spike_sprites.py spikes/spike_sponsors.py /home/sprite/app/
sprite file push -s mm-desk spikes/spike_workos.py /home/sprite/app/

# spike_sprites.py and spike_sponsors.py run INSIDE mm-desk:
sprite exec -s mm-desk -- python3 /home/sprite/app/spike_sprites.py
sprite exec -s mm-desk -- python3 /home/sprite/app/spike_sponsors.py

# spike_workos.py runs LOCALLY (real PKCE login + code exchange, no client secret):
set WORKOS_CLIENT_ID=...
rem WORKOS_AUTHKIT_URL defaults to https://api.workos.com
python spikes/spike_workos.py
```

`spike_sprites.py` calls the direct Sprites API adapter, which reads the token file. `spike_sponsors.py` discovers only Deepgram, Pinecone, and Box connector gateways inside the Sprite. `spike_workos.py` opens the WorkOS authorization URL in your browser, catches the redirect on `localhost:8765`, then exchanges the code + `code_verifier` for tokens with no client secret.

Report real output. If any spike fails, propose a fallback and ask before proceeding.

## 5. Deploy (unverified)

Run `python scripts/deploy_desk.py` (or `python scripts/tasks.py deploy`). It asks for the restricted Sprites token with hidden input and `WORKOS_CLIENT_ID` with `input()`, uses `MM_SECRET` from the environment or generates one with `secrets.token_hex(32)`, defaults `WORKOS_AUTHKIT_URL` to `https://api.workos.com`, and asks for confirmation before calling the API. It creates `mm-desk` through `https://api.sprites.dev`, uploads every file under `src/middleman`, uploads the token file with mode `0600`, starts the desk service, polls `/health`, and prints the WorkOS callback URL. The desk resolves only Deepgram, Pinecone, and Box gateways inside the Sprite (with an API gateway-list fallback). No Sprites CLI or Fly CLI is used.

**UNVERIFIED:** this deployment helper has only been tested with fake HTTP.

After a verified deployment: `curl <desk-url>/` → landing page renders; sign in with WorkOS; create a room; two browsers reach a verdict; the room URL returns 404.

## Common errors

| Error | Fix |
|---|---|
| WorkOS `redirect_uri mismatch` | Add `<desk-url>/auth/callback` and `http://localhost:8765/auth/callback` in WorkOS dashboard. |
| Box `401 unauthorized` | Re-run Box OAuth consent in dashboard; no JWT/keypair needed. |
| Pinecone index not found | Create the index in Starter tier first; confirm host and index name. |
| Deepgram `401` | Confirm API key has `listen`+`speak` scopes, entered in dashboard only. |
| `403 forbidden — connection denies all sprites by default` | Grant connector access to name prefix `mm-desk` (or `mm-` for Deepgram/Pinecone) in dashboard. |
| `403 forbidden — endpoint not allowed` | Add missing path to connector's allowed endpoints via Connectors API. |
| `401 unauthorized` from the gateway | Call must originate from inside a running Sprite, not your laptop. |
| Sprites credit exhausted | You created the account too early; destroy stray Sprites and ask before adding a card. |

