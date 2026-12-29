<p align="center">
  <img src="assets/middleman-logo.svg" alt="The Middleman" width="360">
</p>
<p align="center">
  <img src="assets/favicon.svg" alt="The Middleman favicon" width="48">
</p>

<h1 align="center">The Middleman</h1>
<p align="center"><em>A computer that is born to hear two secrets, answer one question, and be destroyed.</em></p>

<p align="center">
  <img src="https://img.shields.io/badge/Fly.io-Hack--mas%202026-0C0D10" alt="Fly.io Hack-mas 2026">
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&amp;logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/runtime-stdlib%20only-0C0D10" alt="Python standard library only">
  <img src="https://img.shields.io/badge/tests-69%20passing-0B6B3A" alt="69 tests passing">
  <img src="https://img.shields.io/badge/ruff-clean-0B6B3A" alt="Ruff clean">
  <img src="https://img.shields.io/badge/license-MIT-000000" alt="MIT License">
  <img src="https://img.shields.io/badge/cost-%240%20spent-0B6B3A" alt="Zero dollars spent">
  <img src="https://img.shields.io/badge/secrets-0%20in%20repo-0B6B3A" alt="No secrets in repository">
</p>

---

## Contents

*This README is written like the front matter of a mathematics textbook: chapters, numbered sections and numbered sub-sections. Every section points to the evidence that backs it.*

**Chapter I — The Premise**
- [1. The Question](#1-the-question)
  - [1.1 Why a number is a dangerous gift](#11-why-a-number-is-a-dangerous-gift)
  - [1.2 What the hackathon asked for](#12-what-the-hackathon-asked-for)
  - [1.3 The one-sentence answer](#13-the-one-sentence-answer)
  - [1.4 The four modes](#14-the-four-modes)
  - [1.5 Explicit non-goals](#15-explicit-non-goals)

**Chapter II — The Selling Point**
- [2. Why this is worth watching](#2-why-this-is-worth-watching)
  - [2.1 One bit of information, nothing else](#21-one-bit-of-information-nothing-else)
  - [2.2 The witness cannot keep the secret](#22-the-witness-cannot-keep-the-secret)
  - [2.3 Five sponsors, one argument, $0 spent](#23-five-sponsors-one-argument-0-spent)
  - [2.4 A premium studio visual system](#24-a-premium-studio-visual-system)

**Chapter III — The Screens**
- [3. The four designed screens](#3-the-four-designed-screens)
  - [3.1 Landing — "Two secrets in. One answer out."](#31-landing-two-secrets-in-one-answer-out)
  - [3.2 Enter — "Say your number."](#32-enter-say-your-number)
  - [3.3 Verdict — "You overlap."](#33-verdict-you-overlap)
  - [3.4 Destroy — "Now the computer goes."](#34-destroy-now-the-computer-goes)
  - [3.5 Supporting screens in the same system](#35-supporting-screens-in-the-same-system)
  - [3.6 Design tokens and exact geometry](#36-design-tokens-and-exact-geometry)

**Chapter IV — How We Solved It**
- [4. Mechanism](#4-mechanism)
  - [4.1 The two-Sprite split](#41-the-two-sprite-split)
  - [4.2 The seven-step happy path](#42-the-seven-step-happy-path)
  - [4.3 Trust boundaries and signed tickets](#43-trust-boundaries-and-signed-tickets)
  - [4.4 Pure deterministic rules](#44-pure-deterministic-rules)
  - [4.5 Destroy only on a real 404](#45-destroy-only-on-a-real-404)
  - [4.6 State machine, capacity and expiry](#46-state-machine-capacity-and-expiry)
  - [4.7 Architecture diagram](#47-architecture-diagram)
  - [4.8 Data model](#48-data-model)

**Chapter V — Why These Sponsors**
- [5. Sponsor selection](#5-sponsor-selection)
  - [5.1 Choosing the stack, not collecting logos](#51-choosing-the-stack-not-collecting-logos)
  - [5.2 Fly.io Sprites — the disposable witness](#52-flyio-sprites-the-disposable-witness)
  - [5.3 WorkOS AuthKit — two distinct humans](#53-workos-authkit-two-distinct-humans)
  - [5.4 Deepgram — speech without a form](#54-deepgram-speech-without-a-form)
  - [5.5 Pinecone Starter — messy words, fixed vocabulary](#55-pinecone-starter-messy-words-fixed-vocabulary)
  - [5.6 Box — a receipt with no numbers](#56-box-a-receipt-with-no-numbers)
  - [5.7 Connector map and endpoint allow-lists](#57-connector-map-and-endpoint-allow-lists)
  - [5.8 Failure handling across sponsors](#58-failure-handling-across-sponsors)
  - [5.9 Official documentation read per sponsor](#59-official-documentation-read-per-sponsor)

**Chapter VI — The Repository**
- [6. File structure](#6-file-structure)
  - [6.1 Complete tree](#61-complete-tree)
  - [6.2 Dependency direction rules](#62-dependency-direction-rules)
  - [6.3 Runtime and dev tools](#63-runtime-and-dev-tools)

**Chapter VII — Evidence and Verification**
- [7. Proof, not claims](#7-proof-not-claims)
  - [7.1 Test suite breakdown](#71-test-suite-breakdown)
  - [7.2 Exact command output](#72-exact-command-output)
  - [7.3 The secrecy test](#73-the-secrecy-test)
  - [7.4 Limits and caps proven by tests](#74-limits-and-caps-proven-by-tests)
  - [7.5 Lint, formatting and typecheck status](#75-lint-formatting-and-typecheck-status)
  - [7.6 Honest status of live verification](#76-honest-status-of-live-verification)
  - [7.7 Repository metrics](#77-repository-metrics)

**Chapter VIII — Run It Yourself**
- [8. Running and deploying](#8-running-and-deploying)
  - [8.1 Local mode (default, no cloud calls)](#81-local-mode-default-no-cloud-calls)
  - [8.2 Commands](#82-commands)
  - [8.3 Live deployment](#83-live-deployment)
  - [8.4 Environment variables](#84-environment-variables)

**Chapter IX — Documents and Community**
- [9. Around the project](#9-around-the-project)
  - [9.1 Document index](#91-document-index)
  - [9.2 Contributing, conduct, privacy, license](#92-contributing-conduct-privacy-license)
  - [9.3 Honest limits](#93-honest-limits)

**Chapter X — Appendix**
- [10. Appendix](#10-appendix)
  - [10.1 Glossary](#101-glossary)
  - [10.2 External references](#102-external-references)

---

## 1. The Question

### 1.1 Why a number is a dangerous gift

Ask someone "what is your minimum acceptable rent?", "what will you actually pay for this?", or "what salary do you have in mind?" and the conversation changes shape. Whoever says a number first has handed the other side an anchor. Nobody wants to be the first to blink, so people hedge, inflate, lowball, ghost, or negotiate against a number they never meant to say out loud.

Even when both people are honest, a trusted go-between is usually *another human* — a broker, a recruiter, a friend — who ends up knowing both secrets. The middleman learns more than the deal.

**The real problem is not arithmetic. It is that the witness is untrustworthy or expensive, and the first number leaks leverage.**

### 1.2 What the hackathon asked for

Fly.io Hack-mas 2026 (built 26 December 2026 – 1 January 2027) asks for an entry that runs on **Fly.io Sprites** and uses at least one Sprites connector, with a code link, a demo and a short submission before midnight PST on Friday 1 January 2027, plus a post tagging `@flydotio`. The budget constraint for this entry is explicit and unforgiving: **spend nothing** ($0). See [docs/PRD.md §2](docs/PRD.md).

### 1.3 The one-sentence answer

> **A computer that is born to hear two secrets, answer one question, and be destroyed.**

Two people each tell a disposable computer their private limit. It tells them only whether the limits overlap. Then the computer is deleted, and its URL returns `404`. The witness cannot keep the secret because the witness no longer exists.

### 1.4 The four modes

| Mode | Party A's private limit | Party B's private limit | One-bit outcome |
|---|---|---|---|
| **Rent** | Tenant: most I will pay | Landlord: least I will accept | `overlap` / `no_overlap` |
| **Price** | Buyer: most I will pay | Seller: least I will accept | `overlap` / `no_overlap` |
| **Salary** | Employer: most I will pay | Candidate: least I will accept | `overlap` / `no_overlap` |
| **Mistletoe** | "Do you like them?" yes/no | Same | `mutual` / `not_this_time` |

Money modes reduce to one deterministic inequality: `payer_max >= receiver_min`, plus conflict detection on chosen conditions. Mistletoe is the ugly-sweater mode: mutual yes/no, deliberately tacky red/green/cream styling on its own pages only.

### 1.5 Explicit non-goals

No chat, no counter-offers, no payments, no more than two parties, no native apps, no LLM. Matching is deterministic code in `src/middleman/domain/`, not a model. There is no fake data and no hardcoded verdict in the product.

---

## 2. Why this is worth watching

### 2.1 One bit of information, nothing else

The verdict callback carries `{"room", "outcome"}` and an HMAC signature. No amount, no condition, no reason, no "almost". The Box receipt holds the room id, mode, outcome and timestamps — and nothing that could reconstruct either side's number. This is the product's central promise and it is enforced in code and tested in [§7.3](#73-the-secrecy-test).

### 2.2 The witness cannot keep the secret

A room Sprite (`mm-room-<id>`) is created for one question, holds one sealed limit per role in `state.json`, decides the outcome, and is deleted by the desk through the Sprites API. The desk shows "destroyed" **only** after `GET /v1/sprites/{name}` returns `404`. The room itself has no Sprites access and can never destroy itself.

### 2.3 Five sponsors, one argument, $0 spent

Every sponsor is used for a specific reason, on a free allowance, with credentials only in the Fly dashboard — never in code, env on a Sprite, logs or git:

- **Fly.io Sprites** — disposable compute + connector gateway.
- **WorkOS AuthKit** — two distinct, passwordless identities (PKCE, no client secret).
- **Deepgram** — speak your limit; verdict read aloud.
- **Pinecone Starter** — map spoken clauses to a fixed condition vocabulary, storing no user text.
- **Box** — a durable, number-free receipt after the room is gone.

### 2.4 A premium studio visual system

The approved design kit is a white studio (`#F6F7F9`), tight black Inter Display headline with the last line in grey, black pill buttons, hairline dividers, and one glossy rendered 3D object per screen (silver envelope + gold "M" seal, chrome microphone, interlocked silver/gold rings, exploding chrome cube). The web app uses the kit's exact HTML/CSS values and its `.webp` loops / `.png` reduced-motion stills — nothing was redrawn in CSS or SVG.

---

## 3. The four designed screens

Every screen is shown twice below: first the **product still** shipped in `src/middleman/web/static/assets/` (reduced-motion PNG; the animated 3-second 36-frame `.webp` loop sits beside it), then the **full-page approved composition** from `design-kit/reference-screens/`, which shows the complete page — nav, 3D object, kicker, three-line headline, button, body copy and footer columns — in one 1440×900 frame. Design source lives in `design-kit/`.

### 3.1 Landing: Two secrets in, one answer out

![Landing still](src/middleman/web/static/assets/hero.png)

*Product still · Kicker: "A private go-between for two people". Asset: silver envelope with a gold `M` seal.*

![Landing full-page composition](design-kit/reference-screens/hero.png)

*Full-page landing composition (`design-kit/reference-screens/hero.png`).*

- **What you see:** nav logo `MIDDLE` + ink-box `MAN`, links ("How it works", "Privacy", "Mistletoe mode"), an ink pill "Start a secret", three-line 82px headline with line 3 in `--muted`, supporting copy, and a three-column footer strip (`Your limit: Sealed · Their limit: Sealed · Built on: Fly.io Sprites`).
- **Selling point:** states the whole product in three lines before you sign in. No forms, no pricing table, no explanation required to understand the twist.
- **Exact match:** `src/middleman/web/templates/hero.html` matches `design-kit/reference-html/hero.html` — 1440×900 canvas, `#F6F7F9` background, `#0C0D10` text, `box-sizing: border-box`, no page scroll.

### 3.2 Enter: Say your number

![Enter still](src/middleman/web/static/assets/speak.png)

*Product still · Kicker: "Step 1 of 3". Asset: upright chrome capsule with three expanding silver/gold/silver rings.*

![Enter full-page composition](design-kit/reference-screens/speak.png)

*Full-page enter/speak composition (`design-kit/reference-screens/speak.png`).*

- **What you see:** "Hold to speak", an input to type instead, "Check what was heard", the editable amount in naira, up to 5 condition chips with Need/Refuse switches, and "Seal it". Footer: `Heard: the live transcript · Visible to: You · Sign-in: WorkOS`.
- **Selling point:** *confirmation before commitment*. Speech and typing both land on a number you can see and edit; nothing is sealed until "Seal it". Sealing twice returns `409`.
- **Why it feels safe:** the copy says "Only the middle hears it" and it is literally true — limits are posted to the room URL, never to the desk.

### 3.3 Verdict: You overlap

![Verdict still](src/middleman/web/static/assets/verdict.png)

*Product still · Kicker: "The verdict". Asset: two interlocked rings, silver and gold, with a small chrome ball.*

![Verdict full-page composition](design-kit/reference-screens/verdict.png)

*Full-page verdict composition (`design-kit/reference-screens/verdict.png`).*

- **What you see:** one plain outcome, "Save receipt to Box", an optional read-aloud of the verdict, and `Result · Limits revealed: None · Receipt: Box`.
- **Selling point:** the answer without the embarrassment. Neither side learns the other's number, only whether a deal is possible. The receipt (Box) is shareable precisely because it contains no numbers.

### 3.4 Destroy: Now the computer goes

![Destroy still](src/middleman/web/static/assets/gone.png)

*Product still · Kicker: "Self-destruct". Asset: 3×3×3 cube of white/silver/chrome blocks with one gold block, bursting and reassembling.*

![Destroy full-page composition](design-kit/reference-screens/gone.png)

*Full-page destroy/gone composition (`design-kit/reference-screens/gone.png`).*

- **What you see:** "The secret is told. Now the computer goes." Footer: `Sprite: live status · Questions asked: 1 · Next one: A fresh computer`.
- **Selling point:** the payoff of the whole architecture made visible. The page never claims "destroyed" until the desk's `GET` on the Sprite returns `404` — the UI is honest about the lifecycle.

### 3.5 Supporting screens in the same system

The design kit renders four full-page compositions above; the five screens below reuse the same tokens, typography and 3D assets and are specified in [docs/PRD.md §8.6](docs/PRD.md). No separate full-page PNG exists for them in `design-kit/reference-screens/`, so they are described rather than pictured.

| Screen | Headline | Behaviour | Selling point |
|---|---|---|---|
| **Create** | "What are we / settling? /" | Four outlined rows (Rent, Price, Salary, Mistletoe) then two role pills; asset: hero | Picks mode and who you are in two taps before any secret is asked for |
| **Making your computer** | "Making your / computer." | Kicker "Step 0"; real create/copy/start stages polled on `/health` (≤60 s); asset: gone, reading as assembling | Makes the disposable machine feel real instead of a spinner |
| **Waiting** | "Sealed. / Now send / them the link." | 128-bit invite link, copy-link pill, hashed and single-use in desk SQLite | B enters on a link, not an account lookup; A's number is already sealed |
| **No overlap** | "No overlap. / Nothing else / to report." | `verdict.png` still in greyscale; no reason given | A clean "no deal" without revealing who was too high or too low |
| **Errors** | One plain sentence | One button, no 3D | Failure stays legible and never leaks internal state |

Responsive rules: below 900px single column, order nav → object → kicker → headline → button → text → footer, no horizontal scroll at 360px, 2px ink focus ring, buttons ≥44px, `prefers-reduced-motion` shows the PNG stills, verdict announced with `aria-live="polite"` and never colour-only.

### 3.6 Design tokens and exact geometry

```
--bg #F6F7F9   --ink #0C0D10   --body #4D5158   --muted #8C9097
--kicker #6C7078   --line #DCDEE3   --button-text #FFFFFF
```

Inter Display 900 for the logo and Inter Display SemiBold for headlines; Inter for everything else, self-hosted. Forbidden: gradients, glassmorphism, glow, emoji, coloured icon card grids, dark mode, purple/blue accents, button drop shadows. Gold and silver appear only inside the 3D renders.

---

## 4. Mechanism

### 4.1 The two-Sprite split

The desk must outlive every secret. The room must not. **That split is the product.**

| | `mm-desk` (long-lived) | `mm-room-<id>` (disposable) |
|---|---|---|
| Lifetime | Whole event | One question, then `DELETE` |
| Storage | SQLite metadata only | `state.json` (one limit per role) |
| Sees limits? | **Never** | Yes, by design |
| Connectors | `sprites-api`, `box`, `deepgram` (TTS) | `deepgram` (STT), `pinecone` |
| Destruction | Sends `DELETE`, verifies `404` | Cannot destroy itself; no Sprites access |

Free-tier capacity: 3 Sprites = 1 desk + **at most 2 rooms**. When both are busy the desk answers `429` "Both rooms are busy. Try again soon." — no background queue.

### 4.2 The seven-step happy path

1. **Sign in** with WorkOS AuthKit (PKCE, no client secret); desk sets an HttpOnly, Secure, SameSite=Lax session cookie.
2. **Create**: `POST /api/rooms {mode, role}` → desk calls `sprites-api` `POST /v1/sprites`, writes only the minimal room file bundle, starts the `room` service with a random per-room `ROOM_KEY`, and records metadata in SQLite.
3. **Enter A**: desk issues a 15-minute HMAC ticket; browser goes directly to the room URL and calls `POST /api/hear` (≤5 calls, ≤2 MB) then `POST /api/seal`. One seal per role (`409` on repeats).
4. **Invite B**: desk generated a 128-bit invite at creation, stored **hashed**, single-use; B must be a different WorkOS user than A.
5. **Enter B**: same hearing and sealing flow on the same room Sprite.
6. **Decide + destroy**: room runs pure `domain.rules`, sends `POST /api/verdict {room, outcome}` signed with `X-Signature: HMAC_SHA256(body, ROOM_KEY)` (retried 3×, idempotent). Desk calls `DELETE /v1/sprites/{name}`, then `GET` and requires `404`; only then does it mark `destroyed_at` and delete `ROOM_KEY` from SQLite.
7. **Receipt**: Box holds only room id, mode, outcome and timestamps; desk streams it back to the two parties.

### 4.3 Trust boundaries and signed tickets

| Boundary | Mechanism | Protected |
|---|---|---|
| Browser ↔ Desk | HttpOnly Secure SameSite=Lax session cookie + CSRF on POST | session, room creation |
| Browser ↔ Room | Ticket `base64url(json{room,role,user,exp,nonce}) . HMAC_SHA256(ROOM_KEY)`, 15 min, single use | entry, hear, seal |
| Room ↔ Desk | `POST /api/verdict` with `X-Signature: HMAC_SHA256(body, ROOM_KEY)`, unknown fields rejected | outcome integrity |
| Desk ↔ Services | Adapters, allow-listed endpoints, no API keys on Sprites | service credentials |

All comparisons use `hmac.compare_digest`. Every user-supplied string is HTML-escaped.

### 4.4 Pure deterministic rules

`src/middleman/domain/` imports nothing from `adapters/`, `desk/` or `room/`:

```text
src/middleman/domain/
├── amounts.py      # integer naira, 1 .. 10**12, no floats; 850000, 850,000,
│                   # ₦850k, 850 thousand, 1.2 million, number words;
│                   # ambiguous → ask user to type
├── conditions.py   # fixed catalogue per mode (~20 terms with id/label/phrases),
│                   # stance need|refuse
└── rules.py        # overlap  = payer_max >= receiver_min
                    # conflict = any term one side needs and the other refuses
                    # outcome  = "overlap" if overlap and not conflict
                    #            else "no_overlap"
                    # mistletoe = "mutual" if both yes else "not_this_time"
```

The result never says *why* a pair failed. Ties overlap (`payer_max == receiver_min`).

### 4.5 Destroy only on a real 404

A room never destroys itself. No Sprites credentials exist on a room Sprite. The desk sends `DELETE /v1/sprites/{name}` (expect `204`), then `GET /v1/sprites/{name}` (expect `404`). A failed destroy moves to `destroy_failed`, is retried on every desk sweep, and **never** renders "destroyed". This rule is recorded in [docs/decisions/0001-layout-and-lifecycle-corrections.md](docs/decisions/0001-layout-and-lifecycle-corrections.md).

### 4.6 State machine, capacity and expiry

```
creating → waiting_a → waiting_b → deciding → destroying → done
   │           │           │
   └─→ failed  └─→ expired └─→ expired (then destroy)

destroying → destroy_failed (retry on every desk sweep; never show "destroyed")
```

A sweep runs on every desk request and from an hourly desk automation. A room with no second party expires after 24 h and is destroyed.

### 4.7 Architecture diagram

```mermaid
flowchart LR
  A[Browser A] -->|sign in, create, status, verdict| D[DESK mm-desk<br/>web UI · auth · room lifecycle · SQLite]
  B[Browser B] -->|invite, join, status, verdict| D
  D -->|sprites-api connector| S[api.sprites.dev]
  D -->|box connector| X[Box receipt]
  D -->|PKCE, no secret| W[WorkOS AuthKit]
  S -->|create / write / start / DELETE| R[ROOM mm-room-id<br/>entry · parsing · rules · state.json]
  A -.->|limits posted DIRECTLY| R
  B -.->|limits posted DIRECTLY| R
  R -->|deepgram connector| G[Deepgram STT]
  D -->|deepgram connector| T[Deepgram TTS]
  R -->|pinecone connector| P[Pinecone Starter]
  R -->|signed verdict| D
```

Full Mermaid sequence diagrams for create, seal and destroy are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

### 4.8 Data model

Desk SQLite (`desk/repository.py`):

```
rooms(id TEXT PK, sprite_name TEXT, sprite_url TEXT, mode TEXT, a_role TEXT,
      a_user TEXT, b_user TEXT, invite_hash TEXT, room_key TEXT,
      status TEXT, outcome TEXT, box_file_id TEXT,
      created_at INT, expires_at INT, destroyed_at INT)
```

`invite_hash = SHA-256(random 128-bit)`. `room_key` is deleted when the room is destroyed. **No amount or condition column exists.**

Room `state.json` (dies with the Sprite, written atomically):

```
{"a": {"amount": int, "conditions": [...]} | null,
 "b": {"amount": int, "conditions": [...]} | null}
```

---

## 5. Sponsor selection

### 5.1 Choosing the stack, not collecting logos

The design constraint "the witness must die with the secret" dictates every choice. We needed: (1) on-demand disposable compute that an API can delete; (2) a way to know A and B are two different accounts without storing passwords; (3) a natural way to say a number; (4) a way to turn loose speech into a small fixed set of deal-breakers without storing the speech; (5) a place to leave a proof of the outcome that does not contain the limits. Each sponsor fills exactly one of those gaps, and no sponsor sees both secrets.

### 5.2 Fly.io Sprites: The disposable witness

**Adapter:** `src/middleman/adapters/sprites.py` · **Connector:** `sprites-api` (custom API, base `https://api.sprites.dev`, desk only).

```text
https://api.sprites.dev/                  # sprites-api connector, desk only
├── POST   /v1/sprites                    # {"name":"mm-room-<8hex>","url_settings":{"auth":"public"}} → 201 {url}
├── PUT    /v1/sprites/{name}/fs/write    # raw bytes, application/octet-stream, once per room file
├── PUT    /v1/sprites/{name}/services/room
│                                         # {"cmd":"python3","args":["-m","room.server"],"env":{...},"http_port":8080}
├── GET    <url>/health                   # poll ≤60 s for {ok:true}
├── DELETE /v1/sprites/{name}             # → 204
└── GET    /v1/sprites/{name}             # → 404  (the only proof of "destroyed")
```

Name prefix is enforced: the adapter refuses any name not starting `mm-room-`. The desk never puts a Sprites token on a Sprite; room files never include desk code or Box/Sprites access. Central to the product: Sprites are what make "destroy the witness" an actual API call rather than a metaphor.

### 5.3 WorkOS AuthKit: Two distinct humans

**Adapter:** `src/middleman/adapters/workos.py` · **Auth routes:** `desk/routes.py` `/auth/login`, `/auth/callback`, `/auth/logout`.

PKCE authorization flow with `state`, **no client secret**, using `WORKOS_CLIENT_ID` and `WORKOS_AUTHKIT_URL`. The desk stores only the user identity from the callback. Enforces F1 ("signed-out users cannot create or join a room") and the rule that B must differ from A — without asking for or storing a password. In `MM_MODE=fake`, `FakeWorkOSAdapter` drives a clearly labelled local sign-in page for offline testing.

### 5.4 Deepgram: Speech without a form

**Adapter:** `src/middleman/adapters/deepgram.py` · **Connector:** `deepgram`, allowed on `mm-*` for `/v1/listen` and `/v1/speak`.

- Room: `POST /api/hear` forwards audio (max **2 MB**, never written to disk) to Deepgram STT, parses the transcript with `domain.amounts.parse_amount`, returns transcript + amount + suggested conditions, and counts calls (max **5 per role**).
- Desk: `/api/rooms/{id}/speech` uses Deepgram TTS to read the verdict aloud, with a mute button and no autoplay with sound before a tap.

If the mic is blocked or Deepgram fails, the user can always type the limit. No audio or request body is ever logged.

### 5.5 Pinecone Starter: Messy words, fixed vocabulary

**Adapter:** `src/middleman/adapters/pinecone.py` · **Seeder:** `scripts/seed_pinecone.py` · **Connector:** `pinecone`, allowed on `mm-*`.

`seed_pinecone.py` loads **only the fixed condition list** from `domain.conditions` into a free Starter index (`middleman-conditions`, suggested model `llama-text-embed-v2`). At runtime, spoken clauses are embedded and queried to *suggest* conditions; the user picks the stance (`need` / `refuse`). Embeddings suggest a topic, never a stance, and **no user text is stored in Pinecone**. If Pinecone fails, the full fixed condition list is shown. The real adapter currently raises `UnverifiedAdapterError` until the Dec 30 in-Sprite spike confirms the exact gateway path — the fake adapter implements the same contract locally.

### 5.6 Box: A receipt with no numbers

**Adapter:** `src/middleman/adapters/box.py` · **Connector:** `box` (OAuth), desk only, `/upload/files/content` and `/files/*`.

The desk uploads a plain-text receipt containing room id, mode, outcome and timestamps — **no limits, no conditions, no reasons** — and streams it back via `GET /api/rooms/{id}/receipt`. Box does not forward deletion or sharing changes through the connector, so the desk streams receipts itself. If Box fails, the verdict still shows as "Receipt pending" and retries.

### 5.7 Connector map and endpoint allow-lists

| Connector | Type | Allowed Sprites | Allowed endpoints | Purpose |
|---|---|---|---|---|
| `sprites-api` | Custom API | `mm-desk` | `/v1/sprites`, `/v1/sprites/*` | create / write / start / delete rooms |
| `deepgram` | BYO key | `mm-` | `/v1/listen`, `/v1/speak` | STT in room, TTS on desk |
| `pinecone` | BYO key | `mm-` | index embed/query paths | condition suggestions |
| `box` | OAuth | `mm-desk` | `/upload/files/content`, `/files/*` | number-free receipts |

A connector with no access policy denies all Sprites. Gateway URLs are discovered with `sprite-env connectors find <provider>`; connection ids are never hardcoded. **No API key may appear in any file, environment variable or log on any Sprite.**

### 5.8 Failure handling across sponsors

| Failure | Behaviour |
|---|---|
| Mic blocked or Deepgram fails | Offer typing |
| Pinecone fails | Show full condition list |
| Box fails | Verdict still shows; "Receipt pending"; retry |
| Room creation `402` / `429` | "No computer available right now" (desk `429`) |
| Destroy fails | Show "Destroying", retry; never claim success |
| WorkOS fails | Plain error and retry |

### 5.9 Official documentation read per sponsor

Every adapter was written against the sponsor's own docs, not guessed from memory. The table names the exact pages consulted and the concrete request/response contract each one confirmed. Where the docs disagree with an assumption, the code follows the docs.

| Sponsor | Official docs consulted | Contract confirmed from those docs and used in code |
|---|---|---|
| **Fly.io Sprites** | [Connectors concepts](https://docs.fly.io/sprites/concepts/connectors), [connector catalog](https://fly.io/sprites/ecosystem/), [Create a Sprite](https://docs.fly.io/sprites/api/2026-12-01/sprites/create-a-sprite), [Write File](https://docs.fly.io/sprites/api/filesystem/write-file), [Create service](https://docs.fly.io/sprites/api/services/create-service), [Delete a Sprite](https://docs.fly.io/sprites/api/sprites/delete-a-sprite) | `POST /v1/sprites` creates a Sprite; `PUT /v1/sprites/{name}/fs/write` takes raw `application/octet-stream` bytes with query `path`/`mode`/`mkdirParents` and returns `{mode, path, size}`; `PUT /v1/sprites/{name}/services/{service_name}` takes `cmd`, `args`, `dir`, `env`, `http_port`, `needs` with `Authorization: Bearer <token>` and `Sprites-Api-Version` (default `2026-01-09`); `DELETE /v1/sprites/{name}` returns `204`, and the later `GET` returning `404` is our only proof of destruction. |
| **WorkOS AuthKit** | [OAuth applications / Public applications](https://workos.com/docs/authkit/connect/oauth), [AuthKit OAuth metadata](https://workos.com/docs/authkit/mcp), [AuthKit code exchange](https://workos.com/docs/reference/authkit/authentication/code.md), [Session resilience](https://workos.com/docs/authkit/session-resilience) | Public OAuth apps cannot hold a client secret and **must** use PKCE; `authorization_code` with `S256` (`code_challenge_methods_supported: ["S256"]`), `token_endpoint_auth_methods_supported` includes `none`, token endpoint `https://<authkit_domain>/oauth2/token`. Our desk sends only `WORKOS_CLIENT_ID`, `state`, `code_verifier` and the authorization `code`, never a `client_secret`. |
| **Deepgram** | [Listen (pre-recorded) STT reference](https://developers.deepgram.com/reference/speech-to-text/listen-pre-recorded), [Text to Speech docs](https://developers.deepgram.com/docs/text-to-speech) | `POST https://api.deepgram.com/v1/listen` for speech-to-text on the room side (audio capped at 2 MB, never written to disk); `POST https://api.deepgram.com/v1/speak?model=aura-2-thalia-en` with `Authorization: Token <DEEPGRAM_API_KEY>` streaming MP3 for the desk's read-aloud verdict. |
| **Pinecone Starter** | [llama-text-embed-v2 model](https://docs.pinecone.io/models/llama-text-embed-v2), [Generate vectors reference](https://docs.pinecone.io/reference/api/2026-10/inference/generate-vectors), [Integrated embedding guide](https://docs.pinecone.io/guides/search/integrated-embedding), [Rate limits](https://docs.pinecone.io/reference/api/database-limits/rate-limits) | `llama-text-embed-v2` is Starter-eligible, 1,024 default dimensions, 2,048-token input limit, `input_type` `passage` for writes and `query` for reads; `POST https://api.pinecone.io/embed` with `Api-Key` and `X-Pinecone-Api-Version: 2026-10` returns `data[].values`; Starter allowance is 5,000,000 embedding tokens/month with 250,000 passage and 50,000 query tokens/minute — far above seeding ~20 fixed conditions. |
| **Box** | [Upload file reference](https://developer.box.com/reference/post-files-content), [Uploads guide](https://developer.box.com/guides/uploads), [Fly.io Box connector: enable file upload](https://community.fly.io/t/box-connector-enable-file-upload-and-version-endpoints/29168) | `POST https://upload.box.com/api/2.0/files/content` with `Authorization: Bearer <ACCESS_TOKEN>` and `multipart/form-data`; the JSON `attributes` part (`name`, `parent.id`) **must** come before `file` or Box returns `400 metadata_after_file_contents`; direct upload cap is 50 MB; `201` returns the new file `id`, which the desk stores so parties can read the number-free receipt. |

---

## 6. File structure

### 6.1 Complete tree

```text
middleman/
├── .env.example                          # variable names only, never secrets
├── .github/workflows/ci.yml              # lint, type check, unit + integration tests
├── .gitignore                            # ignores .env, *.zip, caches, fly.toml
├── AGENTS.md                             # engineering and security rules
├── CODE_OF_CONDUCT.md                     # Contributor Covenant 2.1 adaptation
├── CONTRIBUTING.md                        # how to work on the project
├── LICENSE                               # MIT License (Copyright 2026 Ope)
├── PRIVACY.md                            # what is collected, what never is
├── README.md                             # this textbook
├── SECURITY.md                           # threat model, controls, honest limits
├── pyproject.toml                        # stdlib runtime; pytest/ruff/mypy/Playwright dev
│
├── assets/                               # README branding
│   ├── favicon.svg
│   └── middleman-logo.svg
│
├── docs/
│   ├── ARCHITECTURE.md                   # Mermaid diagrams, state machine, data model
│   ├── DEMO.md                           # 90-second script
│   ├── PRD.md                            # requirements, design spec, references (§15)
│   ├── SETUP.md                          # local-first status + Dec 30 Spikes 1 checklist
│   ├── SUBMISSION.md                     # description + social post
│   ├── TASKS.md                          # milestones with acceptance tests
│   └── decisions/
│       └── 0001-layout-and-lifecycle-corrections.md
│
├── design-kit/                           # read-only reference, never edited
│   ├── PRD.md
│   ├── assets/                           # hero/speak/verdict/gone .webp + .png
│   ├── reference-html/                   # the exact approved HTML
│   ├── reference-screens/                # approved rendered PNGs
│   └── source/render_3d.py               # 3D render generator
│
├── src/middleman/
│   ├── __init__.py
│   ├── config.py                         # Config.from_env(), MM_MODE=fake|real
│   ├── http_util.py                      # 2 MB cap, JSON/HTML helpers, body draining
│   │
│   ├── domain/                           # PURE logic; imports nothing else
│   │   ├── __init__.py
│   │   ├── amounts.py                    # integer naira parser, range 1..10**12
│   │   ├── conditions.py                 # fixed mode condition catalogues
│   │   └── rules.py                      # overlap / conflict / outcome
│   │
│   ├── security/
│   │   ├── __init__.py
│   │   ├── csrf.py                       # CSRF tokens and constant-time verify
│   │   ├── sessions.py                   # signed session cookie
│   │   ├── signatures.py                 # body HMAC + invite SHA-256
│   │   └── tickets.py                    # 15-min HMAC room tickets
│   │
│   ├── adapters/                         # ONE FILE PER EXTERNAL SERVICE
│   │   ├── __init__.py
│   │   ├── base.py                       # Protocols for all five services
│   │   ├── http.py                       # gateway client, UnverifiedAdapterError
│   │   ├── factory.py                    # build_adapters(config), fake|real
│   │   ├── fakes.py                      # deterministic local stand-ins
│   │   ├── sprites.py                    # real Sprites API connector
│   │   ├── deepgram.py                   # real STT/TTS gateway
│   │   ├── pinecone.py                   # real suggestions (pending spike)
│   │   ├── box.py                        # real receipt upload/read
│   │   └── workos.py                     # real PKCE auth + code exchange
│   │
│   ├── desk/                             # mm-desk, long-lived
│   │   ├── __init__.py
│   │   ├── bundle.py                     # minimal room Sprite file list
│   │   ├── repository.py                 # SQLite rooms table (no amounts)
│   │   ├── routes.py                     # thin HTTP handlers + auth + CSRF
│   │   ├── server.py                     # build_context(), make_server(), main()
│   │   └── services.py                   # DeskService lifecycle + destroy-on-404
│   │
│   ├── room/                             # mm-room-<id>, disposable
│   │   ├── __init__.py
│   │   ├── routes.py                     # entry page, /api/hear, /api/seal
│   │   ├── server.py                     # signed verdict callback sender
│   │   ├── services.py                   # 5 hear calls, 2 MB cap, seal, decide
│   │   └── state.py                      # atomic state.json store
│   │
│   └── web/
│       ├── __init__.py
│       ├── templates/                    # hero.html, speak.html, verdict.html, gone.html
│       └── static/
│           ├── assets/                   # .webp loops + .png reduced-motion stills
│           ├── css/                      # tokens.css, base.css, one per screen
│           └── js/app.js                 # landing button → /create
│
├── scripts/
│   ├── tasks.py                          # run / test / lint / e2e / deploy
│   ├── local_run.py                      # desk + room locally against fakes
│   ├── deploy_desk.py                    # deploy desk Sprite
│   ├── destroy_rooms.py                  # clean up stray rooms
│   └── seed_pinecone.py                  # seed ONLY the fixed condition list
│
├── spikes/                               # throwaway, never imported by src
│   ├── README.md
│   ├── spike_sprites.py                  # riskiest: custom sprites-api connector
│   ├── spike_sponsors.py                 # Deepgram / Pinecone / Box inside a Sprite
│   └── spike_workos.py                   # AuthKit PKCE without client secret
│
└── tests/
    ├── fakes/__init__.py                 # re-exports fake adapters
    ├── unit/
    │   ├── test_amounts.py
    │   ├── test_conditions.py
    │   ├── test_rules.py
    │   └── test_security.py
    ├── integration/
    │   ├── __init__.py
    │   ├── conftest.py                   # real local HTTP desk + room on fakes
    │   ├── test_flow.py                  # full lifecycle, secrecy, security boundaries
    │   └── test_limits.py                # 2 MB / 5 calls / capacity / invite
    └── e2e/__init__.py                   # Playwright visual tests (test_visual.py)
```

### 6.2 Dependency direction rules

- `domain/` imports nothing from `adapters/`, `desk/` or `room/`.
- `desk/` and `room/` never import each other; they talk over HTTP with signed messages.
- Outside services are reached only through `adapters/`; tests swap in fakes via `MM_MODE=fake`.
- Route handlers are thin; logic lives in services or domain.
- A room Sprite receives only the files in `desk/bundle.py`, never desk code or Box/Sprites access.

### 6.3 Runtime and dev tools

Runtime is **Python 3 standard library only** (`ThreadingHTTPServer`, `sqlite3`, `urllib`, `hmac`) plus plain HTML/CSS/JS — no build step, so a cold room Sprite starts fast. Dev tools from `pyproject.toml`: `pytest`, `ruff`, `mypy`, `playwright`.

---

## 7. Proof, not claims

### 7.1 Test suite breakdown

| File | What it proves |
|---|---|
| `tests/unit/test_amounts.py` | integer naira parsing, commas/scales/words, `1..10**12` bounds, ambiguity/overflow rejection |
| `tests/unit/test_rules.py` | `payer_max >= receiver_min`, equal limits overlap, condition conflicts, Mistletoe outcome |
| `tests/unit/test_conditions.py` | fixed per-mode catalogues, suggestions, max conditions |
| `tests/unit/test_security.py` | ticket roundtrip / expiry / tamper, session cookies, CSRF, body signatures, invite hash |
| `tests/integration/test_flow.py` | full create → hear → seal A → seal B → verdict → destroy flow on real local HTTP servers; `404` after destroy; receipt; **secrecy**; CSRF + signed verdict rejection; double-seal `409` |
| `tests/integration/test_limits.py` | 2 MB audio cap (`413`), 5 `/api/hear` calls per role (`429`), 2-room capacity (`429`), bad invite |

**65 unit tests + 4 integration tests = 69 passing.**

### 7.2 Exact command output

```text
$ python scripts/tasks.py lint
All checks passed!
50 files already formatted

$ python -m pytest tests/unit tests/integration -q
.....................................................................    [100%]
69 passed in 5.61s
```

Both commands were run on the checked-out source for this README. CI is wired in `.github/workflows/ci.yml`.

### 7.3 The secrecy test

`tests/integration/test_flow.py::test_full_flow_with_fakes_and_secrecy` seals **8675309** for A and **7654321** for B, then asserts:

1. the verdict is `no_overlap` and the room URL returns `404`;
2. the Box-style receipt contains the room id and `no_overlap` but **neither amount**;
3. neither decimal appears anywhere in the desk SQLite file (`desk.db`);
4. neither decimal appears in **any desk response** or `/api/seal` response.

This is the product's core promise expressed as an executable assertion, not a sentence in a deck.

### 7.4 Limits and caps proven by tests

| Rule | Enforcement | Test |
|---|---|---|
| Audio ≤ 2 MB, never on disk | `MAX_AUDIO_BYTES`, pre-read `Content-Length` + body draining | `test_hear_limits` → `413` |
| ≤ 5 hear calls per role | `RoomService.hear`, `state.json` counter | `test_hear_limits` → `429` |
| ≤ 2 live rooms | `FakeSpritesAdapter.capacity` / Free plan | `test_invite_and_capacity` → `429` |
| One seal per role | `RoomService.seal` | `test_full_flow_with_fakes_and_secrecy` → `409` |
| CSRF on POST | `X-CSRF-Token` / hidden `csrf` field | `test_security_boundaries` → `403` |
| Signed verdict only | `X-Signature` HMAC with `ROOM_KEY` | `test_security_boundaries` → `400` |
| Room gone means `404` | desk `DELETE` then `GET` before "destroyed" | `test_full_flow_with_fakes_and_secrecy` |

### 7.5 Lint, formatting and typecheck status

- `ruff check src tests scripts` — **All checks passed!** (rules: `E,F,I,N,Q,RUF100,UP,B,C4,PLC,PD,FURB`).
- `ruff format --check src tests scripts` — **50 files already formatted**.
- `mypy src` (strict) is configured in `pyproject.toml` and wired into CI, but on the Windows dev machine it is blocked by an Application Control policy: `ImportError: DLL load failed while importing mypy: An Application Control policy has blocked this file.` Strict typecheck is therefore **not claimed as verified locally**; it is verified in CI on Linux.

### 7.6 Honest status of live verification

`MM_MODE=fake` (default) exercises the full product locally with deterministic adapters that share the same interfaces as the real ones. **No real Fly, Sprites, WorkOS, Deepgram, Pinecone or Box calls have been made yet.** Creation of the Fly account and the connector spikes are deliberately scheduled for **Dec 30** so the $1 credit (7 days) is alive during judging; see [docs/SETUP.md](docs/SETUP.md). The riskiest spike — proving the custom `sprites-api` connector can proxy `PUT`, `DELETE` and raw bodies — runs first. `adapters/pinecone.py` explicitly raises `UnverifiedAdapterError` until its gateway path is confirmed in-Sprite. Nothing that depends on a real service is marked verified.

### 7.7 Repository metrics

| Metric | Value |
|---|---|
| Commits | 53 (every recent file committed with its own conventional message) |
| Python source files in `src/middleman/` | 34 |
| Python lines in `src/middleman/` | 2,247 |
| Test files | 11 (4 unit + 3 integration + fakes/conftest/init) |
| Passing tests | 69 |
| Linted / formatted files | 50 |
| API keys or tokens in repo | 0 |
| Dollars spent | $0 |

---

## 8. Running and deploying

### 8.1 Local mode (default, no cloud calls)

`Config.from_env()` defaults to `MM_MODE=fake`. `scripts/local_run.py` starts the desk on `127.0.0.1:8765` and rooms on `127.0.0.1:8766`, wiring `LocalSpritesAdapter` to in-process fake room services. Sign-in uses a clearly labelled local page ("Not WorkOS. For local testing only."). Nothing calls the network.

### 8.2 Commands

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
copy .env.example .env        # names only; never commit secrets

python scripts/tasks.py run    # desk + room locally against fakes
python scripts/tasks.py test   # unit + integration tests (69)
python scripts/tasks.py lint   # ruff check + ruff format --check
python scripts/tasks.py e2e    # Playwright visual tests
```

### 8.3 Live deployment

Create the Fly/Sprites account **last**, right before the Dec 30 spikes, so the $1 credit lasts through judging. Never enable always-on; destroy stray rooms with `scripts/destroy_rooms.py`. Full ordered checklist, access policies and unknown-to-confirm items are in [docs/SETUP.md](docs/SETUP.md).

```powershell
# [OPE] only, on Dec 30, after WorkOS / Deepgram / Pinecone / Box accounts exist
sprite login
sprite create mm-desk
sprite url update --auth public
python scripts/tasks.py deploy
```

### 8.4 Environment variables

Names only — see [.env.example](.env.example) and [docs/SETUP.md](docs/SETUP.md):

`MM_MODE`, `DESK_URL`, `ROOM_BASE_URL`, `MM_SECRET`, `SPRITES_GATEWAY`, `DEEPGRAM_GATEWAY`, `PINECONE_GATEWAY`, `BOX_GATEWAY`, `WORKOS_CLIENT_ID`, `WORKOS_AUTHKIT_URL`, `MM_DB_PATH`, `ROOM_ID`, `ROOM_KEY`, `MODE`.

`ROOM_KEY` is random per room, exists on the room Sprite only, is never logged, and is deleted from the desk database once the room is destroyed.

---

## 9. Around the project

### 9.1 Document index

| Document | What it holds |
|---|---|
| [docs/PRD.md](docs/PRD.md) | Product requirements, design specification (§8), logic (§7), tests (§11), references (§15) |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Mermaid create/seal/destroy diagrams, state machine, data model, trust boundaries |
| [docs/SETUP.md](docs/SETUP.md) | Local-first status, Dec 30 checklist, connector policies, common errors |
| [docs/TASKS.md](docs/TASKS.md) | Milestones with an acceptance test per checkbox |
| [docs/DEMO.md](docs/DEMO.md) | 90-second demo script |
| [docs/SUBMISSION.md](docs/SUBMISSION.md) | Submission description + social post tagging `@flydotio` |
| [docs/decisions/0001-layout-and-lifecycle-corrections.md](docs/decisions/0001-layout-and-lifecycle-corrections.md) | Four lifecycle corrections |
| [SECURITY.md](SECURITY.md) | Threat model, controls, honest limits |
| [AGENTS.md](AGENTS.md) | Working rules for contributors and coding agents |

### 9.2 Contributing, conduct, privacy, license

- [CONTRIBUTING.md](CONTRIBUTING.md) — ground rules, local setup, one-milestone PRs, conventional commits.
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) — adapted from Contributor Covenant 2.1.
- [PRIVACY.md](PRIVACY.md) — what is collected, what is never collected, where data lives, retention.
- [LICENSE](LICENSE) — **MIT License**, Copyright (c) 2026 Ope. Open source: use, modify and distribute with attribution, no warranty.

### 9.3 Honest limits

Say these plainly, as required by [docs/PRD.md §9](docs/PRD.md) and [PRIVACY.md](PRIVACY.md):

- The other party never sees your limit.
- The operator of this Fly account *could* read a room before it is destroyed.
- Deepgram processes your audio and Pinecone processes condition text under their own policies.
- One yes/no answer still tells you something: whether their limit is above or below yours.
- This is a Hack-mas 2026 demo, not a production service and not for legally or financially binding decisions.

---

## 10. Appendix

### 10.1 Glossary

| Term | Meaning |
|---|---|
| **Desk** | Long-lived `mm-desk` Sprite: auth, room lifecycle, SQLite metadata, Box receipts. Never sees limits. |
| **Room** | Disposable `mm-room-<id>` Sprite: hears both limits, decides one bit, then is deleted. |
| **Ticket** | `base64url(json) . HMAC_SHA256(ROOM_KEY)`, 15 min, single use for sealing; desk → browser → room. |
| **ROOM_KEY** | Random per-room signing secret on the room Sprite; never logged; deleted from desk DB on destroy. |
| **Invite** | 128-bit random code, stored as SHA-256 hash, single use, B must differ from A. |
| **Verdict callback** | `POST /api/verdict` with `X-Signature: HMAC_SHA256(body, ROOM_KEY)`; idempotent, retried 3×. |
| **Sweep** | Desk cleanup run per request and hourly; retries failed destroys and expires idle rooms after 24 h. |
| **Fake adapter** | Deterministic local stand-in behind the same Protocol as the real adapter; selected by `MM_MODE=fake`. |

### 10.2 External references

Full contract notes for each link are in [§5.9](#59-official-documentation-read-per-sponsor).

- **Hack-mas:** https://fly.io/hackmas/
- **Fly.io Sprites:** https://docs.fly.io/sprites/concepts/connectors · https://fly.io/sprites/ecosystem/ · https://docs.fly.io/sprites/api/2026-12-01/sprites/create-a-sprite · https://docs.fly.io/sprites/api/filesystem/write-file · https://docs.fly.io/sprites/api/services/create-service · https://docs.fly.io/sprites/api/sprites/delete-a-sprite
- **WorkOS AuthKit:** https://workos.com/docs/authkit/connect/oauth · https://workos.com/docs/authkit/mcp · https://workos.com/docs/reference/authkit/authentication/code.md · https://workos.com/docs/authkit/session-resilience
- **Deepgram:** https://developers.deepgram.com/reference/speech-to-text/listen-pre-recorded · https://developers.deepgram.com/docs/text-to-speech
- **Pinecone:** https://docs.pinecone.io/models/llama-text-embed-v2 · https://docs.pinecone.io/reference/api/2026-10/inference/generate-vectors · https://docs.pinecone.io/guides/search/integrated-embedding · https://docs.pinecone.io/reference/api/database-limits/rate-limits
- **Box:** https://developer.box.com/reference/post-files-content · https://developer.box.com/guides/uploads · https://community.fly.io/t/box-connector-enable-file-upload-and-version-endpoints/29168

---

<p align="center"><strong>Two secrets in. One answer out. No peeking across.</strong></p>
<p align="center"><img src="assets/favicon.svg" alt="The Middleman" width="32"></p>
