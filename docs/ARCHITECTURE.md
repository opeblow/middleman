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

- **Desk** never receives, stores or logs limits. It holds room metadata only (id, sprite name/url, mode, users, status, outcome, times, box file id, room key hash).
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

## State machine

```
creating → waiting_a → waiting_b → deciding → destroying → done
  │           │           │
  └─→ failed  └─→ expired └─→ expired (then destroy)
destroying → destroy_failed (retry on every desk sweep; never show "destroyed")
```

Sweep runs on a dedicated background thread inside `mm-desk` with per-room locking (and never blocks incoming HTTP requests).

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
