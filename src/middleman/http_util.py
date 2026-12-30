from __future__ import annotations

import html
import json
import urllib.parse
from http.server import BaseHTTPRequestHandler

MAX_AUDIO_BYTES = 2 * 1024 * 1024
MAX_JSON_BYTES = 64 * 1024


def content_security_policy(form_action: str = "'self'") -> str:
    return (
        "default-src 'self'; script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        f"connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action {form_action}"
    )


class HttpError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def read_body(handler: BaseHTTPRequestHandler, limit: int) -> bytes:
    raw = handler.headers.get('Content-Length')
    if raw is None:
        return b''
    try:
        length = int(raw)
    except ValueError as exc:
        raise HttpError(400, 'bad content length') from exc
    if length < 0:
        raise HttpError(400, 'bad content length')
    if length > limit:
        remaining = min(length, MAX_AUDIO_BYTES * 4)
        while remaining > 0:
            chunk = handler.rfile.read(min(65536, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
        raise HttpError(413, 'payload too large')
    return handler.rfile.read(length)


def read_json(handler: BaseHTTPRequestHandler) -> dict[str, object]:
    body = read_body(handler, MAX_JSON_BYTES)
    try:
        data = json.loads(body)
    except ValueError as exc:
        raise HttpError(400, 'invalid json') from exc
    if not isinstance(data, dict):
        raise HttpError(400, 'expected object')
    return data


def send_json(
    handler: BaseHTTPRequestHandler, status: int, data: object, extra: dict[str, str] | None = None
) -> None:
    body = json.dumps(data, separators=(',', ':')).encode('utf-8')
    send_bytes(handler, status, body, 'application/json; charset=utf-8', extra)


def send_bytes(
    handler: BaseHTTPRequestHandler,
    status: int,
    body: bytes,
    content_type: str,
    extra: dict[str, str] | None = None,
) -> None:
    handler.send_response(status)
    handler.send_header('Content-Type', content_type)
    handler.send_header('Content-Length', str(len(body)))
    handler.send_header('Cache-Control', 'no-store')
    handler.send_header('X-Content-Type-Options', 'nosniff')
    handler.send_header('Referrer-Policy', 'no-referrer')
    handler.send_header('X-Frame-Options', 'DENY')
    extra_headers = extra or {}
    policy = next(
        (value for key, value in extra_headers.items() if key.lower() == 'content-security-policy'),
        content_security_policy(),
    )
    handler.send_header('Content-Security-Policy', policy)
    for key, value in extra_headers.items():
        if key.lower() == 'content-security-policy':
            continue
        handler.send_header(key, value)
    handler.end_headers()
    handler.wfile.write(body)


def send_html(
    handler: BaseHTTPRequestHandler, status: int, body: str, extra: dict[str, str] | None = None
) -> None:
    send_bytes(handler, status, body.encode('utf-8'), 'text/html; charset=utf-8', extra)


def redirect(
    handler: BaseHTTPRequestHandler, location: str, extra: dict[str, str] | None = None
) -> None:
    headers = {'Location': location}
    if extra:
        headers.update(extra)
    send_bytes(handler, 302, b'', 'text/plain', headers)


def parse_query(path: str) -> tuple[str, dict[str, str]]:
    parts = urllib.parse.urlsplit(path)
    query = {k: v[0] for k, v in urllib.parse.parse_qs(parts.query).items()}
    return parts.path, query


def escape(value: object) -> str:
    return html.escape(str(value), quote=True)
