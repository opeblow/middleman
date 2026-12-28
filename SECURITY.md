# Security — The Middleman

Threat model, controls and honest limits (PRD section 9).

## Threat model

| Threat | Actor | Impact | Control |
|---|---|---|---|
| A learns B's limit (or vice versa) | malicious party, operator | privacy breach | limits travel browser→room only; desk never receives/stores/logs them; verdict is one bit |
| Room eavesdropped before destroy | Fly account operator | privacy breach | room lives minutes; operator could read it before destroy — stated honestly |
| Deepgram / Pinecone see audio or condition text | third-party providers | data processed under their own policies | stated honestly; audio capped at 2 MB, never written to disk; user text never stored in Pinecone |
| Brute-force sealing / Deepgram credit burn | anonymous attacker with room URL | credit burn, DoS | /api/hear and /api/seal require a valid ticket for that room+role; ticket is HMAC-signed, single-use, 15-min expiry; /api/hear limited to 5 calls per role; bodies over 2 MB rejected before reading |
| Replay / tamper of verdict | attacker | wrong outcome | X-Signature HMAC_SHA256(body, ROOM_KEY); hmac.compare_digest; idempotent; unknown fields rejected |
| Invite guessing / joining as A | attacker | impersonation | 128-bit invite hash, stored hashed, single use; B must differ from A |
| Session hijacking / CSRF | attacker | unauthorized room creation | HttpOnly, Secure, SameSite=Lax session cookie; CSRF token on POSTs; OAuth state |
| XSS via user text | attacker | session theft | all user text escaped on output |

## Honest limits (state on Privacy page and in submission)

- The other party never sees your limit.
- The operator of this Fly account could read a room before it is destroyed.
- Deepgram processes your audio and Pinecone processes condition text under their own policies.
- One yes/no answer still tells you something: whether their limit is above or below yours.

## Secrets

- No API key or service token in any file, environment variable on a Sprite, log, or git.
- `.env.example` holds names only. Real values live in your private environment and Fly secrets (`fly secrets set`).
- `ROOM_KEY` is a random per-room signing secret on the room Sprite only — never logged, deleted from the desk database once the room is destroyed.
- Audio never written to disk; request bodies never logged.
