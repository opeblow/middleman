# Agent guide — The Middleman

## Summary
The Middleman is a Fly.io Hack-mas 2026 entry: two parties seal private limits into a disposable Fly.io Sprites room, learn only whether they overlap, then the room is destroyed. Python standard library runtime; plain HTML/CSS/JS; no build step.

## Stack
- Python 3 stdlib only (`ThreadingHTTPServer`, `sqlite3`, `urllib`, `hmac`)
- pytest, ruff, mypy, Playwright (dev tools, from pyproject.toml)
- WorkOS AuthKit (PKCE, no client secret), Deepgram (STT/TTS), Pinecone Starter, Box, Sprites API

## Folder map
```text
middleman/
├── docs/                        PRD.md, SETUP.md, ARCHITECTURE.md, TASKS.md, DEMO.md, SUBMISSION.md, decisions/
├── src/middleman/
│   ├── __init__.py
│   ├── domain/                  pure logic: amounts, rules, conditions, state machine (imports nothing else)
│   ├── security/                tickets, signatures, sessions, CSRF
│   ├── adapters/                one file each: sprites, box, deepgram, pinecone, workos
│   ├── desk/                    server, routes, services, repository (SQLite) — mm-desk, long-lived
│   ├── room/                    server, routes, services, state store — mm-room-<id>, disposable
│   └── web/                     templates/, static/css/, static/js/, static/assets/, static/fonts/
├── tests/                       unit/, integration/, e2e/, fakes/
├── scripts/                     tasks.py (run/test/lint/deploy), deploy_desk.py, seed_pinecone.py, destroy_rooms.py
├── spikes/                      throwaway, never imported by src
├── design-kit/                  read-only reference
└── assets/                      README logo and favicon
```

## Commands (scripts/tasks.py)
- `run` — desk + room locally against fakes
- `test` — unit + integration tests
- `lint` — ruff + mypy
- `e2e` — Playwright visual tests (test_visual.py)
- `deploy` — deploy desk to Fly

## Code conventions
- snake_case Python files; kebab-case CSS, JS and asset names
- Type hints everywhere; a test for every rule
- domain/ imports nothing from adapters, desk or room; desk and room never import each other
- Outside services only through adapters/ (tests swap in fakes)
- Route handlers thin; logic in services or domain
- Split any file approaching 250 lines
- A room Sprite receives only the files it needs, never desk code or Box/Sprites access
- No new dependency without asking. No key or token in code, command arguments, service environment, logs, or git. The Sprites API token is the explicit exception: it lives only in `/home/sprite/.mm/sprites_token` on `mm-desk`, mode `600`, limited to the `mm-` name prefix and expiring after 30 days. Rooms never receive it.

## Design rules
- Landing page matches design-kit/reference-html/hero.html exactly: CSS values, text, positions; Canvas 1440x900; background #F6F7F9; text #0C0D10; box-sizing border-box; no page scroll
- Self-hosted Inter + Inter Display woff2 (Regular, Medium, SemiBold; Display SemiBold and Black)
- Four screens: hero/landing, speak/enter, verdict, gone/destroy; below 900px follow PRD 8.7
- Reduced motion: show PNG stills

## Security rules
- HttpOnly, Secure, SameSite=Lax session cookie; CSRF on POSTs; OAuth state
- 128-bit invite, stored hashed, single use; B must differ from A; escape all user text
- Audio capped at 2 MB, never written to disk; request bodies never logged; one seal per role
- ROOM_KEY: random per-room signing secret on room Sprite only — never logged, deleted from desk DB on destroy
- No API key in any file, env var on a Sprite, log, or git
- Limits travel browser→room only; desk never receives, stores or logs them
- Never show "destroyed" unless GET on the Sprite returns 404

## Definition of done
- lint clean; mypy clean; unit + integration tests pass
- test_visual.py passes with numbers (pixel diff ≤2%, DOM within 2px, no scroll/overlap at 390×844, assets load, no console errors)
- secrecy test: amounts absent from desk DB, logs, receipt and desk responses
- 404 after destroy; two browsers, two accounts; phone width

## Working rules
- One milestone at a time. After each: lint, types, tests, show output, commit conventional message (feat:, fix:, test:, docs:), wait.
- Never invent an API; check docs/PRD.md section 15; if unconfirmable, say so and test it.
- Limits go from browser to room only. The desk never receives, stores or logs them.
- No fake data or hardcoded verdicts in the product.
- Spend nothing; no paid plan or always-on Sprite; ask before any command that could cost money or delete something.
- Cut order if late: TTS, then condition suggestions, then Mistletoe, then salary and price modes.
