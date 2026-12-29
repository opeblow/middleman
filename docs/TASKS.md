# Tasks — The Middleman

Checkboxes with an acceptance test for each. Update as work progresses.

## STEP 1 — project files

- [x] PRD.md moved to docs/PRD.md and updated with corrections
  - Acceptance: docs/PRD.md exists; root PRD.md gone; section 6.1 references docs/decisions/0001-*.md
- [x] docs/decisions/0001-layout-and-lifecycle-corrections.md recorded
  - Acceptance: four corrections (room delete via desk; /api/hear ticket + 5 calls + 2 MB; Fly account timing; ROOM_KEY handling) present
- [x] docs/SETUP.md written (Sprites 1; no fly apps/secrets/fly.dev; spikes use api.sprites.dev gateway)
  - Acceptance: numbered steps for Fly, WorkOS, Box, Pinecone, Deepgram; each connector has access policy + endpoint allow-list; Fly account last; [OPE] marks; common errors table
- [x] docs/ARCHITECTURE.md written
  - Acceptance: Mermaid sequence diagrams for create, seal, verdict, destroy; state machine; data model; trust boundaries
- [ ] docs/SECURITY.md written
  - Acceptance: threat model, controls, honest limits per PRD section 9
    - NOTE: file does not exist yet; next docs task.
- [ ] README.md, .env.example, .gitignore, LICENSE (MIT), AGENTS.md written
- [ ] pyproject.toml written (pytest, ruff, mypy, Playwright as dev deps; stdlib runtime)
- [ ] .github/workflows/ci.yml written (lint, type check, unit + integration tests)
- [ ] TASKS.md written
  - Acceptance: every checkbox has an acceptance test

## STEP 2 — spikes (gate: all green or propose fallback + ask)

- [ ] Spike: sprites-api connector creates, writes to, starts and deletes a Sprite
  - Acceptance: real output; POST /v1/sprites, PUT fs/write, PUT service, DELETE, GET→404 all verified
- [ ] Spike: Deepgram, Pinecone, Box each answer through their connector from inside a Sprite
  - Acceptance: real output from each sponsor inside a Sprite
- [ ] Spike: WorkOS AuthKit login with PKCE and no client secret
  - Acceptance: real login flow completes; no client secret in code

## M1 — domain and security code, test-first

- [x] domain/amounts.py: parse integers in naira (30+ cases), range 1–10^12, no floats
  - Acceptance: tests/unit/test_amounts.py passes all cases
- [x] domain/rules.py: pure overlap/conflict/outcome function
  - Acceptance: tests/unit/test_rules.py passes (equal limits overlap, no reasons)
- [x] domain/conditions.py: fixed list per mode with id/label/phrases/stance
  - Acceptance: tests/unit/test_conditions.py passes
- [x] security/tickets.py: base64url(json) . HMAC_SHA256, expiry, single use, tamper detection
  - Acceptance: tests/unit/test_security.py passes (expiry and tampering)
- [x] security/signatures.py + sessions + CSRF
  - Acceptance: tests/unit/test_security.py passes

## M2 — designed screens, passing test_visual.py

- [ ] web/templates/hero.html, speak.html, verdict.html, gone.html match reference HTML exactly
- [ ] web/static/css/tokens.css, base.css, one file per screen
- [ ] fonts self-hosted Inter + Inter Display (woff2, Regular/Medium/SemiBold; Display SemiBold/Black)
- [ ] assets copied from design-kit/assets (hero/speak/verdict/gone .webp + .png stills)
- [ ] tests/e2e/test_visual.py passes at 1440×900 reduced motion; pixel diff ≤2%; DOM positions/fonts/sizes/colours within 2px; 390×844 no scroll/overlap; assets load, no console errors
  - Acceptance: test run shows numbers, not claims

## M3 — desk and room with typed input, running locally against fakes

- [x] adapters/ fakes for sprites, box, deepgram, pinecone, workos
  - Acceptance: tests/fakes/ usable by unit and integration tests
- [x] desk/server.py, desk/routes.py, desk/services.py, desk/repository.py
- [x] room/server.py, room/routes.py, room/services.py, room/state.py
- [x] Integration: create → seal A → seal B → verdict → destroy with fakes
  - Acceptance: tests/integration/test_flow.py passes; secrecy test (amounts absent from desk DB/logs/receipt/responses)

## M4 — room lifecycle on real Sprites, including destroy and 404 check

- [ ] Desk creates real Sprite, writes files, starts service, polls /health
- [ ] Desk DELETEs Sprite, GETs it, asserts 404 before showing "destroyed"
- [ ] Acceptance: tests/integration/test_lifecycle.py passes against real or stubbed Sprites

## M5 — WorkOS sign-in

- [ ] desk/auth.py: AuthKit login, PKCE, no client secret, callback, logout
  - Acceptance: signed-out users cannot create or join a room; local login flow works

## M6 — Deepgram speech, Pinecone suggestions, Box receipt

- [ ] adapters/deepgram.py: STT and TTS; audio capped 2 MB, never written to disk
- [ ] adapters/pinecone.py: fixed condition list only; user text never stored
- [ ] adapters/box.py: upload receipt, desk streams it; no numbers in receipt
  - Acceptance: all four sponsors live; secrecy test still passes

## M7 — mobile, reduced motion, Mistletoe mode

- [ ] Below 900px: single column, no horizontal scroll at 360px
- [ ] prefers-reduced-motion shows PNG stills; blink < 3/s off with reduced motion
- [ ] Mistletoe mode: gaudy theme on its own pages only (red/green/cream, fairy lights, mistletoe checkboxes)

## M8 — docs and submission

- [ ] docs/DEMO.md: 90-second script
- [ ] docs/SUBMISSION.md: one/two-sentence description + social post tagging @flydotio
- [ ] README updated with demo link and run instructions
- [ ] Video recorded before credit expires (~4 Jan)
