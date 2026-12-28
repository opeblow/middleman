0001-layout-and-lifecycle-corrections.md

# Decision 0001 — Folder layout and lifecycle corrections

## Context
The PRD section 6.1 proposed a flat `desk/`/`room/`/`shared/` layout with shell scripts. Ope mandated the `src/` layout in the project structure note instead, which replaces PRD section 6.1.

## Corrections (recorded here; applied to docs/PRD.md)

1. **Room lifecycle.** A room never destroys itself and has no Sprites access. The desk sends `DELETE /v1/sprites/{name}`, then `GET /v1/sprites/{name}` and treats a 404 on that GET as "destroyed". `DESTROY.md`/destroy logic lives in `desk/rooms.py`, never in `room/`.
2. **`POST /api/hear` auth.** Requires a valid ticket for that room and role, exactly like `/api/seal`. Limited to 5 calls per role. Request bodies over 2 MB are rejected before reading. Covered by unit tests.
3. **Fly account timing.** "Create the Fly account last" means create it just before STEP 2 spikes (after WorkOS, Box, Pinecone, Deepgram accounts). The Sprites free plan has a 7-day $1 credit, so do not create the account until ready to build.
4. **`ROOM_KEY`.** Allowed on a room Sprite: random per-room signing secret, not a service key. Never logged. Deleted from the desk database once the room is destroyed.

## Layout change vs PRD 6.1
| PRD 6.1 item | Adopted |
|---|---|
| `desk/ server.py auth.py rooms.py sprites_client.py box_client.py tts.py db.py` | `src/middleman/desk/` (same files, plus `services.py`, `repository.py`) |
| `room/ server.py speech.py amounts.py conditions.py rules.py state.py` | `src/middleman/room/` |
| `shared/ gateway.py tickets.py http.py` | `src/middleman/security/` (tickets/signatures/sessions/CSRF) + `src/middleman/adapters/` (one per external service) |
| `scripts/*.sh` | `scripts/tasks.py`, `deploy_desk.py`, `seed_pinecone.py`, `destroy_rooms.py` |
| `config.example.env` | `.env.example` (names only) |

## Rule additions
- `domain/` imports nothing from `adapters`, `desk` or `room`. Desk and room never import each other.
- Outside services reached only through `adapters/`, so tests swap in fakes.
- Route handlers thin; logic in services or domain.
- snake_case Python; kebab-case CSS/JS/assets.
