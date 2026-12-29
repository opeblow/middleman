# Security — The Middleman

Threat model, controls, and honest limits. Mirrors `docs/PRD.md` section 9.
This file describes what the code actually does today (local fakes + the same
code paths on real adapters). Anything not verified against a live service is
marked **unverified**; see `docs/SETUP.md` for the spike gate.

## 1. What the product protects

Two strangers (A and B) each hold a private limit (an amount and/or conditions).
The Middleman learns only whether the limits overlap. It is designed so that:

- Each party's limit is sealed separately and never sent to the other party.
- The desk never receives, stores, or logs either party's amount or condition text.
- The verdict is a single outcome shared back to both parties.

The secret that makes this work is the per-room key (`ROOM_KEY`), which signs
tickets and the verdict and lives on the room Sprite and (while active) in the
desk database.

## 2. Assets and trust boundaries

| Asset | Where it lives | Who can reach it |
|---|---|---|
| A's/B's limit (amount, conditions) | Room memory/state (`state.json` on the room Sprite) | The room, its holder's ticket |
| `ROOM_KEY` | Room Sprite config/env + desk DB (while active) | Desk, room; **the Fly operator** |
| Invite (128-bit) | Desk DB as SHA-256 hash; in URL to B once | A (creator), then B |
| Session cookie | Desk client | The desk |
| Verdict outcome | Desk DB + room | Both parties (via ticket) |
| Audio, transcript, condition text | Room memory; Deepgram/Pinecone | The room; third-party processors |

Trust boundaries:

- **Browser → room:** a signed ticket (HMAC) for one room + one role. Nothing else.
- **Room → desk:** a signed verdict body (HMAC with `ROOM_KEY`). The desk trusts
  only the outcome string, never any amount.
- **Desk → room:** files, env (`ROOM_KEY`, mode, role), and the gateway URLs.
  The desk never sends a limit to the room.
- **Outside services:** reached only through `adapters/` (Deepgram, Pinecone,
  Box, WorkOS, Sprites), each via its Sprites connector gateway. Tests swap in
  fakes (`tests/fakes/`).

## 3. Controls (implemented)

| Control | Implementation | Notes |
|---|---|---|
| Session cookie flags | `security/sessions.py` `cookie_header`: `HttpOnly; SameSite=Lax; Secure` (Secure in real mode) + HMAC-signed session, 7-day TTL | Stateless signed cookie; logout sets `Max-Age=0` |
| CSRF on POSTs | `security/csrf.py`: token = `HMAC(secret, 'csrf:'+user)`; verified on form **body** (logout) and `X-CSRF-Token` header (JSON writes) with constant-time compare | Fixed so logout reads the form body, not the URL query |
| OAuth `state` | `_login`/`_callback` in `desk/routes.py`: random state stored server-side, single-use (`pop`), PKCE S256 verifier exchanged at the WorkOS token endpoint with **no client secret** | In-memory store — see limits |
| PKCE, no client secret | `spikes/spike_workos.py`; desk `_callback` exchanges code + verifier | No `WORKOS_CLIENT_SECRET` used or accepted |
| 128-bit invite | `secrets.token_hex(16)` (128 bits) in `desk/services.py`; stored as SHA-256 (`invite_hash`) | Single use: B's `b_user` is set; a second different B is rejected |
| B ≠ A | `desk/services.py` `join` rejects `user == a_user` | Also enforced by roles |
| Escape all user text | `escape()` on all reflected values in HTML (`_create_page`, room page, fake-login) | User names/labels are HTML-escaped |
| Audio capped, never on disk | Room `/api/hear` rejects `Content-Length > MAX_AUDIO_BYTES + slack` with 413 before reading; audio passed in memory to the Deepgram adapter | Not written to disk |
| Request bodies not logged | No request-body logging in desk or room; only status/errors | Secrets and limits not logged |
| One seal per role | Ticket nonce in `used_nonces`; per-side `sealed` flag; repeat seal → 409 | Also 5 `/api/hear` calls per role (429) |
| Ticket integrity | HMAC-SHA256 ticket, 15-min TTL, bound to room/role/user/nonce | Tampered/expired → 401; wrong room → 403 |
| Verdict integrity | Room signs body with `ROOM_KEY`; desk verifies HMAC before storing | Bad signature → 401; unknown outcome → 400 |
| Room key handling | 32 random bytes per room; sent to room via config/env; **cleared from desk DB (`room_key=''`) on destroy** | Never logged |
| Destroy before "gone" | Desk `DELETE` sprite then `GET`; only a 404 on that GET sets destroyed | Never claim destroyed otherwise |
| Fake login confined to dev | `/auth/fake-login` and `/auth/login` fake path only when `MM_MODE=fake`; `secure_cookies` also only in real mode | In `MM_MODE=real` these routes are absent |
| Limits stay browser→room | Desk never receives amounts/transcripts; only the signed outcome is stored | Secrecy test asserts this (see §7) |

## 4. Honest limits (say these publicly — do not claim more)

From `docs/PRD.md` section 9, restated:

- **The other party never sees your limit.** True by design: limits are sealed
  separately and only the outcome crosses to the other side. It is a design
  property, not a guarantee against a compromised room.
- **The operator of this Fly account could read a room before it is destroyed.**
  `ROOM_KEY` and the room state exist on the desk/room while a room is active,
  and the desk holds the room key until destroy. Anyone with access to the Fly
  account, the desk host, or the room Sprite during its life could in principle
  read a room. Destroy promptly and do not leave rooms live.
- **Deepgram processes your audio and Pinecone processes condition text under
  their own policies.** Both are third parties; their retention is not ours to
  control. Audio is sent only after the ticket is valid and only within the
  per-role call cap.
- **One yes/no answer still tells you something:** whether the other party's
  limit is above or below yours (for Mistletoe, mutual vs not). A single bit
  leaks relative position even without the exact number.

Additional operational limits:

- **OAuth state is in-memory** (`ctx.oauth`). Pending logins are lost on desk
  restart and are not shared across multiple desk processes. Fine for the
  single-instance demo; not for horizontal scaling.
- **The session is a signed cookie, not a server-side revocation list.** Logging
  out clears the browser cookie, but a token copied earlier remains valid until
  its 7-day expiry unless the desk secret changes. For a disposable demo this is
  acceptable; it is not a bank-grade revocation model.
- **The desk secret (`MM_SECRET`) is a single HMAC key.** If it leaks, session
  and CSRF tokens are forgeable. Keep it out of git, logs, and Sprite env dumps.
- **Real-mode integration is unverified until the spikes run.** The code paths
  for Sprites/WorkOS/Deepgram/Pinecone/Box connectors are implemented and
  faked identically, but they have not been proven against live services yet
  (see `docs/SETUP.md` Dec 30 checklist). Treat every **unverified** marker there
  as "not proven", not "working".
- **The desk is single-instance and SQLite-backed.** No migration/locking story
  beyond a thread lock; intended for a demo, not concurrent multi-instance use.

## 5. What is deliberately not done

- No server-side session store, no password storage (WorkOS handles identity).
- No rate limiting beyond the room's 5-hear cap and the desk's 2-active-room cap.
  A determined client can still create rooms up to that cap.
- No encryption at rest beyond platform defaults; the desk SQLite file and room
  `state.json` are plaintext on disk while active.
- No MFA, no device binding, no audit log of decisions.

## 6. Secrets handling

- Secrets come from env (`MM_SECRET`, `WORKOS_CLIENT_ID`, gateway URLs, sponsor
  keys pasted into the Fly dashboard connectors). No key or token is in code,
  git, logs, or a Sprite env file that is logged.
- Sponsor keys live in the Fly dashboard connectors (encrypted by Sprites), not
  in the desk. The desk reaches them via the gateway, so the desk never holds
  the upstream key either.
- `.env.example` contains names/placeholders only. Real values stay local or in
  the dashboard.

## 7. How secrecy is tested

`tests/integration/test_flow.py::test_full_flow_with_fakes_and_secrecy` seals
amounts 8675309 and 7654321, then asserts:

- neither amount appears in the receipt,
- neither appears in `desk.db` bytes,
- neither appears in any desk response or `/api/seal` request body recorded.

This is the executable form of "the desk never sees the limits". It runs against
fakes; it must still pass when real adapters are swapped in (same desks/rooms
code path).

## 8. Pre-deploy security checklist

- [ ] `MM_MODE=real` on the deployed desk (so fake login is disabled and cookies
      are `Secure`).
- [ ] Strong random `MM_SECRET` set only in the Sprite environment, not logged.
- [ ] WorkOS redirect URI exactly `<desk-url>/auth/callback`; no client secret.
- [ ] Connector access policies limited to name prefixes (`mm-desk` for desk,
      `mm-` where rooms need them) and allowed endpoints; deny-by-default.
- [ ] Destroy any test room after each run; confirm `GET` returns 404 before
      calling a room destroyed.
- [ ] Re-run `ruff`, `mypy`, and the full test suite (including the secrecy
      test) before submission.
- [ ] Confirm no keys/tokens in git history or the working tree (`git grep` for
      known key prefixes).