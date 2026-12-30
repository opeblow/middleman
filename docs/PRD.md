# The Middleman: Product Requirements and System Design

Hack-mas 2026 entry. Owner: Ope. Version 1.0, 28 December 2026.

**Note to the coding agent:** you cannot see images. Section 8 describes every screen in words and numbers. The design kit (`middleman-kit.zip`) holds the real 3D animations and the HTML that produced the approved screens. **Use those files. Do not redraw the 3D objects in CSS, SVG or three.js, and do not invent your own visual style.**

---

## 1. Product

Two people each tell a disposable computer their private limit. They learn only whether the limits overlap. The computer is then destroyed.

**One-liner for the submission:** "A computer that is born to hear two secrets, answer one question, and be destroyed."

**Modes**

| Mode | Party A | Party B | Result |
|---|---|---|---|
| Rent | Tenant: most I will pay | Landlord: least I will accept | Overlap / No overlap |
| Price | Buyer: most I will pay | Seller: least I will accept | Overlap / No overlap |
| Salary | Employer: most I will pay | Candidate: least I will accept | Overlap / No overlap |
| Mistletoe | "Do you like them?" yes/no | Same | Mutual / Not this time |

**Goals:** win the grand prize, the Ugliest Sweater award (Mistletoe mode) and the partner prizes.
**Constraint:** spend nothing.

**Non-goals:** chat, counter-offers, payments, more than two parties, native apps, an LLM. Matching is deterministic code.

## 2. Hackathon requirements

- Runs on Fly.io Sprites. The desk calls the Sprites API directly with a restricted token file; Deepgram, Pinecone, and Box use connectors.
- Built between 26 December 2026 and 1 January 2027.
- Submit a code link, a demo and one or two sentences, before midnight PST on Friday 1 January.
- Post a demo on X, Bluesky, LinkedIn or Reddit, tagging @flydotio.

## 3. User flow

1. A opens the landing page, presses **Start a secret**, signs in (WorkOS) and picks a mode and role.
2. The front desk creates a room Sprite. A sees "Making your computer".
3. A is sent to the room's own URL, speaks or types a limit, picks up to 5 conditions, checks what was heard and presses **Seal it**.
4. A gets an invite link to send to B.
5. B opens it, signs in as a different user, and does step 3.
6. The room decides, reports only the outcome to the front desk, and is destroyed.
7. Both see the verdict and can download a receipt. The page shows that the room URL no longer exists.

## 4. Functional requirements

| ID | Requirement | Done when |
|---|---|---|
| F1 | Sign in with WorkOS AuthKit | Signed-out users cannot create or join a room |
| F2 | Create a room Sprite on demand | Room answers `/health` or the user sees a clear error |
| F3 | Speak a limit (max 30 s) | Deepgram transcript and parsed amount appear for confirmation |
| F4 | Type a limit instead | Works with the microphone blocked |
| F5 | Confirm before sealing | Nothing is sealed until the user presses **Seal it** |
| F6 | Sealed means final | A second submit for the same role returns 409 |
| F7 | Suggest conditions from speech (Pinecone) | User can accept, remove or add from the fixed list |
| F8 | Verdict is one bit | The response holds no amount, condition or reason |
| F9 | Destroy the room | `GET /v1/sprites/{name}` returns 404 afterwards |
| F10 | Receipt in Box | File holds room id, mode, outcome, times; no limits |
| F11 | Verdict read aloud | Deepgram TTS, with a mute button; never autoplays with sound before a tap |
| F12 | Expiry | A room with no second party is destroyed after 24 h |
| F13 | Mistletoe mode | Gaudy theme (section 8.8) |

## 5. Architecture

```
Browser A ───┐                                   ┌─── Browser B
             │  sign-in, create, status, verdict │
             ▼                                   ▼
      ┌──────────────────────────────────────────────┐
      │ DESK SPRITE  mm-desk (long-lived)            │
      │ web UI · auth · room lifecycle · SQLite      │
      └──┬──────────────┬─────────────────┬──────────┘
         │ connector    │ connector       │ PKCE (no secret)
         │ direct API  │ box             ▼
         ▼              ▼              WorkOS AuthKit
   api.sprites.dev     Box
         │ create, write files, start service, destroy
         ▼
      ┌──────────────────────────────────────────────┐
      │ ROOM SPRITE  mm-room-<id> (disposable)       │◄── limits posted
      │ entry page · parsing · rules · temp state    │    DIRECTLY by browsers
      └──┬──────────────┬────────────────────────────┘
         │ deepgram     │ pinecone
         ▼              ▼
   speech-to-text   condition matching
```

**Core rule:** a limit travels browser → room only. The desk never receives, stores or logs it.

### Why two kinds of Sprite
The desk must outlive every secret. The room must not. That split is the product.

### Capacity
The Free plan allows 3 Sprites: 1 desk and **at most 2 rooms**. When both are busy, show "Both rooms are busy. Try again soon." Do not queue in the background.

## 6. Components
### 6.1 Stack

Python 3 standard library only (`ThreadingHTTPServer`, `sqlite3`, `urllib`, `hmac`), plus plain HTML, CSS and JavaScript. No build step, so a room starts fast.

The folder layout replaces this section entirely; see the project structure note and docs/decisions/0001-layout-and-lifecycle-corrections.md. Stack in brief:

```text
middleman/
├── src/middleman/
│   ├── domain/          pure logic (amounts, rules, conditions, state machine); imports nothing else
│   ├── security/        tickets, signatures, sessions, CSRF
│   ├── adapters/        one file per external service: sprites, box, deepgram, pinecone, workos
│   ├── desk/            server, routes, services, repository (SQLite); long-lived mm-desk Sprite
│   ├── room/            server, routes, services, state store; disposable mm-room-<id> Sprite
│   └── web/             templates, CSS, JS, assets, fonts
├── scripts/
│   └── tasks.py         run / test / lint / deploy (no Makefile)
├── tests/               unit/, integration/, e2e/, fakes/
├── docs/                PRD.md, SETUP.md, ARCHITECTURE.md, TASKS.md, DEMO.md, SUBMISSION.md, decisions/
└── design-kit/          read-only reference
```

The desk's Deepgram TTS route (`/api/rooms/{id}/speech`) runs in `src/middleman/desk/routes.py`, so grant the Deepgram connector to both `mm-desk` and `mm-room-`.

### 6.2 Connectors

| Connector | Type | Allowed to | Used for |
|---|---|---|---|
| deepgram | Built in | `mm-` | `POST /v1/listen`, `POST /v1/speak` |
| pinecone | Community | `mm-` | embed and query |
| box | OAuth | `mm-desk` only | upload and read receipts |

- Connectors have explicit access policies; Deepgram and Pinecone need `mm-`, and Box needs `mm-desk`.
- Resolve the sponsor connector gateway URLs inside a Sprite with `sprite-env connectors find <provider>`.
- The desk calls `https://api.sprites.dev` directly with a bearer token read from `/home/sprite/.mm/sprites_token`, mode `600`. The token is limited to Sprite names beginning `mm-`, expires after 30 days, and exists only on `mm-desk`; rooms never receive it.

### 6.3 Room lifecycle calls (direct Sprites API)

1. `POST https://api.sprites.dev/v1/sprites` with `{"name":"mm-room-<8 hex>","url_settings":{"auth":"public"}}` and `Authorization: Bearer <mm-prefix token>`. Expect 201; keep `url`.
2. `PUT /v1/sprites/{name}/fs/write?path=<path>&workingDir=/home/sprite/app` once per file, raw bytes, `application/octet-stream`. Paths are resolved under the same directory used by the room service.
3. `PUT /v1/sprites/{name}/services/room` with `{"cmd":"python3","args":["-m","room.server"],"dir":"/home/sprite/app","env":{...},"http_port":8080}`.
4. Poll `<url>/health` for up to 60 s.
5. Later the desk sends `DELETE /v1/sprites/{name}` (expect 204), then `GET /v1/sprites/{name}` (expect 404). Only a 404 on that GET means "destroyed". A room never destroys itself and has no Sprites access.

On failure at any step, delete the half-made room.

Room env: `ROOM_ID`, `ROOM_KEY` (random, per-room signing secret — allowed on the room Sprite; never logged; deleted from the desk database once the room is destroyed), `DESK_URL`, `MODE`, gateway URLs.

### 6.4 Trust between desk and room
- **Ticket** (desk → browser → room): `base64url(json{room,role,user,exp,nonce}) . HMAC_SHA256(ROOM_KEY)`. Expires in 15 min, single use for sealing.
- **Verdict callback** (room → desk): `POST /api/verdict` with `{"room","outcome"}`, header `X-Signature: HMAC_SHA256(body, ROOM_KEY)`. Reject unknown fields. Idempotent. Retry 3 times.
- Compare signatures with `hmac.compare_digest`.

### 6.5 HTTP API

**Desk**

| Method and path | Purpose |
|---|---|
| `GET /` | Landing |
| `GET /auth/login`, `GET /auth/callback`, `POST /auth/logout` | AuthKit |
| `POST /api/rooms` `{mode, role}` | Create room; returns id |
| `GET /api/rooms/{id}` | `{status, outcome?, destroyed_at?}` for the two parties only |
| `GET /r/{id}?i=<invite>` | B joins |
| `GET /api/rooms/{id}/ticket` | Redirect URL into the room |
| `POST /api/verdict` | From room only (signed) |
| `GET /api/rooms/{id}/receipt` | Streams the Box file to a party |
| `GET /api/rooms/{id}/speech` | TTS of the verdict |

**Room**

| Method and path | Purpose |
|---|---|
| `GET /health` | `{ok:true}` |
| `GET /?t=<ticket>` | Entry page |
| `POST /api/hear` (audio) | Requires a valid ticket for that room and role. Returns transcript, amount, suggested conditions; stores nothing. Limited to 5 calls per role. Bodies over 2 MB rejected before reading. |
| `POST /api/seal` `{ticket, amount or answer, conditions[]}` | Seals one role |

### 6.6 Data

Desk SQLite:
```
rooms(id TEXT PK, sprite_name TEXT, sprite_url TEXT, mode TEXT, a_role TEXT,
      a_user TEXT, b_user TEXT, invite_hash TEXT, room_key TEXT,
      status TEXT, outcome TEXT, box_file_id TEXT,
      created_at INT, expires_at INT, destroyed_at INT)
```
Room `state.json` (dies with the Sprite): `{"a": {...}|null, "b": {...}|null}`, written atomically. A Sprite can sleep between A and B, so memory alone is not enough.

### 6.7 State machine
```
creating → waiting_a → waiting_b → deciding → destroying → done
creating → failed        waiting_* → expired (then destroy)
destroying → destroy_failed (retry on every sweep; never show "destroyed")
```
Run the sweep on each desk request and from an hourly Sprite automation.

## 7. Logic

### 7.1 Amounts (`amounts.py`)
- Integers in naira. No floats in comparisons.
- Parse `850000`, `850,000`, `₦850k`, `850 thousand`, `1.2 million`, and number words.
- Range 1 to 10^12. If two or more different numbers are heard, ask the user to type it.
- The user always confirms the figure on screen.

### 7.2 Conditions (`conditions.py`)
A fixed list of about 20 terms per mode, each with an id, label and example phrases (for rent: pets, pay-yearly, caution-fee, agent-fee, parking, prepaid-meter, water, generator, sublet, move-date). Each has a stance: `need` or `refuse`.

`seed_pinecone.py` loads **only the fixed list** into an index. At run time, user speech is split into clauses and used as a query; matches above a tuned score are *suggestions*. Embeddings suggest a topic, not a stance, so the user picks the stance. No user text is stored in Pinecone.

Suggested model: `llama-text-embed-v2` through hosted inference.

### 7.3 Rules (`rules.py`, pure function)
```
money:     overlap = payer_max >= receiver_min
conflict:  any term where one side says need and the other says refuse
outcome:   "overlap" if overlap and not conflict else "no_overlap"
mistletoe: "mutual" if both yes else "not_this_time"
```
Never say why it failed.

## 8. Design specification

### 8.1 Character
A premium fintech marketing page: white studio, lots of empty space, one large glossy 3D object on the right, very tight black headline with the last line in grey, black pill buttons, hairline dividers.

**Forbidden:** gradients (background, text or button), glassmorphism, glow, emoji, card grids with coloured icons, dark mode, purple or blue accents, drop shadows on buttons.

### 8.2 Tokens
```
--bg #F6F7F9   --ink #0C0D10   --body #4D5158   --muted #8C9097
--kicker #6C7078   --line #DCDEE3   --button-text #FFFFFF
```
Gold and silver exist **only inside the 3D renders**. Fonts: Inter Display (headlines, logo) and Inter (all else).

### 8.3 Layout at 1440 × 900
| Element | Position and style |
|---|---|
| Nav | top 40, left and right 72, height 44 |
| Logo | "MIDDLE" in Inter Display 900, 22px, then "MAN" white on an ink box (padding 1px 7px, radius 3) |
| Nav links | 14px/500 at x = 240, 386, 500 from the nav's left: "How it works", "Privacy", "Mistletoe mode" |
| Nav button | right aligned pill, "Start a secret", padding 13px 24px |
| Kicker | left 76, top 164, 14px, `--kicker` |
| Headline | left 72, top 204, three lines, 600 weight, 82px on 88px, letter-spacing -3.2px; line 3 `--muted` |
| Primary button | left 72, top 504, ink pill, padding 19px 32px, 16px/600 |
| Supporting text | left 76, top 600, 17px on 28px, `--body`, two lines |
| 3D object | 840 × 840 box at left 622, top -14 |
| Soft shadow | ellipse 390 × 50 at left 850, top 662; `#2B3040` at 16% opacity, blur 26px |
| Footer strip | left/right 72, bottom 42, height 96: three columns 416 wide at x = 0, 440, 880, each a 1px `--line` top border, 20px gap, label 13px `--muted`, value 21px/600 |

### 8.4 The four animations
All are 3-second seamless loops (36 frames, 12 fps) with transparent backgrounds. Kit files: `assets/hero.webp`, `speak.webp`, `verdict.webp`, `gone.webp`, plus a still `*.png` of each for reduced motion.

1. **hero:** a silver envelope facing the viewer, turned slightly, with four triangular folds in brushed silver and white. A round gold coin stamped "M" sits at its centre like a seal. A small black glossy tile floats top left, a chrome tile top right, a chrome ball bottom right. Everything bobs gently out of phase.
2. **speak:** an upright chrome capsule, like a simple microphone, with three flat rings (silver, gold, silver) expanding outward from its lower half and thinning as they grow.
3. **verdict:** two thick interlocked rings, silver on the left and nearly facing the viewer, gold on the right and tilted flat. A small chrome ball floats top right. The rings rock slowly.
4. **gone:** a 3 × 3 × 3 cube of small rounded blocks in white, silver and chrome with one gold block. It bursts apart, tumbling, then reassembles.

### 8.5 Screens

| Screen | Kicker | Headline (line 3 grey) | Button | Asset |
|---|---|---|---|---|
| Landing | A private go-between for two people | Two secrets in. / One answer out. / No peeking across. | Start a secret | hero |
| Enter | Step 1 of 3 | Say your number. / Only the middle / hears it. | Hold to speak | speak |
| Verdict | The verdict | You overlap. / Go and / shake on it. | Save receipt to Box | verdict |
| Destroy | Self-destruct | The secret is / told. Now the / computer goes. | Watch it disappear | gone |

Supporting text:
- Landing: "Tell it your limit for rent, a price or a salary. / They do the same. You only learn if you overlap."
- Enter: "Speak your terms in your own words. / Deepgram turns them into text."
- Verdict: "Neither limit is shown to the other side. / The receipt records the outcome only."
- Destroy: "This Sprite was made for one question. / Once it answers, we destroy it."

Footer columns (label: value): Landing: Your limit: Sealed · Their limit: Sealed · Built on: Fly.io Sprites. Enter: Heard: the live transcript · Visible to: You · Sign-in: WorkOS. Verdict: Result · Limits revealed: None · Receipt: Box. Destroy: Sprite: live status · Questions asked: 1 · Next one: A fresh computer.

### 8.6 Screens not in the mockups (same system)
- **Create:** headline "What are we / settling? /" with four large outlined rows (Rent, Price, Salary, Mistletoe), then two role pills. Asset: hero.
- **Making your computer:** kicker "Step 0", headline "Making your / computer.", footer shows real stages (create, copy, start). Asset: gone, which reads as assembling.
- **Confirm:** the amount at 82px, editable; condition chips (1px `--line` border, pill) each with a Need / Refuse switch; button "Seal it".
- **Waiting:** headline "Sealed. / Now send / them the link.", copy-link pill. Asset: hero.
- **No overlap:** headline "No overlap. / Nothing else / to report." Use the `verdict.png` still in greyscale.
- **Errors:** one plain sentence, one button, no 3D.

Keep the headline to three lines at 1440 px.

### 8.7 Responsive and accessibility
- Below 900 px: single column; order nav (logo and button), object (100vw square, max 480), kicker, headline (clamp 40px to 82px), button, text, footer stacked. No horizontal scroll at 360 px.
- Visible 2px ink focus ring. Buttons at least 44px high.
- `prefers-reduced-motion`: show the PNG stills.
- Verdict is announced with `aria-live="polite"` and is never colour-only.

### 8.8 Mistletoe mode (the ugly sweater)
Deliberately tacky, on its own pages only: knitted pixel pattern background in red `#B3121F`, green `#0B6B3A` and cream `#FFF6E0`, blinking fairy lights along the top, a chunky slab headline, a drawn mistletoe over two checkbox buttons. No 3D, no copyrighted characters or songs. Blink rate under 3 per second; off with reduced motion.

## 9. Security and honesty

Controls: HttpOnly, Secure, SameSite=Lax session cookie; CSRF token on POSTs; OAuth `state`; 128-bit invite, stored hashed, single use; B must differ from A; escape all user text; audio capped at 2 MB and never written to disk; request bodies never logged; one seal per role. `ROOM_KEY` is a random per-room signing secret on the room Sprite only — never logged and deleted from the desk database once the room is destroyed.

**Say this on the Privacy page and in the submission. Do not claim more:**
- The other party never sees your limit.
- The operator of this Fly account could read a room before it is destroyed.
- Deepgram processes your audio and Pinecone processes condition text under their own policies.
- One yes/no answer still tells you something: whether their limit is above or below yours.

## 10. Failure handling

| Failure | Behaviour |
|---|---|
| Mic blocked or Deepgram fails | Offer typing |
| Pinecone fails | Show the full condition list |
| Box fails | Verdict still shows; "Receipt pending"; retry |
| Room creation 402 or 429 | "No computer available right now" |
| Destroy fails | Show "Destroying", retry; never claim success |
| WorkOS fails | Plain error and retry |

## 11. Tests and acceptance

- Unit: amount parsing (30+ cases), rules (equal limits overlap), ticket expiry and tampering.
- Flow test with fake gateways: create → seal A → seal B → verdict → destroy.
- **Secrecy test:** seal amounts 8675309 and 7654321, then search desk database, desk logs, receipt and every desk response. Neither may appear.
- Live: 404 after destroy; two browsers, two accounts; phone width.

## 12. Cost

A new account without a card gets $1, valid 7 days. **Create the Fly account just before the STEP 2 spikes** (after WorkOS, Box, Pinecone and Deepgram accounts), because its credit lasts 7 days. Never enable always-on. Destroy stray rooms with `scripts/destroy_all_rooms.py`. All four sponsors are used on their free allowances. The live demo may stop around 4 January, so record the video early.

## 13. Build plan

| Day | Work | Gate |
|---|---|---|
| Mon 28 | **Spikes:** (1) direct Sprites API adapter creates, writes to, and deletes a Sprite; (2) each sponsor connector answers from a Sprite; (3) AuthKit PKCE login | All green, or use a fallback |
| Tue 29 | Desk, room, lifecycle, rules, typed input | Two browsers reach a verdict and the room is gone |
| Wed 30 | Speech, conditions, receipt, TTS | All four sponsors live |
| Thu 31 | Design, mobile, Mistletoe, tests; record video | Secrecy test passes |
| Fri 1 | Post and submit early | Submitted |

**Unverified until the spikes:**
- The direct Sprites API adapter and mm-direct API-file permissions have not been verified against a live account. The token is intentionally held on mm-desk only and is never passed to a room.
- The WorkOS staging app accepts PKCE with no client secret, and an HTTPS `sprites.app` redirect.
- Exact Pinecone inference and Deepgram paths through the gateway.

**Cut order if late:** TTS, then condition suggestions (keep manual list), then Mistletoe, then salary and price modes.

## 14. Demo script (90 seconds)

1. Landing page (8 s).
2. Tenant on a laptop speaks "eight hundred and fifty thousand" (20 s).
3. Landlord on a phone seals a lower number (20 s).
4. "You overlap" (10 s).
5. Show the Sprite list: the room disappears; open its URL: gone (20 s).
6. Box receipt with no numbers, and one line on each sponsor (12 s).

## 15. References

- Hack-mas: https://fly.io/hackmas/
- Connectors: https://docs.fly.io/sprites/concepts/connectors
- Connector catalog: https://fly.io/sprites/ecosystem/
- Create a Sprite: https://docs.fly.io/sprites/api/sprites/create-a-sprite
- Write file: https://docs.fly.io/sprites/api/filesystem/write-file
- Create service: https://docs.fly.io/sprites/api/services/create-service
- Delete a Sprite: https://docs.fly.io/sprites/api/sprites/delete-a-sprite
- WorkOS code exchange (PKCE): https://workos.com/docs/reference/authkit/authentication/code.md
- Box upload through the connector is `upload/files/content`, with `attributes` sent before `file`: https://community.fly.io/t/box-connector-enable-file-upload-and-version-endpoints/29168
- Box connector does not forward deletion or sharing changes, so the desk streams receipts itself.
- Deepgram TTS: https://developers.deepgram.com/docs/text-to-speech
- Pinecone limits: https://docs.pinecone.io/reference/api/database-limits/rate-limits
