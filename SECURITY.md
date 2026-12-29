# Security notes

This document describes the current prototype and its limitations. It is not a security certification or a claim of production readiness. The architecture and code are still being developed; the properties below are verified only to the extent noted.

## Design and data flow

- A participant's amount or Mistletoe answer is submitted from the browser to a room service. The room stores sealed responses in its state file while active and computes the outcome.
- The desk handles authentication, room metadata, invitations, and the reported outcome. Integration tests check that sample amounts do not appear in the desk database, responses, or receipt when using local fakes.
- Audio uploads go to the room and are passed to the Deepgram adapter in memory. The room endpoint rejects declared content lengths over 2 MiB. No live Deepgram processing has been verified.
- Room state and `ROOM_KEY` are not encrypted by this application. A host or account operator with access to the active Sprite or desk can potentially inspect them before deletion.
- The room is considered destroyed only after the Sprites adapter reports the resource absent. This has been tested with fakes, not against a live Sprite.

## Controls present in code

- Session cookies are signed and configured with `HttpOnly` and `SameSite=Lax`; `Secure` is enabled in real mode.
- Desk POST routes use CSRF validation. Room tickets are signed, have an expiry, and bind room, role, and user.
- Invitations use random tokens and are stored as hashes in the database. Joining and invite consumption have not been proven atomic under concurrent requests.
- The room enforces one seal per role and caps hear requests. Its in-process lock protects state-file read/modify/write operations, but it does not coordinate multiple room processes.
- The desk checks party membership before exposing room status or receipts. Creation capacity is reserved in a SQLite `BEGIN IMMEDIATE` transaction. The creator's active-room check is atomic; joining still needs atomic active-user and single-consumer enforcement.
- Request bodies are not intentionally logged by the HTTP handlers. No independent log or telemetry audit has been completed.
- The cancellation endpoint requires the creator's session and CSRF token.

## Known security gaps

- The real WorkOS, Sprites, Deepgram, Pinecone, and Box integrations have not been verified live. Pinecone's real adapter is explicitly unimplemented pending contract verification.
- Login state is held in process memory, so pending logins are lost on restart and are not shared between desk instances.
- Provider calls, callback retries, receipt retry, and destruction recovery need durable workflow handling. A failed receipt upload is currently swallowed and has no retry worker.
- There are no general per-user or per-IP rate limits, abuse alerts, or production monitoring.
- The application does not provide encryption at rest, an independently audited CSP, or protections against a compromised host/operator.
- Legal and privacy compliance have not been assessed by qualified counsel.

## Reporting a vulnerability

Please do not include private limits, access tokens, or other secrets in a report. Until a private security contact is published, open a GitHub issue with a minimal description and avoid posting exploit details or sensitive data.

## Secret handling

Keep real values out of source control, logs, and screenshots. `.env.example` contains variable names with empty values. In real deployments, inject secrets through the hosting environment and verify that provider connectors expose only the required endpoints. `ROOM_KEY` is generated per room and is supplied to both desk and room for signing; it is not a secret isolated from the desk operator.
