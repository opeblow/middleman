# Privacy

The Middleman is designed around one idea: two people share a private limit, learn only whether their limits overlap, and the disposable room that held them is destroyed.

## What we collect

- **Account identity from WorkOS AuthKit**: your WorkOS user ID / email subject, used only to sign you in and to bind an invite to a specific account. No client secret is stored.
- **Session cookie**: a signed, HttpOnly, Secure, SameSite=Lax cookie holding your session identity.
- **Room metadata on the desk (short-lived)**: a random room ID, mode, invited user's identity, hashed single-use invite code, per-room signing secret (`ROOM_KEY`), status, timestamps and the outcome (`overlap`, `no_overlap`, `conflict`, etc.). `ROOM_KEY` is deleted from the desk database once the room is destroyed.
- **Verdict outcome**: only the outcome and non-identifying receipt metadata are uploaded to Box and shown on the receipt.

## What we do NOT collect or store

- **Your limit, amount or conditions**: these go from your browser directly to the disposable room Sprite. The desk never receives, stores or logs them.
- **Audio**: capped at 2 MB, processed in memory only, never written to disk. With Deepgram, spoken audio is sent for transcription and discarded.
- **User text sent to Pinecone**: used only to match the fixed condition phrase list; not stored.
- **Desk request bodies and logs**: never logged.

## Where data lives

- **Desk (`mm-desk`)**: long-lived Fly app with a small SQLite database holding only the metadata listed above.
- **Room (`mm-room-<id>`)**: a disposable Fly.io Sprite that holds one sealed limit per role in `state.json` while the room is active.
- **Destruction**: when both sides have sealed, the desk deletes the Sprite, confirms `GET` on the Sprite returns 404, and only then shows "destroyed". The room's `state.json` and `ROOM_KEY` are gone with it.

## Third parties

Sign-in uses WorkOS AuthKit. Speech-to-text and text-to-speech use Deepgram. Condition suggestions use Pinecone Starter. Receipts are stored in Box. Each connector is called on a free allowance and receives only what it needs for that step.

## Retention and your choices

Room data exists only for the lifetime of a room (minutes) and is destroyed immediately after the verdict. Receipt metadata in Box contains no limits or amounts. To request deletion of a receipt or ask about data handling, open an issue or contact the repository owner.

## Honest limits

This is a Hack-mas 2026 demo, not a production service. Do not use it for legally or financially binding decisions, and do not share secrets you cannot afford to expose to a disposable cloud computer. See `SECURITY.md` for the full threat model.
