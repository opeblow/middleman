# Selection (made after `01-divergence-pool.md` was frozen)

Scores are my own 1–5 judgements, given so they can be argued with, not measurements. Nothing here is user research;
I have not tested any of this with real users, and the doc says so rather than implying it.

## 1. Evaluation of the existing product (Chrome, before changing anything)

| Question | Honest answer |
|---|---|
| Remembered after 50 submissions? | The gold-coin envelope is polished but reads as "a nice 3D render of a secure-message product". Nothing in it says *disposable computer*, which is the only thing no other submission will have. |
| Understood without paragraphs? | The headline is strong. The mechanism is explained by three text cards and a paragraph in the demo. The lifecycle was a checklist. |
| First interaction creates curiosity? | "Sign in" does not. The solo demo was a tidy form. |
| Why a disposable computer matters? | Stated, not felt. |
| Visually distinctive? | The typography and palette are distinctive and restrained; the illustrations are not specific to the idea. |
| Useful beyond the hackathon? | Yes, but the wedge was scattered across four modes with no opinion on which matters. |

**Preserve:** the wordmark, the palette (ink, silver, one gold), Inter Display headline scale, the "Two secrets in. One answer out."
line, the gold "M" coin. **Challenge:** the envelope hero (decorative), the checklist lifecycle, the form-shaped demo, the
moment of commitment (a normal button), "Start a secret" as the only first move.

## 2. Direction selection

Criteria (all must be true of the winner): **(a)** every visual state maps to a real application state; **(b)** works
silent, on a phone, with reduced motion; **(c)** makes the *computer* the hero; **(d)** buildable and testable here with no
paid assets; **(e)** cannot be mistaken for real when simulated.

| | (a) state truth | (b) silent/mobile | (c) computer is hero | (d) feasible | (e) sim-distinct | Memorable (1-5) |
|---|---|---|---|---|---|---|
| D1 Room | yes | yes | **yes** | yes | yes | 4 |
| D2 Erasing page | partial | yes | no | yes | partial | 3 |
| D3 Heartbeat | yes | **no** | no | yes | yes | 4 (when heard) |
| D4 Film | **no** (fakes states) | risky | partial | heavy | **no** | 4 |
| D5 Dial | partial | yes | no | yes | yes | 3 |

**Chosen: D1, the Room.** It is the only direction that passes all five. D3 and D4 are the most emotionally powerful in
the best case and fail (b)/(a): a sound-first piece is a blank dot in an open-plan judging session, and a film cannot
honestly show "destruction failed".

**Rejected, with reasons:** D2 hides text that still exists, which is the opposite of the truth (a computer is destroyed);
D3 needs audio to work; D4 watches instead of acts and fakes states; D5's lock suggests a secret combination rather than
a comparison of two limits, so it would mislead about what is computed.

**No Frankenstein merge.** I did not blend directions. Two borrowings need explicit justification:
*Sound* is added as an **opt-in, default-off feedback layer** on D1 (the brief asks for interaction feedback "where
appropriate"); it is not D3's heartbeat-as-interface, and the product is fully complete silent. The *fuse* (remaining
lifespan) is not from D3: it is the real `expires_at` of the room, shown because mortality is the product.

**Visual language.** A front-view appliance the width of a phone: silver body with the same soft gradients as the 3D
assets, two slots, a core window, a lamp, a fuse, a brass name plate. Gold is reserved for *sealed things* (coins, the
seal) so gold always means "something private is inside". Red is reserved for *not confirmed*. A hatched, dashed
outline plus a diagonal SIMULATION stamp is reserved for simulated rooms and is never used on a real one.

## 3. State ↔ visual contract (every row is a real state)

| Real state (`phase`) | What the Room does | Evidence behind it |
|---|---|---|
| `creating` | outline draws, lamp off | desk row `creating` |
| `waiting_partner` | lamp amber, both slots open | `waiting_a`, no `b_user` |
| `sealing` 0/1/2 | coin A and/or B drops, that slot closes | signed `sealed_count` from the room |
| `deciding` | core pulses (both sealed, room is computing) | `sealed_count = 2`, no outcome |
| `verdict` | core shows the glyph; fuse stops | `outcome` set, destruction not yet asked |
| `destroy_pending` (requested) | chassis flickers, dashed ring "DELETE sent · waiting for 404" | verdict stored, no `destroyed_at` yet. *Requested* and *pending* are one observable desk state: the desk sends the DELETE and polls for the 404 inside a single call, so the UI does not pretend to see two. |
| `destroy_failed` | chassis stays solid, lamp red, hazard border, Retry button | status `destroy_failed` |
| `destroyed` | chassis dissolves; tombstone with timestamp | `destroyed_at` set (API 404 **and** URL dead) |
| `closed_unused` | chassis dissolves with no glyph | destroyed, no outcome |
| `failed` | chassis drawn dashed and cracked | status `failed` |
| simulated, any | hatched + dashed + SIMULATION stamp; tombstone says *simulated* | the page never contacts the desk |

*Both sealed* and *deterministic computation* are one observable state for the desk; the UI says so
("both sealed, the room is computing") rather than inventing a distinction it cannot see.

## 4. Scenario selection for the solo demo

| Scenario | Human relevance | Clarity in 10 s | Originality | Tension when you reveal first | Fit to rules/privacy | Total |
|---|---|---|---|---|---|---|
| S1 Landlord / rent (old) | 3 | 4 | 2 | 3 | 5 | 17 |
| **S2 Offer call: "What are you expecting?"** | **5** | **5** | 3 | **5** | 5 | **23** |
| S3 Mistletoe (mutual yes/no) | 4 | 5 | 5 | 5 | 3 (a "no" is learned by the yes-sayer) | 22 |
| S4 Used car "last price?" | 4 | 5 | 2 | 3 | 5 | 19 |
| S5 Co-founder equity split | 3 | 3 | 4 | 4 | 2 (multi-term, legal) | 16 |

**Chosen: S2.** Everyone has been asked the question. The disadvantage of answering first is obvious and two-sided:
too high and you lose the offer, too low and you lose real money, so the privacy need needs no explanation. It also
*is* the primary real wedge, so the demo and the product are the same thing. S3 is the more original emotional story
and stays in the product as a seasonal mode and a teaser, but its honest limit (if you said yes and get "not this time",
you learn they said no) makes it a poor *lead* demonstration of a privacy product.

## 5. Primary wedge (real product value)

| Use case | Supported by the rules? | Privacy boundary honest? | Adoption friction | Verdict |
|---|---|---|---|---|
| **Salary: candidate minimum vs employer maximum** | yes: one amount per side plus need/refuse conditions (remote, equity…) | yes, with caveats below | a recruiter must click a link and sign in | **Primary wedge** |
| Rent | yes; **unit mismatch (month vs year) is a real failure** | yes | tenant and landlord meet rarely online | secondary |
| Private sale ("last price?") | yes | yes | strangers will not sign in | secondary |
| Commercial negotiation | **no**: many terms, legal force, audit needs | — | — | out of scope; claiming it would be unsupported |
| Mistletoe | rules trivial | leaks a "no" to a yes-sayer | low | seasonal mode, disclosed |

**Why salary wins:** a universal, asymmetric problem (the employer usually asks first), one number that matters, a
sender who is motivated (the candidate sends the link), and rules that actually cover it.

**What "exceptionally complete" means here, and what I built for it:**
1. **Units are part of the room.** A salary room is created in a fixed currency and period (for example *USD per year*), shown
   to both people at entry, and stored in the room. Before this, the entry page said "naira" for every mode and a monthly
   and an annual figure would silently compare as equals.
2. **A message to send.** The creator gets a polite, copyable note that explains the mechanism to a recruiter in two sentences.
3. **Salary-aware verdict copy** ("There is room to talk. Nobody has shown a number.") and a note that overlap is not an offer.

**What it still cannot do (said to users, not hidden):** compare ranges (one number per side), verify that the other
side sealed their true limit, or make the recruiter trust a tool. A size of overlap is never shown, by design.
