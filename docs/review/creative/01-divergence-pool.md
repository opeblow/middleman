# Creative divergence pool (frozen before selection)

**Provenance.** The human seed is the owner's line *Birth → Confidential exchange → Decision → Disappearance* (from the
MIDDLEMAN-002 brief) plus the original author's brand: the silver/gold "M" seal, *Two secrets in. One answer out.* and
the 3D assets. Everything below descends from those seeds; I (the reviewer) only generated the mechanisms. No selection
or scoring appears in this file. It was written, then frozen, before `02-selection.md` was started.

**Topology.** One agent, sequential: generate the whole pool first, freeze it, only then criticise. I did not spawn
sub-agents (not requested; the decision surface is small). Because it is one author, independence between directions is
enforced by *mechanism*: each direction below must change what the **interface is made of**, not just how it looks.
A direction that differs only in palette or layout was discarded at generation time.

**References actually consulted (thin, stated honestly).** A web search for award-winning ephemeral/privacy experiences
returned almost only academic work, so I do not cite a winning site. Two findings were usable as *inspiration only*:
(a) a 2026 arXiv study found scrollytelling with animated visuals beat plain text on comprehension and experience for
privacy explanations; (b) DataCrumb (arXiv 2602.06177) turns an invisible process (web tracking) into a sensed physical
object with light and sound. Secondary write-ups describe Teenage Engineering's site as treating the *object* as the hero
with honest, un-ornamented surfaces. Nothing here imitates those; they only support "make the invisible process an object".

## The pool

### D1 — The Room (a physical object you watch live and die)
*Interface made of:* one small machine, drawn as a front-view appliance/cartridge. Two coin slots, a core window, a
lamp, a fuse showing its remaining lifespan.
- **Birth:** the outline is drawn, the lamp lights, a name plate stamps in (`mm-room-…`).
- **Exchange:** each party's gold "M" coin drops into its own slot; the slot closes. Nobody sees coin faces.
- **Decision:** the core window pulses while it computes, then shows one glyph.
- **Disappearance:** the chassis dissolves to a dotted outline; a tombstone line appears only when evidence arrives.
- *Strength:* state is literally an object, so every state can map to one visual. Carries the brand's gold seal forward.
- *Risk:* generic "glowing terminal" if the drawing is cheap; must look crafted.

### D2 — The Page That Erases Itself (typographic / redaction)
*Interface made of:* text on paper. No machine at all.
- **Birth:** a blank sheet and a typing cursor.
- **Exchange:** each party writes a line; on commit the line is struck through with a black bar.
- **Decision:** all redaction bars stay, one word is left unredacted: the verdict.
- **Disappearance:** the page erodes line by line from the bottom until only the date stamp remains.
- *Strength:* extremely legible, cheap, elegant, very "privacy". No illustration dependency.
- *Risk:* redaction implies *hiding text that still exists*; the truth here is a computer that is destroyed. Weak link to
  the disposable *computer*; weaker Sprites story.

### D3 — The Heartbeat (time and sound first)
*Interface made of:* a pulse. The room is represented as a living rhythm whose period is its remaining lifespan.
- **Birth:** first beat. **Exchange:** each seal adds a voice to the rhythm. **Decision:** the beats resolve to one chord
  (major = overlap, suspended = none). **Disappearance:** the beat stops; silence, a held line on screen.
- *Strength:* emotional, very memorable when heard; accessible alternative via haptics/visual pulse.
- *Risk:* sound is muted/unavailable in most judging contexts (open-plan, autoplay rules); a silent version is a blank
  screen with a dot. Chord meaning is arbitrary and must be learned.

### D4 — The Film (scroll-driven cinematic story)
*Interface made of:* a long scroll that plays as a film, one scene per viewport, camera moving through a dark room.
- **Birth:** lights come on over an empty table. **Exchange:** two hands place two envelopes. **Decision:** one card is
  turned over. **Disappearance:** the room goes dark and the table is empty.
- *Strength:* cinematic, persuasive storytelling, high craft ceiling.
- *Risk:* it is *watching*, not *doing*; the judge's first interaction is scrolling. Heavy assets, scroll-jacking on
  mobile, and a film cannot show real states (failure, pending) without faking them.

### D5 — The Dial (mechanical lock metaphor)
*Interface made of:* a combination-lock dial you turn to your number.
- **Exchange:** two dials each set privately; **Decision:** tumblers align (overlap) or do not; **Disappearance:** the
  lock melts.
- *Strength:* tactile, playful. *Risk:* a lock implies a *secret combination*, not a *comparison of two ranges*; "overlap"
  is not a thing a lock does, so the metaphor would mislead about what the product computes.

## Mechanism separation check (structural, not count-based)
| | Medium of the interface | Carries real state as | Works silent | Needs assets |
|---|---|---|---|---|
| D1 | drawn object | object parts (slots, lamp, fuse, outline) | yes | none (SVG) |
| D2 | typography | line-level redaction/erosion | yes | none |
| D3 | time / audio | rhythm | **no** | audio |
| D4 | scroll film | scenes | yes | video/3D |
| D5 | mechanism metaphor | tumblers | yes | none |

D2, D3, D4 and D1 differ in medium and in what a state *is*; D5 is close to D1 (object metaphor) but differs by
making the verdict an interaction of parts rather than a computed window. Divergence is sufficient to proceed to
criticism. The pool is now frozen.
