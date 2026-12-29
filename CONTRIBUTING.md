# Contributing

Thanks for helping with The Middleman. This is a small, security-sensitive project built for the Fly.io Hack-mas 2026 entry.

## Ground rules

- Python 3 standard library only for runtime code; no new dependency without asking first.
- Keep `domain/` pure: it imports nothing from `adapters/`, `desk/` or `room/`.
- Desk and room never import each other. Outside services are reached only through `adapters/`.
- Never put an API key, token, real limit or audio in code, Sprite env files, logs or git.
- Limits travel browser → room only. The desk must never receive, store or log them.
- A room Sprite receives only the files it needs, never desk code or Box/Sprites access.
- Follow the design kit in `design-kit/`; do not invent layout or redraw 3D assets.

## Local development

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python scripts/tasks.py run     # desk + room locally against fakes
python scripts/tasks.py test    # unit + integration tests
python scripts/tasks.py lint    # ruff check + format check
```

`MM_MODE=fake` (default) uses fake adapters; no cloud calls are made. Never run commands that create paid resources or destroy real Sprites without asking.

## Pull requests

- One milestone or one focused fix per PR.
- Add a test for every new rule; keep unit tests pure and integration tests on fakes.
- Before requesting review, run `python scripts/tasks.py lint` and `python -m pytest tests/unit tests/integration -q` and paste the results.
- Use conventional commit messages (`feat:`, `fix:`, `test:`, `docs:`, `chore:`).
- Do not commit `.env`, secrets, `middleman-kit.zip`, local state or generated receipts.

## Reporting a vulnerability

Open a private security advisory rather than a public issue. See `SECURITY.md` for the threat model and honest limits.
