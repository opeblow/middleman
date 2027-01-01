# Final independent assessment: a skeptical hackathon judge (MIDDLEMAN-003)

Assessed: branch `review/middleman-independent-final`, the local release candidate, on 1 Jan 2027 (deadline: midnight PST tonight).
**Nothing was run against live Fly.io, WorkOS, Deepgram, Pinecone or Box, nothing was deployed, pushed, posted or sent.** Evidence classes: **L** real Chrome locally, **F** fake adapters/tests, **U** unverified live.

Regression at the time of writing: **253 tests pass** (181 unit, 54 integration, 18 real-Chrome browser), `ruff check` and `ruff format --check` clean, `mypy` clean on 40 source files.
Acceptance screenshots (desktop and phone, landing, solo, two-party, receipt, failure and recovery): `docs/review/screens/final3-*.png`. Raw captures: `docs/review/video/final3-*.mp4`.

## What a judge sees in the first five seconds, and what changed

Before: a tasteful "Two secrets in. One answer out. No peeking across." hero with a static image: pretty, but the purpose took reading.
Now: **"Say your number without saying it."**, one plain sentence about the mechanism, and beside it a small computer that is born, takes two coins, shows one word and is gone, on a loop,
stamped ILLUSTRATION, with the four words (Born, Sealed, Answered, Gone) lit in sync underneath. The same object, with the same four words, is then the solo demo's drawing and the
real room's drawing, so landing, demo and a real negotiation read as one product. The steward log and privacy receipt make the honest details available without dominating.

## Verdicts (separate, on purpose)

### 1. Product quality: **Strong for a local candidate** (B+ / A-)
- The human problem (the recruiter's question) is concrete and the salary wedge is clear; the whole real workflow still works with two accounts (L, F).
- The $14,000-style moment is now a dashed, hatched, labelled **hypothetical** with its assumption spelled out, plus "Real recruiters vary; many offer more than a candidate asks." It no longer claims a financial benefit.
- Weak spots a judge will notice: the real room's entry page is long (a tall conditions list below the fold); the unit label ("USD per year") sits under the amount instead of beside it; one number per side, no ranges;
  sign-in needs WorkOS, so a judge cannot try a real room alone (mitigated by `/demo`).

### 2. Creative excellence: **Strong, with one honest reservation** (A-)
- A single object carries the whole idea; the lifecycle is the storytelling device in the hero, demo, room, receipt and film plan. Honest failure states are visual, not just text (hazard border, "NOT confirmed").
- Reservation: the machine is a tidy card-like device; it is memorable through behaviour (coins, thinking, vanishing) more than through distinctive illustration. It will not look unlike other polished entries in a still image.

### 3. Technical reliability: **Good locally, unproven live** (B)
- Strengths: deterministic rules shared by Python and browser via common vectors; restart, creation-failure, destroy-failure, concurrency and budget paths are tested; the Steward is tested with no request and across a simulated process restart.
- Weaknesses: one process with background threads, SQLite and a plaintext JSON room state; no load or soak test; the Steward scans the room table each tick (finished rooms skipped); the Sprites API's real delete/404 timing is unknown;
  the earlier live attempt recorded a room-creation failure and a URL that still answered 200 after "destroy".
- I found and fixed one regression of my own during this mission (a `deciding` room past expiry would not have been cleaned); it is now tested.

### 4. Security and privacy: **Good within an honestly stated operator-trust model** (B+)
- Desk never receives, stores or logs limits (F); journal, receipt and status carry no limit, key or invite (F); Pinecone is opt-in and says names/places are not removed; receipt lists what is **not** claimed.
- Remaining and stated: not E2EE, not zero-knowledge; a 404 is not a forensic wipe; the desk holds each room key until destruction; Fly can inspect a live Sprite; the Sprites token is organisation-wide on the desk (revoke after judging);
  repeat-question inference is **bounded, not prevented**; redaction misses phrases such as "a couple grand".
- Full detail: `docs/review/SECURITY-003.md`.

### 5. Hackathon eligibility: **At risk, not failed** (C+ pending two owner actions)
- "Runs on a Sprite": the desk is on a Sprite and rooms are Sprites (desk previously seen live).
- "Uses at least one Sprites connector": implemented for Box/Deepgram/Pinecone, **not yet observed live**. This is the one hard requirement still unproven.
- "Personal agent": the product now has a genuine unattended agent (the Steward: timer, memory, decisions, actions, recovery), **but it is deterministic and not an LLM**. A judge whose rubric says agent means language model may penalise it. I did not add an LLM to satisfy that reading, because it would contradict the product. The draft organizer question exists and is **not sent**.
- Not done: the social post, the form submission, a deployed build (the live site still runs the older build).

### 6. Live deployment readiness: **Not ready** (U)
- Everything deployable is prepared and gated: `scripts/live_check.py` (GET-only, refuses without `--owner-approved`, tested locally), the gated runbook with approval table, rollback to `90c993a`, spend notes, failure table, evidence list.
- But nothing has been deployed or observed live; the order is (G0) check, (G1) deploy, (G2) one real room, (G3) second account, (G4) one connector, then step 3b to see the Steward act.

### 7. Submission readiness: **Conditional** (B-)
- Ready now: README with real screenshots and test counts, architecture diagram, submission description, status line, social post draft, evidence matrix that separates real from simulated, film storyboard, local captures, demo script.
- Owner-only and still open: deploy, live shots for the film (born and gone are the whole point), the 404 observation, the post, the form. If live destruction cannot be confirmed, the film and text must drop the word "gone" as the plan already instructs.

## If I were the judge, the three questions I would ask

1. "Did the room really go away?" The product answers with an honest "not confirmed" state, but today the only proof of a real 404 is a tested fake. **This needs the live run.**
2. "Is this an agent?" It acts unattended and explains itself, but contains no model. Say so plainly (the submission does) and let the organizers decide.
3. "Could I leak my counterpart's number by asking repeatedly?" Bounded to a few bits; stated, not denied.

## Recommended use of the remaining hours (owner)

1. G0 to G4 from `LIVE-QUALIFICATION.md` (about 25 min) and record the live shots. 2. If step 3 or 3b fails, submit with the status line in `SUBMISSION.md` unchanged. 3. Send the organizer question only if you can act on the answer today. 4. Post last, after the link works.
