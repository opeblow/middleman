# Remaining live qualification — exact owner steps

Nothing here was done by the reviewer: no deploy, no Fly/WorkOS/Deepgram/Pinecone/Box call, no spend, no permission
change. Each step says what it **proves** and what to do if it **fails**. Budget: about 20 minutes.
Deadline: Hack-mas closes at **midnight PST, Friday 1 January 2027**. If time is short, do steps 1, 2 and 5 only.

Decide first: **ask before** any step that creates or deletes a Sprite or uses credit. Use the free plan; never enable always-on.

## 0. Put this branch on the desk (owner action)

From a clean checkout of `review/middleman-independent-final`:

```bash
python scripts/deploy_desk.py      # answers "mm-desk already exists. Reuse it?" -> y
curl https://mm-desk-catam.sprites.app/health        # -> {"ok":true}
curl -s -o /dev/null -w "%{http_code}\n" https://mm-desk-catam.sprites.app/demo   # -> 200
```

Proves the solo demo is live (no account needed, no Fly resources used by a judge). If deploy fails, the
previous live version still stands; the demo is also runnable locally with `python scripts/local_run.py`.
I could not verify that re-running `deploy_desk.py` against the existing desk restarts the service with new code
(the script says it does); check `/demo` returns 200, otherwise restart the desk service.

## 1. One real room, destroy, and the 404 (the most important check)

1. Sign in on the live desk, pick Rent → Tenant → "Make your computer". Expect the lifecycle list to show
   *Room created* done and *Second person joined* active within ~20 s.
   - **Fails with "We could not make a room right now"?** Check for stuck `mm-room-*` Sprites from earlier attempts
     (free plan: 2 at once). List them in the Fly dashboard; destroy stale ones **only after confirming they are yours**.
2. Open the invite in a second browser with a second account; seal 2000 and 1850 (synthetic numbers only).
3. Expect "You overlap", then the last stage must read **Destruction confirmed**.
4. Independently confirm: in the dashboard (or `GET https://api.sprites.dev/v1/sprites/mm-room-<id>` with your token) the room is gone,
   and `curl -s -o /dev/null -w "%{http_code}" <room sprite url>/health` no longer answers.

What each outcome means:

| You see | Meaning | Do |
|---|---|---|
| Destruction confirmed, URL dead | Passes the central claim | Record it (step 5). |
| "Destruction NOT confirmed", Sprite really gone | The API's 404 assumption is wrong (the earlier film saw the public URL answer 200) | Check what the API returns after DELETE; adjust `SpritesAdapter.get_room`. Until then do **not** claim "confirmed" publicly. |
| "Destruction NOT confirmed", Sprite still alive | Real failure | Press **Retry destruction now**; if it persists, delete the Sprite by hand and say so in the submission. |

## 2. Connector evidence (the Hack-mas requirement)

You must show at least one Sprites connector used from the live agent. Pick whichever is connected:

- Deepgram: in the room, use **Hold to speak** once. Success = transcript and parsed amount appear. (Audio goes to Deepgram; the privacy receipt says so.)
- Box: after a verdict press **Download receipt**. Success = a file with room id, mode, outcome, times, and the same file visible in your Box folder.
- Pinecone: run `python scripts/seed_pinecone.py` **on mm-desk**, then type "no pets" in a room and check that
  suggestions change from the full list. (Free Starter index.)

Any one of these, observed and screenshotted, satisfies "uses at least one Sprites connector" with evidence. Do not state more than you saw.

## 3. Credentials and exposure

- The Sprites token on `mm-desk` is organisation-wide. Prefer a dedicated Fly organisation for the event; **revoke the token after judging** (expires in 30 days regardless).
- Rooms never receive the token: the test suite asserts it (`test_room_sprite_bundle_is_started_from_app_directory`). That is a test with fakes, not a live check.
- Rotate anything you pasted into a chat or terminal during setup.

## 4. What not to claim

Until steps 1–2 pass, say: "desk and two-person flow recorded live on 30 Dec; destruction and connectors not yet verified live." After they pass, say only what you saw.
Never claim: end-to-end encryption, zero-knowledge, irreversible deletion, or that the operator cannot see limits.

## 5. Record

Screen-record steps 1–2 (30–60 s, phone width for the second account). Update the pass/fail table in `README.md` with date, commit and evidence
file names, as the existing rows do. Then submit the form linked from fly.io/hackmas with: repo link, the film or the new recording, and the narrative in `docs/SUBMISSION.md`.
