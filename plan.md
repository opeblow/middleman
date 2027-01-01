# Audit Remediation & `/tests` Verification Page Plan — The Middleman

This plan documents every issue identified in the audit of `opeblow/middleman` (commit `10bb065`), the concrete fixes to apply, and the design for the new public `/tests` route documenting automated checks, live sponsor verification status, and audit remediation.

> **Constraints preserved across all work**
> - Zero third-party runtime dependencies (Python 3.11+ standard library only).
> - Strict `mypy src`, `ruff check`, and `ruff format --check` stay 100% clean.
> - No false "verified live" claims — live sponsor statuses stay strictly evidence-backed.
> - Backward compatibility with existing unit, integration, and deployment contracts.

---

## 1. Issue Register & Remediation Plan

### High Severity (Security, Privacy & Live Reliability)

| ID | Issue | Location | Fix |
|---|---|---|---|
| **H-01** | **Unauthenticated post-destroy verdict oracle:** After a room is destroyed (`destroyed_at IS NOT NULL`) and `room_key` is erased, `verdict()` checks `row.outcome == outcome` before signature verification and returns `200` vs `409`, allowing any unauthenticated caller with `room_id` to deduce the private outcome. | `src/middleman/desk/services.py` | Stop comparing `outcome` without authentication. Store a salted/keyed `verdict_mac` (or keep `room_key` until verdict replay window closes, or require a valid `X-Signature` against a stored verification digest) — cleanest fix: compute and store `verdict_digest = HMAC(room_key, canonical_verdict_body)` (or retain signature verification via `verdict_sig`) before erasing `room_key`, and verify `hmac.compare_digest(signature, stored_sig)` on post-destroy replays; reject all invalid/missing signatures with `401` so no outcome leaks. |
| **H-02** | **Synchronous `sweep()` on every HTTP request + unserialized `destroy_room()` storm:** `DeskHandler._dispatch()` runs `ctx.service.sweep()` synchronously on every request (including `/health` and `/static/*`). `destroy_room()` sleeps up to 30s in a polling loop without per-room locking, so 1.5s browser polls on `'deciding'` rooms spawn concurrent destroy storms, and any `'destroy_failed'` room stalls every HTTP request to the desk for 30s. | `src/middleman/desk/routes.py`, `src/middleman/desk/services.py`, `src/middleman/desk/server.py` | 1. Add per-room locking (`_destroy_locks`) and cooldown/backoff so a room is never destroyed concurrently from two threads.<br>2. Remove synchronous `ctx.service.sweep()` from `_dispatch()` (and `get_room()`). Instead, run a single daemon background sweeper thread from `DeskService` / `make_server` (plus keep `service.sweep()` callable synchronously in unit tests).<br>3. Trigger async post-verdict cleanup via a single worker/thread instead of blocking HTTP handlers. |
| **H-03** | **Room self-destructs mid-verdict callback:** `RoomHandler._seal()` invokes `report_if_ready()` synchronously in the POST handler thread (10s timeout), while `DeskService.verdict()` synchronously uploads the receipt to Box and calls `destroy_room()` (up to 30s), killing the calling Sprite before it gets `200 OK` or forcing timeout retries. | `src/middleman/desk/services.py`, `src/middleman/room/routes.py` | 1. In `DeskService.verdict()`, persist `outcome` and set `status='deciding'`, schedule receipt upload + room destruction asynchronously on a background thread (with a small grace delay or immediate async dispatch), and return `200` immediately.<br>2. In `RoomHandler._seal()`, dispatch `service.report_if_ready()` on a daemon thread after flushing the HTTP response so Party B's browser never hangs waiting on callback retries. |
| **H-04** | **Broken real-mode Box adapter (`folder_id=''`) & silent failures:** `RealBoxAdapter(config.box_gateway)` leaves `folder_id=''`, sending `{"parent": {"id": ""}}` to Box (which rejects empty parent IDs; root folder is `"0"`). `BOX_RECEIPTS_FOLDER_ID` is documented in `docs/SETUP.md` but ignored in `config.py`. `_try_upload_receipt()` swallows all exceptions with zero logging. | `src/middleman/config.py`, `src/middleman/adapters/box.py`, `src/middleman/adapters/factory.py`, `src/middleman/desk/services.py`, `.env.example` | 1. Add `box_folder_id: str = '0'` to `Config` (reading `BOX_RECEIPTS_FOLDER_ID`, defaulting to `'0'`).<br>2. Pass `config.box_folder_id` into `RealBoxAdapter` in `factory.py`, and default `BoxAdapter.__init__(..., folder_id='0')`.<br>3. Log sanitized failure status/type in `_try_upload_receipt()` (never secrets or amounts). |

---

### Medium Severity (Security Hardening, Domain Correctness & UX)

| ID | Issue | Location | Fix |
|---|---|---|---|
| **M-01** | **Unvalidated `Content-Length` in three handlers:** `_hear()`, `/auth/logout`, and `_fake_login_post()` call `int(Content-Length)` directly without `ValueError` or `< 0` checks (`rfile.read(-1)` reads unboundedly), and `/auth/logout` has no max body size. | `src/middleman/room/routes.py`, `src/middleman/desk/routes.py` | Route all three handlers through `http_util.read_body(self, limit)` (`MAX_AUDIO_BYTES` for `_hear`, `MAX_JSON_BYTES` for logout and fake login). |
| **M-02** | **Static CSRF token, backslash open-redirect, unbounded OAuth map:** `csrf_token(user, secret)` has no per-session binding; `_login()` allows `next=/\evil.com`; `ctx.oauth` grows unboundedly under abuse. | `src/middleman/security/sessions.py`, `src/middleman/security/csrf.py`, `src/middleman/desk/routes.py` | 1. Include a per-session random `sid` in signed session cookies (backward-compatible or clean session field) and bind CSRF token to `(user, sid)` (or keep helper compatible with unit tests while binding in routes via session token/nonce).<br>2. Reject `next` values containing `\`, control chars (`\r`, `\n`), or anything failing `urlsplit(nxt)` with empty `scheme` and `netloc` and leading `/`.<br>3. Cap `ctx.oauth` size (e.g., max 1,000 pending entries, evicting oldest/expired). |
| **M-03** | **Domain parsing & condition bugs:** `parse_amount('4.1 million')` returns `4099999` due to `float` truncation; spoken word amounts fail when followed by condition phrases (`"eight hundred thousand and no pets"`); malformed commas (`"850,00"`) silently strip; `conditions.py` has `' toilets'` and `' NEPA'` with leading spaces. | `src/middleman/domain/amounts.py`, `src/middleman/domain/conditions.py` | 1. Use `decimal.Decimal` for scaled decimal multiplication (exact integer conversion, rejecting fractional naira results only when non-integer after scaling).<br>2. Fix word-number parsing to stop cleanly at trailing non-number phrases once a valid number phrase is parsed (instead of returning `None`), while still detecting multiple/ambiguous numbers.<br>3. Validate thousand-grouping commas (`^\d{1,3}(,\d{3})+$` when commas are present).<br>4. Trim leading spaces in `conditions.py` (`'toilets'`, `'NEPA'`) and add a unit test asserting no condition ID or phrase has leading/trailing whitespace. |
| **M-04** | **Status inconsistency & invite memory leak:** `ACTIVE_STATUSES` in `repository.py` omits `'destroy_failed'` while `DeskService.active_room()` includes it; `DeskService.invites` is never pruned after rooms close/destroy. | `src/middleman/desk/repository.py`, `src/middleman/desk/services.py` | Align `active_room()` and `ACTIVE_STATUSES` semantics cleanly (treat `destroy_failed` consistently or allow recovery/cancel cleanly), and prune `self.invites` entries whenever a room is destroyed, cancelled, failed, or joined. |
| **M-05** | **1.43 MB inline room HTML, 23-file room spawn bloat, DOM bugs:** Every room spawn uploads 1.07 MB of `speak.webp`/`speak.png` and every `GET /?t=...` base64-inlines both into the HTML; `createTextNode(' ' + esc(c.label) + ' ')` double-escapes labels; `_room_page` polling clobbers `#invite` DOM every 1.5s and resets `verdictAudio`. | `src/middleman/desk/bundle.py`, `src/middleman/room/routes.py`, `src/middleman/desk/routes.py` | 1. Serve room artwork from `/static/assets/...` on the desk (or serve static route on room without base64-inlining both files on every render; update `bundle.py` and CSP `img-src` as appropriate, keeping `room_files` minimal and fast).<br>2. Remove `esc(...)` inside `document.createTextNode(...)` in `room/routes.py`.<br>3. In `_room_page`, render the invite box and verdict controls once (only update when state transitions) instead of overwriting `innerHTML` on every 1.5s poll tick. |

---

### Low Severity (Repo Hygiene, Dead Code & Doc Accuracy)

| ID | Issue | Location | Fix |
|---|---|---|---|
| **L-01** | **Tracked runtime DB/JSON state:** `local_state/` (`browser-demo.db`, `browser-demo-final.db`, `mm-room-*.json`) is committed to git and missing from `.gitignore`. | `.gitignore`, `local_state/` | Add `local_state/` to `.gitignore` and remove tracked files from git (`git rm -r --cached local_state` or remove local runtime artifacts cleanly). |
| **L-02** | **Dead frontend templates & CSS:** 8 unreferenced files in `src/middleman/web/` (`gone.html`, `speak.html`, `verdict.html`, `base.css`, `gone.css`, `hero.css`, `speak.css`, `verdict.css`). | `src/middleman/web/` | Remove unused templates and stylesheets so `deploy_desk.py` uploads a clean, minimal bundle. |
| **L-03** | **Stub `destroy_rooms.py`:** Currently only prints `would destroy:` without a real `--apply` execution path. | `scripts/destroy_rooms.py` | Keep dry-run as default safety behavior, and add an explicit `--apply` flag that calls `SpritesAdapter.destroy_room()` + confirms `404` and updates SQLite. |
| **L-04** | **Doc drift:** Contradictions across `README.md`, `SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/SETUP.md` (room SQLite vs `state.json`, `ROOM_KEY` location, Pinecone status, Sprites token scope, `BOX_RECEIPTS_FOLDER_ID`). | `README.md`, `SECURITY.md`, `docs/ARCHITECTURE.md`, `docs/SETUP.md` | Reconcile all four docs so every claim matches the actual code and evidence; add a link to `/tests` in `README.md`. |

---

## 2. New Public `/tests` Verification & Audit Page

### Goals
Provide a transparent, judge- and developer-friendly public page on the Desk (`GET /tests`, plus machine-readable `GET /api/tests`) that documents:
1. **Overall Verification Summary:** Pass / fail / skipped / not-verified-live counts at a glance, commit SHA, Python version, and timestamp of the latest generated report.
2. **Automated Checks & Test Suites:**
   - `pytest tests/unit` (per-file pass/fail counts and test cases)
   - `pytest tests/integration` (per-file pass/fail counts — clearly noting sandbox/environment constraints if any suite could not execute, or full pass results when run with loopback enabled)
   - `pytest tests/e2e` (Playwright visual/two-browser status)
   - Static checks: `mypy src` (strict) and `ruff check` / `ruff format --check`
3. **Live Sponsor & Deployment Matrix:** Honest, evidence-backed table for Fly.io Sprites (Desk + Disposable Room + 404 verification), WorkOS AuthKit, Deepgram, Pinecone, and Box — showing **Pass**, **Partial**, or **Not yet verified live** with concrete evidence citations.
4. **Audit Findings & Remediation Tracker:** Full list of all audit findings (`H-01`–`H-04`, `M-01`–`M-05`, `L-01`–`L-04`) showing severity, description, affected files, and current status (`Fixed` / `Open`) with links to tests that verify each fix.

### Technical Design (Stdlib-Only, Deploy-Safe)
- **Report artifact:** `src/middleman/web/data/test_report.json` (bundled automatically into `mm-desk` by `scripts/deploy_desk.py`, which uploads all files under `src/middleman/`).
- **Generator script:** `scripts/generate_test_report.py`
  - Runs `pytest` (using `--junitxml` or JSON/stdout parsing — stdlib `xml.etree.ElementTree` parses JUnit XML cleanly with zero extra dependencies!), `mypy src`, `ruff check`, and `ruff format --check`.
  - Combines automated check results with the curated live-verification evidence and audit issue register into `src/middleman/web/data/test_report.json`.
  - Supports `--no-run` or targeted flags if needed, and prints a concise summary.
- **Desk routes (`src/middleman/desk/routes.py`):**
  - `GET /tests` — renders `src/middleman/web/templates/tests.html` server-side (or hydrated cleanly from embedded escaped data / `/api/tests`) using Middleman's existing visual design system (`tokens.css` + a dedicated `src/middleman/web/static/css/tests.css`), with status pills (`PASS`, `FAIL`, `PARTIAL`, `PENDING`, `FIXED`), filter buttons (All / Automated / Live / Audit), and full mobile responsiveness.
  - `GET /api/tests` — returns `test_report.json` with `application/json; charset=utf-8` and standard security headers.
- **Navigation:** Add a subtle `Tests & Audit` link in the landing page navigation/footer ([hero.html](file:///Users/olathepavilion/Desktop/Fly/middleman/src/middleman/web/templates/hero.html)) so anyone visiting the Desk can inspect verification status in one click.

---

## 3. Execution Order

1. **Phase 1 — Core Security & Lifecycle Fixes (`H-01` to `H-04`, `M-01`, `M-02`, `M-04`):**
   - Fix verdict oracle, async background sweeper + per-room destroy lock, non-blocking verdict callback, Box `folder_id` config, `read_body()` enforcement, CSRF session binding, `next` redirect hardening, `ctx.oauth` cap, invite pruning, and status alignment.
2. **Phase 2 — Domain, Performance & UI Fixes (`M-03`, `M-05`):**
   - Fix `Decimal` parsing & comma validation in `amounts.py`, whitespace typos in `conditions.py`, room asset bundling/inlining overhead, double-escaping in `room/routes.py`, and `_room_page` polling clobber.
3. **Phase 3 — Hygiene & Docs (`L-01` to `L-04`):**
   - Clean up `local_state/` tracking & `.gitignore`, remove unused templates/CSS, add `--apply` to `scripts/destroy_rooms.py`, and align `README.md`, `SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/SETUP.md`.
4. **Phase 4 — `/tests` Route, Report Generator & Regression Tests:**
   - Add targeted unit & integration tests for every fixed issue (`H-01`–`M-05`).
   - Build `scripts/generate_test_report.py`, `GET /tests`, `GET /api/tests`, `tests.html`, and `tests.css`.
   - Run the full test suite (`pytest`, `mypy`, `ruff`), regenerate `test_report.json` with real results, and verify `/tests` renders cleanly.

---

## 4. Verification Criteria

- Every high and medium issue has a dedicated automated regression test.
- `python -m pytest tests/unit tests/integration -q` passes 100% (running outside loopback-restricted sandbox if needed so integration tests execute fully).
- `python -m mypy src` passes with 0 errors.
- `python -m ruff check src tests scripts && python -m ruff format --check src tests scripts` passes with 0 issues.
- `GET /tests` returns HTTP `200` with security headers, valid HTML, accurate pass/fail counts, live sponsor table, and audit remediation table; `GET /api/tests` returns valid JSON matching the generated report.
