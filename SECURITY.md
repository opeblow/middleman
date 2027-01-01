# Security notes

This document describes the current prototype and its limitations. It is not a security certification or a claim of production readiness. The architecture and code are still being developed; the properties below are verified only to the extent noted.

## Design and data flow

- A participant's amount or Mistletoe answer is submitted from the browser to a room service. The room stores sealed responses in its state file while active and computes the outcome.
- The desk handles authentication, room metadata, invitations, and the reported outcome. Integration tests check that sample amounts do not appear in the desk database, responses, or receipt when using local fakes.
- Audio uploads go to the room and are passed to the Deepgram adapter in memory. The room endpoint rejects declared content lengths over 2 MiB. No live Deepgram processing has been verified.
- Room state and `ROOM_KEY` are not encrypted by this application. A host or account operator with access to the active Sprite or desk can potentially inspect them before deletion.
- The room is considered destroyed only after the Sprites adapter reports the resource absent. This has been tested with fakes, not against a live Sprite.

## Controls present in code

- Session cookies are signed with a per-session ID and configured with `HttpOnly` and `SameSite=Lax`; `Secure` is enabled in real mode.
- Desk POST routes validate session-bound CSRF tokens. Room tickets are signed, have an expiry, and bind room, role, and user.
- Post-destroy verdict callback replays require a matching stored verdict signature digest before comparing outcomes, preventing unauthenticated outcome probing after `ROOM_KEY` is erased.
- Invitations use random tokens and are stored as hashes in the database. Invite validation and participant assignment run in a SQLite `BEGIN IMMEDIATE` transaction, with concurrent-join coverage in the integration suite.
- The room enforces one seal per role and caps hear requests. Its in-process lock protects state-file read/modify/write operations, but it does not coordinate multiple room processes.
- The desk checks party membership before exposing room status or receipts. Creation capacity and invite joins use SQLite `BEGIN IMMEDIATE` transactions. Joining is idempotent for the assigned participant and rejects a different participant or a user already active in another room.
- HTTP responses include a Content Security Policy with `frame-ancestors 'none'`, `nosniff`, `no-referrer`, and `X-Frame-Options: DENY`. The policy permits inline script and style because some current pages use them; it is not a strict CSP.
- Request bodies are not intentionally logged by the HTTP handlers. No independent log or telemetry audit has been completed.
- The cancellation endpoint requires the creator's session and CSRF token.

## Known security gaps

- The real WorkOS, Sprites, Deepgram, Pinecone, and Box integrations have not been fully verified end-to-end live. Pinecone's real adapter is implemented against the connector gateway contract (`API_VERSION = 2026-10`) and tested with fake HTTP, pending live verification.
- Login state is held in process memory, so pending logins are lost on restart and are not shared between desk instances.
- Provider calls, callback retries, and destruction recovery need durable workflow handling. Room verdict callbacks retry in process and retry on room startup when both seals were persisted; a receipt upload is retried when a participant requests the receipt again. Neither retry path is a durable queue.
- Room creation has an in-process per-user rate cap. There are no general per-IP or provider-usage limits, abuse alerts, or production monitoring.
- The application does not provide encryption at rest, an independently audited CSP, or protections against a compromised host/operator.
- Legal and privacy compliance have not been assessed by qualified counsel.

## Reporting a vulnerability

Please do not include private limits, access tokens, or other secrets in a report. Until a private security contact is published, open a GitHub issue with a minimal description and avoid posting exploit details or sensitive data.

## Secret handling

Keep real values out of source control, logs, screenshots, command arguments, service environment, and API responses. `.env.example` contains variable names with empty values. The desk calls `https://api.sprites.dev` directly and reads its Sprites API bearer token from `/home/sprite/.mm/sprites_token`, which must have mode `600`. This token is an explicit exception to the no-token-on-Sprites rule: it exists only on `mm-desk`, expires after 30 days, and should be revoked after the event (prefix-restricted tokens were refused when connectors cover the name, so an org-wide token was used on the prototype desk). The deploy helper reads it with hidden `getpass` input and uploads it as a file; tests ensure it does not enter command arguments, service environment, error output, or room bundles. The adapter refuses a token file with broader permissions and sanitizes API error bodies. This does not protect the token from an operator or compromised `mm-desk`; rotate or revoke it if that Sprite is compromised. `ROOM_KEY` is generated per room and is supplied to both desk and room for signing; it is not isolated from the desk operator. Deepgram, Pinecone, and Box continue to use connectors; the Sprites API does not.
