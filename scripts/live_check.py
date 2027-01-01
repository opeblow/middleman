"""Read-only checks of a deployed desk. Owner-run. Nothing is created, changed or deleted.

    python scripts/live_check.py --base https://mm-desk-catam.sprites.app --owner-approved
    python scripts/live_check.py --base ... --owner-approved \
        --sprite mm-room-<id> --token-file ~/.mm/sprites_token     # run on mm-desk

Every request is a GET. The token (optional) is read from a file, sent only to api.sprites.dev
as a header, and never printed or written to the evidence file. Exit code 0 = all pass.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = 'https://api.sprites.dev/v1/sprites/'
WANT_HEADERS = ('content-security-policy', 'x-content-type-options', 'x-frame-options')


def _get(url: str, headers: dict[str, str] | None = None) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, headers=headers or {}, method='GET')
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, {k.lower(): v for k, v in exc.headers.items()}, b''
    except (urllib.error.URLError, TimeoutError, OSError):
        return 0, {}, b''


def check_desk(base: str) -> list[dict[str, object]]:
    base = base.rstrip('/')
    out: list[dict[str, object]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        out.append({'check': name, 'ok': ok, 'detail': detail})

    status, _, body = _get(base + '/health')
    add('health answers {"ok":true}', status == 200 and b'"ok":true' in body, f'HTTP {status}')
    status, headers, body = _get(base + '/demo')
    add('/demo is served (this build, not an older one)', status == 200, f'HTTP {status}')
    add(
        '/demo names itself a simulation',
        b'imulat' in body and b'Jordan' in body,
        'text present' if b'imulat' in body else 'text missing: an older build may be live',
    )
    missing = [h for h in WANT_HEADERS if h not in headers]
    add('security headers on /demo', not missing, 'all present' if not missing else str(missing))
    status, _, body = _get(base + '/')
    add(
        'landing page is the final hero',
        status == 200 and b'hero-room' in body,
        f'HTTP {status}' + ('' if b'hero-room' in body else ', old hero markup'),
    )
    status, _, _ = _get(base + '/api/rooms/does-not-exist')
    add('unknown room is refused (no data leak)', status in (401, 403, 404), f'HTTP {status}')
    return out


def check_sprite_gone(name: str, token_file: Path) -> list[dict[str, object]]:
    token = token_file.expanduser().read_text(encoding='utf-8').strip()
    status, _, _ = _get(API + name, {'Authorization': f'Bearer {token}'})
    gone = status == 404
    detail = 'HTTP 404: the Sprites API reports it no longer exists (not proof of a storage wipe)'
    return [
        {
            'check': f'Sprites API 404 for {name}',
            'ok': gone,
            'detail': detail if gone else f'HTTP {status}',
        }
    ]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument('--base', required=True)
    p.add_argument('--owner-approved', action='store_true', help='required: the owner runs this')
    p.add_argument('--sprite', help='a room Sprite name to confirm gone (needs --token-file)')
    p.add_argument('--token-file', type=Path)
    p.add_argument('--evidence', type=Path, help='write a JSON evidence file here')
    a = p.parse_args(argv)
    if not a.owner_approved:
        print(
            'Refusing: pass --owner-approved to confirm the owner chose to run this.',
            file=sys.stderr,
        )
        return 2
    if bool(a.sprite) != bool(a.token_file):
        print('--sprite and --token-file go together.', file=sys.stderr)
        return 2
    results = check_desk(a.base)
    if a.sprite:
        results += check_sprite_gone(a.sprite, a.token_file)
    for r in results:
        print(('PASS ' if r['ok'] else 'FAIL ') + f'{r["check"]}: {r["detail"]}')
    if a.evidence:
        a.evidence.write_text(
            json.dumps({'base': a.base, 'at': int(time.time()), 'results': results}, indent=2),
            encoding='utf-8',
        )
    return 0 if all(r['ok'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
