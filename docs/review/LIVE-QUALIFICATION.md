# Live qualification: the shortest safe path

*Updated for MIDDLEMAN-003. New since the last version: the read-only `scripts/live_check.py`, the Steward check (step 3b), the rollback
procedure (section F) and the approval gates table (section G).*

**Nothing here has been done.** No deploy, no Fly, WorkOS, Deepgram, Pinecone or Box call, no spend, no permission change, no
resource created or destroyed. The owner runs every step. Deadline: **midnight PST, Friday 1 January 2027**.
I assumed nothing about the existing cloud configuration: where a step depends on it, the step says how to check.

## A. What is mandatory and what is optional

Source: https://fly.io/hackmas.md, read on 1 Jan 2027. I quote only the short requirements.

| | Requirement | Mandatory? |
|---|---|---|
| 1 | "Runs on a Sprite" | **Mandatory** |
| 2 | "Uses at least one Sprites connector" (a call to a service "while the key stays off the Sprite") | **Mandatory** |
| 3 | Link to code + demo + "a sentence or two" via the submission form, before midnight PST 1 Jan | **Mandatory** |
| 4 | Post on X / Bluesky / LinkedIn / Reddit with a short demo, tagging @flydotio | Listed under "How to submit" |
| 5 | Video demo | Optional ("bonus points, but won't actually affect your score") |
| 6 | Box, Pinecone, WorkOS, Deepgram prizes; Ugliest Sweater; special challenges | Optional. Do not add or fake an integration to chase one. |

Every Deepgram, Pinecone and Box call in this repo goes through a connector gateway (no provider key in the code, env or a Sprite).
WorkOS is **not** a Sprites connector here (`docs/SETUP.md` says so), so it cannot satisfy requirement 2.

**One interpretation risk I cannot resolve.** The page asks for a "personal agent". Middleman's room is a small deterministic
program with no model in the loop. It lives on a Sprite, acts for two people and decides by fixed rules, so it is defensible
as an agent. But a judge may read "agent" as "LLM agent". The submission text says plainly what it is (see `docs/SUBMISSION.md`)
instead of hiding it. If you want certainty, ask Fly before the deadline; I have not contacted anyone.

## B. The minimum evidence, claim by claim

| Claim you want to make | Minimum evidence | How to get it | Pass condition |
|---|---|---|---|
| A real agent runs on a Sprite | The desk answers from a `*.sprites.app` URL **and** a room Sprite `mm-room-<id>` answers `/health` while the room is alive | `curl https://mm-desk-catam.sprites.app/health`; create a room; `curl <room sprite url>/health` before the verdict | both return `{"ok":true}` |
| Room creation works | Step 1 below reaches "Your computer is ready" with the invite shown | UI | no "We could not make a room" |
| Real two-party negotiation | Two different accounts, two browsers (second one on a phone), each seals a number | UI | lifecycle shows `Limits sealed (2 of 2)` |
| Deterministic verdict | Synthetic employer `95000` vs candidate `88000` gives **You overlap**; a second salary room with employer `80000` vs candidate `88000` gives **No overlap** (allowed: the repeat cap is 2 decided rooms per pair per topic) | UI | both match |
| Confirmed resource destruction | UI says **Destruction confirmed**, **and** you see the API say 404, **and** the room URL is dead | see step 3 | all three agree |
| At least one connector used | One observed connector call (step 4) | Box receipt (automatic) or Deepgram voice | receipt file in Box, or a transcript shown |

Do **not** claim more than you saw. In particular a 404 from the Sprites API shows the resource no longer exists. It is not
evidence that the underlying storage was wiped, and the privacy receipt already says so.

## C. The path (about 25 minutes). Ask before each step marked 💲 or 🗑

**0. Deploy this branch (owner).** 💲 uses the existing desk, no new Sprite.
```bash
git checkout review/middleman-independent-final
python scripts/deploy_desk.py          # answers "mm-desk already exists. Reuse it?" -> y
curl -s https://mm-desk-catam.sprites.app/health                                  # {"ok":true}
curl -s -o /dev/null -w "%{http_code}\n" https://mm-desk-catam.sprites.app/demo   # 200
```
Check before deploying: the desk SQLite file gets two additive columns (`sealed_count`, `unit`) through `ALTER TABLE` on first start.
It is safe, but copy the file first if you care about existing rows. If `/demo` is not 200 the old build is still running;
restart the desk service. **What the live site shows today is the older build; none of this mission is live until you do this.**

**0b. Read-only check of what is live** (no account, no cost; safe to run any time after step 0):
```bash
python scripts/live_check.py --base https://mm-desk-catam.sprites.app --owner-approved --evidence live-evidence.json
```
Expect 6 × `PASS`. A `FAIL ... old hero markup` or `/demo` 404 means the old build is still serving: restart the desk service. The file holds no secret.

**1. One real salary room.** Sign in → Salary → Candidate → USD per year → **Make your computer**. Expect "Your computer is ready"
within ~20 s. If you see "We could not make a room right now", list `mm-room-*` Sprites in the dashboard: the free plan allows two
at once; 🗑 destroy a stale one **only after confirming it is yours**. Never touch `mm-desk`.

**2. Seal from two accounts.** Open the invite in a second browser/phone with another account. Seal `95000` as the employer and
`88000` as the candidate (synthetic). Expect **You overlap**.

**3. Destruction.** The last stage must read **Destruction confirmed**. Then verify independently:
```bash
curl -s -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer $(cat ~/.mm/sprites_token)" \
  https://api.sprites.dev/v1/sprites/mm-room-<id>      # run on mm-desk; expect 404
curl -s -o /dev/null -w "%{http_code}\n" <room sprite url>/health          # expect failure / non-200
```
| You see | Meaning | Do |
|---|---|---|
| Confirmed, API 404, URL dead | central claim holds | record it (step 5) |
| "NOT confirmed", but the Sprite is really gone | the 404 assumption is wrong (the earlier film saw the URL answer 200) | read what the API returns after DELETE and adjust `SpritesAdapter.get_room`; until then do **not** say "confirmed" publicly |
| "NOT confirmed", Sprite alive | real failure | press **Retry destruction now**; if it persists delete that one room by hand and say so |

**3b. The Steward acts alone** (this is the agent claim, so observe it once). Create a room and **do not open it again**. Wait 15 minutes
(the room lifetime) and then open `mm-desk`'s room page once: the **What the steward did** panel should read *Room expired unused → Delete sent → Sprites API answered 404*,
and `live_check.py --sprite mm-room-<id> --token-file ~/.mm/sprites_token` (run on `mm-desk`) should print `PASS Sprites API 404`. If the panel is empty the
thread is not running (check `journalctl`/service log for `steward tick failed`). Until this is seen, do not say in public that the agent "cleans up on its own".

**Known risk found in MIDDLEMAN-004 preflight:** Fly's FAQ says a Sprite "wakes on the next command or HTTP request", so an idle `mm-desk` sleeps, and a sleeping
process runs no timer. The Steward therefore acts *while the desk is awake* (it ticks 15 s after each wake and on every request); it cannot wake the desk itself, and we must
not enable always-on (spending rule). So step 3b may show the expiry cleanup only after the next visit. If so, describe it as "acts on a timer while awake, and catches up on wake",
not as "always running". Whether the desk actually sleeps in 15 minutes is **unverified**; step 3b measures it.

**4. One connector, observed.** Box: the receipt uploads by itself after the verdict, so press **Download receipt** and find the same
file in your Box folder. Or Deepgram: **Hold to speak** once and read the transcript. One is enough. Pinecone is now **opt-in**
(the "Also ask Pinecone" tick box); suggestions are otherwise matched inside the room, so do not expect Pinecone traffic by default.

**5. Record** 30–60 s of steps 1–3 (second account at phone width) and save the three command outputs. Then update the pass/fail table in `README.md` with date, commit and file names.

## D. If you run out of time

Do steps 0, 1, 2, 4 (skip 3's independent check only if you must, and then say "destruction is reported by the app; I did not
independently verify it"). Submit with the demo link (`/demo`, works without an account and makes no server calls). If the live room
fails, submit anyway with the honest status line from `docs/SUBMISSION.md`: it is written for exactly that case.

## E. Credentials

- The Sprites token on `mm-desk` is organisation-wide. Use a dedicated org for the event if you can and **revoke it after judging** (it expires in 30 days regardless).
- Rooms never receive the token (asserted by a test that uses fakes, not a live check).
- Rotate anything you pasted into a chat or terminal during setup.
- Historical files: two `local_state/*.db` and two room-state JSON files were committed earlier (commit `5eab384`). I inspected them: one synthetic local room
  (`alex`, a 256-bit key for a fake local room, no amount, no credential). No key pattern appears in any commit. Nothing needs rotating;
  if the repo is public, those files are already public and harmless. They are now untracked and ignored.


## F. Rollback (owner)

1. Before step 0, on `mm-desk`: `cp "$MM_DB_PATH" "$MM_DB_PATH.bak-$(date +%s)"`.
2. To go back: `git checkout 90c993a && python scripts/deploy_desk.py` (answer `y` to reuse `mm-desk`). The new schema is additive (`journal`, `unit`, `sealed_count`),
   so the old code runs on the same DB. Restore the `.bak` only if the file itself is damaged (this loses room rows; active rooms would be orphaned, so first list
   `mm-room-*` Sprites and delete yours by hand).
3. After rollback, `/demo` still serves and the Steward is simply absent (cleanup returns to "on visit").

## G. Approval gates (nothing happens until the owner says yes to that line)

| Gate | Action | Cost / risk | Reversible? |
|---|---|---|---|
| G0 | `live_check.py` (GET only) | none | n/a |
| G1 | `deploy_desk.py` to reuse `mm-desk` | replaces running code | yes, section F |
| G2 | create one real room | one free-plan room Sprite, minutes | it deletes itself; else delete by hand |
| G3 | second account signs in | none | yes |
| G4 | connector call (Box receipt or voice) | provider free tier | n/a |
| G5 | delete a stale `mm-room-*` by hand | **irreversible** | no: confirm it is yours first |
| G6 | post on social / submit the form | public | effectively no |

Minimum that makes the submission honest: **G0, G1, G2, G3, G4** (Box receipt is the cheapest connector: it is automatic after the verdict, needs no microphone and no extra account).
Optional: voice, Pinecone, G5 if nothing is stale.

## H. Failure handling

| Symptom | Likely cause | Action | Do not |
|---|---|---|---|
| `live_check` FAIL on landing | old build live | restart the desk service | claim the new UI |
| "We could not make a room" | free plan already has two rooms, or the Sprites API errored | list `mm-room-*`; wait for the Steward (it retries) or G5 | create more |
| "NOT confirmed" and Sprite alive | DELETE failed | Retry destruction now; the Steward also retries (20 s, 40 s, 80 s ...) | say "destroyed" |
| Box receipt missing | gateway not configured | see `docs/SETUP.md`; switch to Deepgram for the connector proof | invent a receipt |
| Steward panel empty after 15 min | thread not running | service log; redeploy | say "acts on its own" |

## I. Evidence to collect (save in `docs/review/live/`, it is owner-created)

`live-evidence.json`, the three curl outputs of step 3, a screenshot of the steward panel after expiry, the Box file name, the date and commit hash. Update
the README evidence table with *only* these.
