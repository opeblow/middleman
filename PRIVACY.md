# Privacy

The Middleman is a prototype for two people to compare private limits through a temporary room. This notice describes the current code and planned live-provider boundaries. Real provider behavior has not been verified, and this is not a production privacy guarantee.

## Information handled

- **Account identity:** WorkOS user IDs are used to sign in and associate each party with a room. Local fake mode uses a test-only login instead of WorkOS.
- **Desk metadata:** The SQLite database stores room IDs, Sprite names and URLs, mode and role, party user IDs, a hash of the invite, the room signing key while active, room status, outcome, receipt ID, and timestamps.
- **Private responses:** Amounts, yes/no answers, and selected conditions are sent from each browser to its room. The room keeps sealed responses in `state.json` while active. The application does not encrypt this state at rest.
- **Audio:** Audio is capped at 2 MiB by the room endpoint and passed in memory to the Deepgram adapter. The app does not intentionally write audio to disk. In real mode, Deepgram would receive the audio for transcription; this has not been live-verified.
- **Typed text and conditions:** Typed input is parsed in the room. Before any text is sent to the Pinecone adapter for fixed-list condition suggestions, digits, currency marks and spelled-out numbers are removed (best-effort; phrasings like "a grand" may pass). The Pinecone real adapter is unverified live.
- **Receipt:** Receipt text is designed to contain room ID, mode, outcome, and timestamps, not private amounts or condition text. Box upload and retrieval have not been live-verified. If upload fails, the app reports that the receipt is pending but has no durable retry worker yet.

## Retention and deletion

The desk currently sets a 30-minute expiry for active rooms that have not completed. It attempts destruction after receiving the verdict and on later desk sweeps for expired or failed states. A room is marked destroyed only when the Sprite adapter confirms it is absent. This behavior is verified with local fakes, not a live Sprite. A process failure can delay cleanup, and an infrastructure operator may be able to inspect active room state before deletion.

The desk clears `ROOM_KEY` from its database after verified destruction. The receipt may remain in Box until removed through the Box account. The project does not currently offer an automated data-subject request workflow.

## Repeated use

Each verdict reveals one bit about the other side's limit. The desk therefore allows the same two accounts at most two answered rooms per topic and four in total per sliding 24 hours, and any one account at most four answered rooms per topic whoever it compares with. This bounds repeated probing; it does not prevent it: each room still reveals a bit, and someone with many willing counterparts can spend each account's budget.

## What is not claimed

No end-to-end encryption (the room reads limits in plain text), no zero-knowledge proof, no cryptographic erasure. The desk operator ships the room's code and holds its signing key until destruction is confirmed, so the design trusts the operator. "Destroyed" is shown only after the Sprites API answers 404; that is not a forensic wipe of the underlying storage.

## Solo demo

`/demo` is a simulation with synthetic data. It runs entirely in the browser and makes no network requests with anything you type. Its attempt counter lives in the browser tab and is only an illustration of the server-side rule, not a security control.

## Suggestions and third parties

Condition suggestions are matched inside the room against a fixed public list; nothing leaves the room. If you tick "Also ask Pinecone", your typed or transcribed words are sent to Pinecone with amounts and number words removed. Names, places, employers and other words are **not** removed. Voice input always goes to Deepgram to be transcribed.

## Third parties and operators

In a live setup, WorkOS would handle authentication, Deepgram would process audio and verdict speech, Pinecone would be used for condition suggestions, Box would store receipts, and Fly.io Sprites would host the desk and rooms. Each provider may process or retain data under its own terms and configuration. These integrations are not all verified live.

The room is disposable, but that does not make its data inaccessible to the account operator or infrastructure provider while it is running. The desk also holds the room signing key while the room is active.

## Contact and limits

For questions or a deletion request, contact the repository owner through the project repository. Do not include private limits or credentials in public issues.

This prototype has not received legal review and does not claim compliance with the Nigeria Data Protection Act, GDPR, UK GDPR, or any other legal framework. Do not use it for legally or financially binding decisions.
