# Judge experience — 60 to 90 seconds, no account, no second person

URL: `/demo` (live: https://mm-desk-catam.sprites.app/demo once the desk is redeployed; local: `python scripts/local_run.py`, then http://127.0.0.1:8765/demo).

Everything on that page is **synthetic and simulated** and says so in a permanent badge. It makes no network requests.
What is real: the overlap rules (same rule vectors as the Python room). What is simulated: the room, the landlord and the destruction.

| Time | What to do | What you should notice |
|---|---|---|
| 0–8 s | Land on the home page, click **Try it solo · 60 seconds, no account**. | You are in the demo without signing in. The gold badge says *DEMO DATA*. |
| 8–20 s | You are Maya. Type `1,900` (or anything), tick "I need pets allowed" if you like, press **Seal it**. | A bad entry like `lots` is explained, not swallowed. |
| 20–40 s | Watch "The disposable computer": room created → landlord joined (demo) → limits sealed 0, 1, 2 of 2 → verdict → *Destruction simulated, not confirmed*. | The last step is deliberately **not** green-with-a-tick: no Sprite existed, so it refuses to say "destroyed". The real page turns that step green only on a confirmed 404. |
| 40–55 s | Read the verdict ("You overlap." or "No overlap."). Open **Demo transparency**. | Only one bit left the room. The synthetic landlord's number is shown only because it is fake. |
| 55–75 s | Press **Try another number**, seal again, then **Try another number** a third time. | The **guard** stops you: the same two accounts can settle a topic twice a day, because each answer leaks a bit. That is the security idea, discovered by poking. |
| 75–90 s | Open **Privacy receipt**. Then **Start a real room**. | The receipt lists what is *not* claimed: no end-to-end encryption, no zero-knowledge, no cryptographic erasure. |

Two-account path (real rooms): sign in, Rent → Tenant, "Make your computer", send the invite to a second browser/phone, each
types a limit, and both watch the same lifecycle list with the **privacy receipt** at the end. This path needs a live desk and
two accounts; see `docs/review/LIVE-QUALIFICATION.md`.

Short recording script (for the demo video): screen-record the table above at 1440×900; end on the privacy receipt.
