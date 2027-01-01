# Final security and operations review (MIDDLEMAN-003)

Scope: the combined system after the Steward, the hero, the room-page machine and the hypothetical framing. Evidence classes: **F** fake-adapter test,
**L** real Chrome locally, **U** unverified live. Nothing here touched a live service.

## 1. Leakage and inference

| Channel | Verdict | Evidence |
|---|---|---|
| Limits in desk DB, logs, receipt, desk responses | none | secrecy tests **F** |
| Limits in the new `journal` | none by construction: event kinds are a fixed list; `detail` is a seal count or "Will retry in N s." capped at 120 chars | `test_journal_tells_the_whole_story_and_holds_no_secret` **F** |
| Room key / invite in journal or status | none; asserted | same test **F** |
| Room entry page now inlines `machine.js/css` | static code, no per-user data except the room id already in the URL | reviewed |
| Free-text suggestions | matched locally; Pinecone only on an explicit tick; amounts stripped, names and places are **not** (UI says so) | `test_default_typing_never_calls_pinecone` **F** |
| Repeated probing (binary search on a counterpart's limit) | bounded, **not prevented**: 2 decided rooms per pair per topic per 24 h, 4 per pair across topics, 4 per account per topic | `test_pair_limit.py` **F**. A user with many cooperating counterparties still gains one bit per room. |
| Timing | the journal shows when seals arrived, which both parties can already see in the lifecycle | accepted |

## 2. Currency, period, topics

A room is created with one unit (e.g. `USD/year`), stored in the desk row, the room config and the entry page, and both parties see it. The rules
never compare across units because there is one room per unit. Rent/price/mistletoe have their own units. `test_units*.py` **F**.

## 3. Connector data minimisation

| Connector | What leaves | Notes |
|---|---|---|
| Box | a 5-line text receipt: room id, mode, outcome (one bit), created/decided times. **No user identity, no limit.** | owner of the Box folder sees outcomes and timestamps |
| Deepgram | only what a user chooses to speak/hear; audio capped 2 MB, never written to disk | optional |
| Pinecone | typed text, amounts removed, **only** if the user ticks the box | optional |
| WorkOS | sign-in (not a Sprites connector) | required for real accounts |
| Sprites API | create/delete/get of `mm-room-*` with a 30-day prefix-limited token | token only on `mm-desk` |

## 4. Restart, creation, cleanup, destruction

- Restart: the journal, failure counts and `destroy_failed` rows survive; the backoff is computed from the journal so a restart neither forgets nor hammers. **F**
- Creation failure: cleaned and marked `failed` only if the Sprite is verifiably gone; otherwise kept on the retry list. **F**
- Unattended cleanup now exists (Steward). Before this mission it depended on a visitor. **F**
- Expiry is bounded for `waiting_*` **and** `deciding` (a regression I introduced and fixed during this mission; now tested).
- "Gone" is shown only on a 404 from the Sprites API. **The API's live behaviour is unverified (U).** A 404 means the resource no longer exists
  for API clients; it is **not** proof of physical erasure, and nothing in the product claims it is.

## 5. Honest claims (audited against the UI, README, receipt and submission)

Allowed: the desk never stores limits; one bit leaves the room; "gone" only on a confirmed 404; repeats are capped; suggestions are local by default.
Forbidden and absent: end-to-end encrypted, zero-knowledge, irreversible deletion, "the operator cannot see".
The $14,000 card is now labelled **"A HYPOTHETICAL · not a prediction, not a statistic"**, prefixed "Make-believe:", states its assumption, and the page says real recruiters vary.

## 6. Deployment, rollback, spend, config

- **Rollback**: before deploying, copy the desk DB (`cp desk.db desk.db.bak` on `mm-desk`; `MM_DB_PATH`). New schema is additive (a `journal` table, `sealed_count`, `unit`); older code ignores them, so
  redeploying the previous commit (`90c993a`) with the same DB works. Restore the `.bak` only if the DB is corrupted.
- **Spend**: free plan; at most two rooms at once; the Steward makes **no** Sprites API call while idle (it only reads SQLite), and calls only when a room needs action.
  No always-on room Sprite. Nothing in the code can raise a plan.
- **Runtime config on the desk**: `MM_SECRET`, WorkOS client id/URL, three gateway URLs, `DESK_URL`, `ROOM_BASE_URL`, `MM_DB_PATH`. No provider key. The Sprites token is a file on the desk (mode 600), not an env var.
- **Rooms receive**: `ROOM_KEY`, `ROOM_ID`, mode, roles, unit, `DESK_URL`, gateway URLs. Never the Sprites token (asserted **F**).
- **Accepted risk**: the room key lives in the desk DB until destruction is confirmed and on the room disk. Operator trust, stated in the receipt.
- **Scale note**: the Steward scans the room table each tick; finished rooms are skipped before any further query. Fine for a hackathon, not for thousands of active rooms.
