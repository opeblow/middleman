# Is Middleman a "personal agent that lives on a Sprite"? (MIDDLEMAN-003)

Source of the requirement: https://fly.io/hackmas.md, read 1 Jan 2027. The page asks for "a personal agent that lives on a Sprite" that
"must also use at least one Sprites connector, which lets it call a service while the key stays off the Sprite". It gives no
definition of "agent" and says nothing about a language model. I checked; I did not guess beyond that.

## Before this mission: an honest gap

The only always-on Sprite is `mm-desk`, and the only thing it did *on its own* was nothing: cleanup (`sweep()`) ran **only when a visitor's
request arrived**. No visitor, no cleanup, no retry. The room Sprites are disposable and reactive (they answer a request and report a bit).
That is a web app on a Sprite. It is arguably not an agent by any definition that needs initiative.

## What was built: the Steward (deterministic, no model)

A background thread on `mm-desk` (`src/middleman/desk/steward.py`, rules in `src/middleman/domain/steward.py`).

| Property | How the Steward has it | Where it is proven |
|---|---|---|
| **Autonomy** | Wakes every 15 s with no request; decides and acts alone (`Steward.tick`) | `test_steward_tick_cleans_an_expired_room_with_no_visitor` |
| **State that persists** | A `journal` table in the desk DB; failure counts and the time of the last failure are read *from the journal*, so a restart loses nothing | `test_backoff_memory_survives_a_restart` |
| **Triggers** | Time (every tick), plus room facts: expiry, a stale half-built room (> 10 min), a verdict that arrived but whose room is not yet deleted, a failed deletion | `tests/unit/test_steward.py` (table of facts → action) |
| **Decisions** | One pure function, `next_action(facts, now)`: `expire`, `clean_orphan`, `finish_verdict`, `retry_destroy`, or `none`. Exponential backoff 20 s → 300 s. Fixed rules. | `tests/unit/test_steward.py` |
| **Actions** | Calls DELETE on a room Sprite through the Sprites API, then polls until it answers 404 before anything says "gone"; uploads the receipt through the Box connector | `tests/integration/test_steward.py`, `test_lifecycle_api.py` |
| **Recovery** | A struggling API is not hammered (backoff survives restart); a tick that raises is logged and the loop continues; an overlapping tick is skipped by a lock | `Steward.tick`, `test_restart.py` |
| **Explains itself** | "What the steward did": a collapsed, timestamped log of its own actions on the room page (returned by the status API). It holds no limit, no key, no invite | `test_journal_tells_the_whole_story_and_holds_no_secret` |
| **Connector use** | Box (receipt, automatic), Deepgram (optional voice), Pinecone (opt-in suggestions), all through Sprites connector gateways | `docs/SETUP.md`; live use **unverified** |

### What is deliberately not in the loop

No model decides anything, and none is present. The confidential verdict is computed in the room by integer comparison; the Steward never sees
a limit and could not compute it. I did not add a chatbot or an LLM. Doing so to look like an "agent" would add a leak surface
to a product whose whole point is that nothing probabilistic or third-party touches the secret.

### Honest assessment

- It is a **real agent in the operational sense**: it runs unattended on a Sprite, holds memory, decides, acts on external resources, and recovers.
- It is **not an LLM agent**, and it is not "personal" in the sense of a chat assistant that knows you. It is a custodian that acts *for two people
  who do not trust each other enough to share a number*.
- A judge whose rubric says "agent = LLM" may still score it down. That risk remains and is stated in `docs/SUBMISSION.md`. It cannot be removed
  without compromising the product.
- The connector requirement depends on one connector call observed live. That is **unverified** (class U) until the owner runs step 4 of
  `docs/review/LIVE-QUALIFICATION.md`.

## Draft question for the organizers (NOT SENT; the owner decides whether and how to send it)

> Hi, a quick eligibility check for Hack-mas. Our entry is a service on a Sprite that acts on its own, on a timer, with persistent state: it decides
> from fixed rules (no language model) when to delete single-purpose Sprites it created, verifies deletion, retries with backoff, and calls a Box connector
> to store a receipt. Does that count as a "personal agent that lives on a Sprite", or is an LLM in the loop expected?
> Either answer is fine; we want to describe it correctly.

Guidance for the owner: send it only if you want certainty and there is time to act on the answer. The submission text already describes the entry
plainly, so silence from the organizers does not block submitting.
