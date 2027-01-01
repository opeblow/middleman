# Architecture — The Middleman

## Components

```
Browser A                    Browser B
  │ sign-in, create, status   │ sign-in, enter, verdict
  └───────────┬───────────────┴────────────────┐
              ▼                                ▼
       ┌─────────────────────────────────────────────┐
       │ DESK Sprite  mm-desk (long-lived)           │
       │  web UI · auth · room lifecycle · SQLite    │
       └──┬──────────────┬─────────────────┬─────────┘
          │ direct API  │ box             │ PKCE
          │ connector    │ connector       │ (no secret)
          ▼              ▼                 ▼
      api.sprites.dev   Box            WorkOS AuthKit
          │
          │ create / write files / start / DELETE
          ▼
       ┌─────────────────────────────────────────────┐
       │ ROOM Sprite  mm-room-<id> (disposable)      │◄── limits posted
       │  entry · parsing · rules · temp state.json  │    directly by browsers
       └──┬──────────────┬───────────────────────────┘
          │ deepgram     │ pinecone
          ▼              ▼
      speech-to-text   condition matching
```

- **Desk** never receives, stores or logs limits. It holds room metadata only (id, sprite name/url, mode, users, status, sealed count, outcome, times, box file id) **and the room's signing key (`ROOM_KEY`) until destruction is confirmed**. (An earlier version of this page and the README said the key lives on the room only; that was wrong.)
- **Room** holds one limit per side in `state.json` (dies with the Sprite), decides the overlap in pure `domain` code, reports a one-bit outcome to the desk over a signed callback, then the desk destroys it.
- **Trust boundaries:** browser↔desk (session cookie + CSRF), browser↔room (ticket, HMAC-signed, single-use, 15 min), room↔desk (signed verdict callback, idempotent, HMAC with `ROOM_KEY`), desk↔external services (adapters, allow-listed endpoints, no service keys on Sprites).

## Sequence diagrams

### Create room

```mermaid
sequenceDiagram
    participant A as Browser A
    participant D as Desk (mm-desk)
    participant S as Sprites API
    participant W as WorkOS
    A->>W: sign in (AuthKit, PKCE)
    W-->>A: session cookie
    A->>D: POST /api/rooms {mode, role}
    D->>S: POST /v1/sprites {name:mm-room-<8hex>}
    S-->>D: 201 {url}
    D->>S: PUT /v1/sprites/{name}/fs/write × N (room files)
    D->>S: PUT /v1/sprites/{name}/services/room {cmd, env incl. ROOM_KEY}
    D->>D: write room row (status=creating) to SQLite
    D-->>A: {room_id, sprite_url}
    A->>S: GET <url>/health (poll ≤60s)
    S-->>A: {ok:true}
    D->>D: room row status=waiting_a
    A->>D: GET /api/rooms/{id}/ticket
    D-->>A: signed ticket (room, role, user, exp, nonce)
    A->>S: GET <url>/?t=<ticket>  (enter page)
```

### Seal A and B

```mermaid
sequenceDiagram
    participant A as Browser A
    participant R as Room (mm-room-<id>)
    participant B as Browser B
    participant D as Desk (mm-desk)
    participant P as Pinecone
    participant G as Deepgram

    A->>R: POST /api/hear {ticket, audio} (≤5 calls, ≤2MB)
    R->>R: validate ticket, role, rate limit
    R->>G: POST /v1/listen
    G-->>R: transcript
    R->>P: embed clauses → query suggestions
    P-->>R: suggested conditions
    R-->>A: {transcript, amount, conditions}
    A->>A: confirm figure on screen
    A->>R: POST /api/seal {ticket, amount, conditions}
    R->>R: validate ticket (single use), 409 if sealed already
    R->>R: state.json.a = {amount, conditions}
    R-->>A: sealed
    R->>D: GET /api/rooms/{id}/ticket (invite for B)
    D-->>R: invite URL
    A->>B: send invite link

    B->>W: sign in as different user (WorkOS)
    B->>D: GET /r/{id}?i=<invite>
    D->>D: verify invite hash, B != A
    D-->>B: room URL + ticket
    B->>R: GET <url>/?t=<ticket>
    B->>R: POST /api/hear ... (same as A)
    B->>R: POST /api/seal {ticket, amount, conditions}
    R->>R: state.json.b = {...}
    R->>R: domain.rules(outcome = overlap | no_overlap | mutual | not_this_time)
    R->>D: POST /api/verdict {room, outcome} + X-Signature HMAC(ROOM_KEY)
    D->>D: idempotent; room row status=deciding→done, outcome stored
    D->>S: DELETE /v1/sprites/{name}
    D->>S: GET /v1/sprites/{name}  → 404
    D->>D: room row status=destroying→done, deleted ROOM_KEY
    D-->>A / B: GET /api/rooms/{id} → {status, outcome}
    A/B->>D: GET /api/rooms/{id}/receipt (Box stream, outcome only)
```

### Destroy

```mermaid
sequenceDiagram
    participant D as Desk
    participant S as Sprites API
    D->>S: DELETE /v1/sprites/{name}
    S-->>D: 204
    loop retry on sweep
        D->>S: GET /v1/sprites/{name}
        S-->>D: 404
    end
    D->>D: mark destroyed_at, delete ROOM_KEY
    D-->>Browser: GET /api/rooms/{id} → destroyed, 404 on room URL
```

## State machine and lifecycle

Stored status (desk SQLite):

```
creating → waiting_a → waiting_b → deciding → done
  │           │           │           │
  └─→ failed  └───────────┴─→ (expiry/cancel) → destroy → done (no outcome)
any destroy that is not confirmed → destroy_failed (retried; never shown as destroyed)
```

What the person sees is a pure function of that row (`domain/lifecycle.py`), so the UI,
the API and the tests cannot disagree. Phases and the five stages:

| Phase | Meaning | Stage row that is active |
|---|---|---|
| `creating` | desk is building the Sprite | Room created |
| `waiting_partner` | room exists, nobody has joined | Second person joined |
| `sealing` | B joined; `sealed_count` of 2 (signed by the room) | Limits sealed (n of 2) |
| `deciding` | both sealed, verdict not yet reported | Verdict reached |
| `destroy_pending` | verdict in; waiting for the Sprites API to answer 404 | Destroying — waiting for the 404 |
| `destroy_failed` | destruction **not** confirmed; desk retries, a party may retry now | Destruction NOT confirmed (failed) |
| `destroyed` | `destroyed_at` set: the Sprites API answered 404 | all done |
| `closed_unused` | cancelled/expired before a verdict, destruction confirmed | — |
| `failed` | creation failed and the partial Sprite was verifiably removed | Room created (failed) |

A failed creation whose cleanup also fails stays on the retry list (`destroy_failed`), so a
half-built Sprite cannot be orphaned. Destroy attempts are single-flight per room and the
Steward retries a stuck room with backoff (20 s, 40 s, ... capped at 5 min; the failure count lives in the journal, so it survives a restart).

The sweep runs on a dedicated background thread inside `mm-desk` (the Steward, `desk/steward.py`, every 15 s) with per-room locking, and never blocks incoming HTTP requests. A sleeping Sprite runs no timer, so it catches up on wake.

## Data flow added in this review

- `POST /api/progress` (room → desk): `{"room","sealed":1|2}` signed with `ROOM_KEY`. A count only;
  monotonic, so replays are harmless; ignored (identically) once the room is destroyed.
- `POST /api/verdict`: after destruction the key is gone, so a late callback is authenticated against
  a stored one-way digest of the original signature *before* the outcome is inspected; anyone else
  gets 401 whatever they claim, so the stored outcome cannot be probed.
- `GET /api/rooms/{id}/privacy`: what was revealed, never sent to the desk, which third parties may
  have touched it, and what is explicitly **not claimed**. Destruction state is read live.
- `POST /api/rooms/{id}/retry-destroy` (CSRF, either party): re-runs destroy-and-verify.
- `GET /demo`: static solo walkthrough. No account, no server calls; the verdict is computed in the
  browser by `rules.js`, a port of `domain/rules.py` checked against shared vectors.

## Inference budget

One verdict is one bit about the other side's limit. Repeated rooms between the same two accounts
let a patient user binary-search it. The desk therefore allows a pair at most 2 decided rooms per
mode per 24 h (`PAIR_DECISION_LIMIT`) and 4 across all modes (`PAIR_TOTAL_LIMIT`), so changing topic does not reset
the budget. Because a second account defeats any pair cap, each **account** is also capped at 4 decided
rooms per mode across all counterparts (`USER_DECISION_LIMIT`), so one person cannot be probed indefinitely by
fresh throwaway accounts. The window slides (it is not a calendar day). This bounds, it does not prevent:
a single bit per room is still a bit, and the demo's on-page counter is an illustration, not a control.

## Data model

Desk SQLite (`desk/repository.py`):

```
rooms(id TEXT PK, sprite_name TEXT, sprite_url TEXT, mode TEXT,
      a_role TEXT, a_user TEXT, b_user TEXT, invite_hash TEXT, room_key TEXT,
      status TEXT, outcome TEXT, box_file_id TEXT,
      created_at INT, expires_at INT, destroyed_at INT, verdict_sig_hash TEXT)
invite_hash = SHA-256(random 128-bit), stored hashed, single use
verdict_sig_hash = SHA-256(X-Signature), authenticates post-destroy replays
```

Room `state.json` (dies with the Sprite), written atomically:

```
{"a": {"amount": int, "conditions": [str]} | null,
 "b": {"amount": int, "conditions": [str]} | null}
```

Limits never touch the desk. Receipt holds room id, mode, outcome, times — no limits.

## Trust boundaries

| Boundary | Mechanism | Protected |
|---|---|---|
| Browser ↔ Desk | HttpOnly Secure SameSite=Lax session cookie + CSRF on POST | session, room creation |
| Browser ↔ Room | Ticket = base64url(json) . HMAC_SHA256(ROOM_KEY), 15 min, single use | entry, hear, seal |
| Room ↔ Desk | POST /api/verdict with X-Signature HMAC_SHA256(body, ROOM_KEY) | outcome integrity |
| Desk ↔ Services | Direct Sprites token file on desk only; connector gateways for sponsor services | restricted Sprites token and sponsor connector credentials |

## What this architecture does and does not give you

- **Gives:** the long-lived desk and its database never see a limit; a one-bit verdict; a visible,
  verified-by-404 lifecycle; bounded repeat probing.
- **Does not give:** protection from the operator. The desk operator writes the room's code and
  holds its key, so a malicious desk could ship a room that leaks limits or forge a verdict. Fly.io
  can inspect a running Sprite. Room state is plain JSON on the Sprite disk until destruction; the
  Sprites API's 404 is not a forensic wipe. There is no end-to-end encryption, no zero-knowledge
  proof and no cryptographic erasure, and the product never says otherwise.
- **Desk compromise:** the Sprites token on `mm-desk` is org-wide (prefix restriction was refused
  by the API). Anyone who owns the desk can create or delete any Sprite in that Fly organisation.
  Use a dedicated organisation and revoke the token after the event.


## The Room drawing and units (MIDDLEMAN-002)

- `web/static/js/machine.js` draws the disposable computer as one SVG and is driven only by a lifecycle phase
  (`creating`, `waiting_partner`, `sealing`, `deciding`, `destroy_pending`, `destroy_failed`, `destroyed`,
  `closed_unused`, `failed`) plus the signed seal count and the outcome. It never receives a limit. The tombstone
  ("Gone") is drawn only for `destroyed`/`closed_unused`, which the desk reports only after a confirmed 404.
  A simulated room (solo demo) is hatched, dashed and stamped, and its tombstone reads "Simulated".
  *Requested* and *pending* destruction are one observable desk state (the desk sends the DELETE and polls for the
  404 inside one call), so the UI shows one state and does not pretend to see two. *Both sealed* and *computing*
  are likewise one state from the desk's view. `tests/e2e/test_machine.py` pins these rules.
- `domain/units.py` fixes a money room to a currency and period chosen by the creator (`USD/year`), stored on the
  desk row, written to the room's config, shown to both people next to the amount field. A monthly and a yearly
  figure can no longer be compared by accident.
- Condition suggestions: `domain.conditions.match_conditions` matches locally; Pinecone is opt-in.
