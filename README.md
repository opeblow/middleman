# The Middleman

A computer that is born to hear two secrets, answer one question, and be destroyed.

Fly.io Hack-mas 2026 entry. Two people each tell a disposable computer their private limit; they learn only whether the limits overlap; the computer is then destroyed.

Modes: Rent, Price, Salary (money overlap) and Mistletoe (mutual yes/no). Built on Fly.io Sprites with WorkOS sign-in, Deepgram speech/TTS, Pinecone condition suggestions and Box receipts — all on free allowances, $0 spent.

## Structure

```
docs/            PRD.md, SETUP.md, ARCHITECTURE.md, TASKS.md, DEMO.md, SUBMISSION.md, decisions/
src/middleman/   domain, security, adapters, desk, room, web (templates, static)
tests/           unit, integration, e2e, fakes
scripts/         tasks.py, deploy_desk.py, seed_pinecone.py, destroy_rooms.py
spikes/          throwaway, never imported by src
design-kit/      read-only reference (do not edit)
```

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
copy .env.example .env   # fill in names; never commit secrets
python scripts/tasks.py run        # desk + room locally against fakes
python scripts/tasks.py test       # unit + integration tests
python scripts/tasks.py lint       # ruff + mypy
python scripts/tasks.py e2e        # Playwright visual tests
```

## Deploy

```powershell
fly auth signup          # [OPE] create the Fly account just before the spikes ($1 credit, 7 days)
fly apps create middleman
fly secrets set WORKOS_CLIENT_ID=... DEEPGRAM_API_KEY=...  # names only in .env.example
python scripts/tasks.py deploy
```

## Security

See SECURITY.md. Threat model, controls and honest limits. No secrets in code, logs or git.

## Submission

Demo video + code link before midnight PST, 1 January 2027. Post tagging @flydotio. See docs/SUBMISSION.md.

## License

MIT. See LICENSE.
