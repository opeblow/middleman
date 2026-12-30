from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request


class AdapterError(RuntimeError):
    pass


class UnverifiedAdapterError(AdapterError):
    """Raised when a real service path is unconfirmed until its Dec 30 spike."""


def _request(
    url: str,
    method: str,
    *,
    body: bytes | None = None,
    content_type: str | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, method=method)
    if content_type:
        req.add_header('Content-Type', content_type)
    for key, value in (headers or {}).items():
        req.add_header(key, value)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except urllib.error.URLError as exc:
        raise AdapterError(str(exc)) from exc


def _json_body(data: object) -> bytes:
    return json.dumps(data, separators=(',', ':')).encode('utf-8')
