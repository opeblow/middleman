> **Superseded in part by [FINAL-002.md](FINAL-002.md)** (MIDDLEMAN-002). The solo demo, lifecycle drawing, suggestion privacy and inference budget described below were rebuilt or tightened; test counts below are from the first review.

# Independent product assessment — The Middleman

Reviewer stance: principal engineer / UX director / security reviewer / hackathon judge, working on branch
`review/middleman-independent-final`. Date of review: 1 January 2027 (Hack-mas submissions close at midnight PST tonight).

## Verdict: CONDITIONAL

The product on this branch is locally strong and honest about itself. It is **not** yet
READY FOR OWNER VALIDATION, because the three claims that matter most to a Fly.io judge were never
observed live:

1. that a destroyed room really answers 404 (the only recorded live check returned **200**),
2. that room creation is reliable on the live desk (one recorded `CREATE FAILED`),
3. that at least one Sprites connector is connected and used from a live room (none verified live).

Those need about 20 minutes of the owner's time ([LIVE-QUALIFICATION.md](LIVE-QUALIFICATION.md)). Nothing in
this review touched Fly, WorkOS, Deepgram, Pinecone or Box; no money was spent, nothing was deployed.

Evidence classes used throughout: **L** locally verified (real browser, local fakes) · **F** verified with fake
adapters in tests · **P** previously reported live evidence (not re-checked) · **N** newly verified live (none) ·
**U** unverified.

---

## 1. First impression (done before reading the docs)

I ran the app locally and used it as a stranger would. ([before screenshots](screens/))

| Question | Finding |
|---|---|
| What is it? | Understood in ~3 seconds: "Two secrets in. One answer out." plus the rent/price/salary line is excellent. |
| First action | One obvious button: "Start a secret". |
| Can a judge try it alone? | **No.** `/create` demands a sign-in, then the flow needs a second person on a second account and an emailed/pasted invite link. A judge with 90 seconds would read the page, admire the envelope, and leave without ever seeing the mechanism work. |
| Memorable moment | The 3D brand art is premium, but the mechanism (a computer being born and destroyed) was invisible: the room status page was one headline and a poll loop. |
| What makes a judge abandon | The wall of "sign in → pick → invite → second browser" before any payoff. |
| Hidden defects found by using it | After a verdict, if destruction failed the page said "Deciding…" forever. Creation failure surfaced as "Desk error". A bad invite link returned raw JSON. Mobile room art overlapped the headline. |

## 2. Competitive assessment

Sources read: the official Hack-mas page (fly.io/hackmas) and the Hacksgiving page. Facts, not guesses:

- Requirements: an agent that runs on a Sprite and uses at least one Sprites connector. "Other than those two
  elements, the world is your snow globe." Submission = code link + demo + a sentence or two.
- Prizes: Grand $2,500, Second $1,500, Ugliest Sweater $1,000 (tackiest interface/design/concept), partner prizes
  from Box ($1,500), Pinecone (AirPods Pro 3), WorkOS (M5Stack StopWatch), Deepgram (Startup Program), stickers for the
  top 100. Winners announced 4–7 January.
- No published judging rubric. No Hack-mas winners exist yet. I could not find a published Hacksgiving winners list,
  so I make **no** claim about what wins, and no probabilities.
- Prior art for the mechanism: private set intersection / private overlap (for example Cursive's private-overlap
  hiring demo) reaches "learn only whether we overlap" with cryptography, and still needs a non-colluding party in
  the design I read about. I found no shipped consumer salary/rent overlap tool.

**Is there a real mechanism, or just presentation?** A real one, with a modest core. The overlap rule is a single
comparison plus need/refuse conflicts; it is not the innovation. The mechanism is *using a Sprite as a single-purpose
neutral computer with a verifiable lifespan*: born for one question, its only output is one signed bit, and its death
is confirmed by the platform. That is Sprites-native (disposable hardware-isolated computers, created and destroyed by
API) in a way few submissions will be. It is **trust-based, not cryptographic**: you trust whoever runs the desk. The
product now says so on screen instead of implying otherwise.

**Strongest potential prize lanes (no probabilities):**

| Lane | Why it fits | What could sink it |
|---|---|---|
| Grand / Second place | Clear problem, Sprites-native lifecycle, and now a judge can *experience* it in 60 seconds. | Live evidence gaps above. "Personal agent" framing is loose: there is no LLM; the README argues it acts autonomously. The two stated requirements are still met if a connector is live. |
| Box partner prize | Receipt stored after the verdict, and the product has an honest privacy receipt. | Box upload never seen live. |
| WorkOS | PKCE sign-in is real code. | Not seen live; solo demo intentionally needs no account (two-person path still uses WorkOS). |
| Pinecone | Condition suggestions from a fixed list; the new redaction makes it privacy-safe. | Retrieval is a small nicety, not core; never seen live. |
| Deepgram | Voice entry and spoken verdict. | Never seen live; voice means audio goes to a third party, which the product now discloses. Typed input is the reliable path. |
| Ugliest Sweater | — | Not a fit. The design is refined, not tacky. Mistletoe mode is festive but I did not make it gaudy to chase this. |

I added **no** integrations to inflate sponsor count.

## 3. What I changed (all on this branch)

| # | Change | Evidence |
|---|---|---|
| 1 | **Solo judge demo** at `/demo`: no account, no second person, explicitly labelled demo data. You are "Maya"; a synthetic landlord has already sealed a limit; you seal yours; the room's whole life plays out; you learn one bit. After the verdict a "Demo transparency" panel discloses the synthetic landlord's number. A second room is allowed; the third is **blocked by the inference guard**, so a judge meets the security idea by poking. Zero network requests (asserted). Rules are a JS port of the Python rules, checked against shared vectors. | L, F (4 browser tests, vectors in both languages) |
| 2 | **Lifecycle made visible and honest**: five stages (created → joined → sealed n/2 → verdict → destruction confirmed) rendered from a pure function of the desk row; "destroyed" appears only on a confirmed 404. Demo ends with "Destruction simulated, not confirmed". | L, F |
| 3 | **Distinct states**: creating, waiting for partner, sealing (count signed by the room), deciding, destroy pending, destroy failed (red, with *Retry destruction now*), destroyed, closed unused, failed. | L (browser screenshots), F |
| 4 | **Privacy receipt** on the room page and `GET /api/rooms/{id}/privacy`: revealed / never sent to desk / third parties / **not claimed** (no E2EE, no zero-knowledge, no cryptographic erasure; "404 is not a forensic wipe"). | L, F |
| 5 | **Recovery**: creation failure explained with no stuck user; expired/used/wrong invitations render a clear page with next actions; signed-out mid-room shows "Sign in again" back to the same room; retry-destroy; connection-lost retry. | L (screens), F |
| 6 | **Landing**: one secondary link "Try it solo · 60 seconds, no account". The hero CTA stays at exactly (72, 594), asserted in a test. | L |
| 7 | Room status page moved out of an inline Python string into `room.html` + `room-status.js/css`; art no longer overlaps the headline at any width (asserted 360–1440). | L |

## 4. Security and integrity audit

| # | Finding | Severity | Status |
|---|---|---|---|
| S1 | **The limit was sent to a third party.** The room passed the raw typed/transcribed text, including the amount, to Pinecone for suggestions. This contradicted "limits travel browser → room only". | High | **Fixed**: digits, currency marks and number words are stripped before any provider call (`domain/redaction.py`; 11 tests incl. a spy on the provider). Best-effort filter, not a guarantee against adversarial phrasing. Deepgram necessarily receives voice audio; disclosed, typed entry is the default. |
| S2 | **Repeated rooms binary-search the other side's limit.** Nothing stopped two accounts opening room after room. | High | **Mitigated**: same pair, same mode: 2 decided rooms per 24 h, enforced atomically at join (`claim_join`), clear page for the invitee. A second account defeats it; documented. |
| S3 | **Post-destroy outcome oracle.** After destruction the key is erased; the verdict callback then skipped signature checks and answered 200 if the claimed outcome matched, 409 if not. Anyone knowing a room id could read the outcome. | Medium | **Fixed**: identical answer regardless of claim; regression test fails on the old code. |
| S4 | **Orphaned Sprite on failed creation.** If creation failed and the cleanup destroy also failed, the error was swallowed, the row became `failed`, and the sweeper skips `failed` rows forever. | Medium | **Fixed**: stays on the retry list unless the Sprite is verifiably gone; test reproduces the outage and recovery. |
| S5 | **One stuck room slowed every request.** `sweep()` ran on every request and could block up to 30 s per destroy check, in parallel. | Medium | **Fixed**: single-flight per room, retry at most every 20 s, one sweeper at a time. |
| S6 | **Room bundle is an explicit file list.** Any new import in room code crashes live rooms with ImportError while every local test passes. I hit this myself adding S1. | Medium | **Guarded**: a test computes the room's import closure and checks it against the bundle and forbids desk imports (fails without my fix). |
| S7 | **Docs claimed `ROOM_KEY` lives only on the room.** The desk stores it until destruction is confirmed. | Accuracy | **Corrected** (README, ARCHITECTURE). Consequence stated plainly: the desk operator writes the room code and holds its key, so the system is not secure against a malicious operator. |
| S8 | **Org-wide Sprites token on `mm-desk`** (prefix restriction was refused by the API). Compromising the desk controls every Sprite in that Fly organisation. | High (owner) | **Open**, cannot be changed from here. Owner actions in LIVE-QUALIFICATION: use a dedicated org, revoke after the event. |
| S9 | Callback authentication / replay | Low | HMAC-SHA256 with a per-room 256-bit key. Verdict and progress are idempotent and monotonic; a conflicting verdict is rejected; the key is erased on destruction. No timestamp/nonce in the body: acceptable because of idempotence and short room life. |
| S10 | Tickets travel in the URL query (15 min, HMAC, user-bound, consumed by sealing). | Low | Accepted. Mitigated by `Referrer-Policy: no-referrer`, `Cache-Control: no-store`, CSP. |
| S11 | Concurrency | — | Desk capacity and invite claim were already atomic (existing tests). Added: parallel same-side seals succeed exactly once, verdict reported exactly once, a desk outage does not lose a seal. |
| S12 | Room state is plain JSON on the Sprite disk until destroyed. | Inherent | Disclosed in the privacy receipt. No claim of encryption or erasure is made anywhere. |
| S13 | Hygiene | Low | `local_state/` (two room-state files and two DBs) was committed; now untracked and ignored (still in history; synthetic data). Condition id `' toilets'` had a leading space; fixed. |

**Claimed vs verified connector behaviour.** Everything about Deepgram, Pinecone, Box, WorkOS and the live Sprites
room path is class **F** (fake adapters) or **P** (the recorded film). I did not re-verify any of it live, and the
desk's own README table already says so. One previously recorded observation matters: after the "gone" page, a direct
request to the room URL returned **200**, not 404. The desk checks the Sprites *API* (`GET /sprites/{name}` → 404),
which may differ from the public URL's behaviour. The new UI will show "Destruction NOT confirmed" if the API does
not say 404, which is the honest outcome; what the live API does is unknown until tested.

## 5. Verification

| Check | Result | Class |
|---|---|---|
| Baseline before changes | 133 unit+integration tests, ruff, mypy clean | F |
| After changes, unit + integration | **179 passed** | F |
| After changes, browser (real Google Chrome, Playwright) | **15 passed** incl. existing two-account flows | L |
| Full suite | **194 passed** | L+F |
| ruff check / format / mypy | clean / 81 files formatted / 37 files no issues | L |
| Desktop 1440×900 and phone 390×844 | demo, landing, room status: no horizontal scroll, no overlap at 1440/1280/1101/1024/768/390/360 | L |
| Solo demo | success, validation error, boundary ($1,000 vs synthetic limits), third-room guard, reduced-motion, keyboard submit, focus moves to result, **no non-local request, no console error** | L |
| Two accounts, two browsers | create → invite → join → 0/2 → 1/2 → verdict → destruction confirmed, alice desktop, bob 390px | L (fakes underneath) |
| Recovery | creation failure; destruction not confirmed + retry; session lost mid-room; bad invite | L (injected failures) |
| Live Sprites / connectors / 404 | not exercised | **U** |

Screens: `docs/review/screens/` (before-* / after-* / demo-* / rec-*).

## 6. Remaining limitations (honest)

- The trust model is operator trust. The most a judge should believe: *the desk's database never holds a limit and
  destruction is verified by the platform*, not *nobody could see it*.
- One bit per room still leaks; the guard bounds it.
- Live behaviour of destruction, creation reliability, voice, Pinecone and Box is unverified. The free tier allows two
  rooms at once, so three judges trying the real flow simultaneously will hit "busy"; the solo demo has no such limit.
- Redaction is best-effort text filtering. If someone types their limit as "a grand and a half", some words may pass.
- The demo counterpart is synthetic and random per browser session; the verdict is computed, the landlord is not real.
- `local_state/` files committed earlier remain in git history.
