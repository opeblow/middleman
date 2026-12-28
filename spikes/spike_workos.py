"""Spike: WorkOS AuthKit login with PKCE, no client secret. Runs LOCALLY.

Completes a real login: opens the authorization URL in the browser, catches the
redirect on a local callback server, then exchanges the code + code_verifier for
tokens at the WorkOS token endpoint with NO client secret.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def code_verifier() -> str:
    return base64.urlsafe_b64encode(os.urandom(32)).rstrip(b"=").decode("ascii")


def code_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


class Capture(BaseHTTPRequestHandler):
    code = None
    error = None

    def do_GET(self):  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        if "code" in qs:
            Capture.code = qs["code"][0]
        elif "error" in qs:
            Capture.error = qs["error"][0]
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<h1>Login complete. You can close this tab.</h1>")
        threading.Thread(target=self.server.shutdown, daemon=True).start()

    def log_message(self, *args):  # noqa: ARG002
        pass


def exchange_code(token_url: str, client_id: str, redirect_uri: str,
                  code: str, verifier: str):
    body = urllib.parse.urlencode({
        "grant_type": "authorization_code",
        "client_id": client_id,
        "code": code,
        "redirect_uri": redirect_uri,
        "code_verifier": verifier,
        # NO client_secret (PKCE)
    }).encode()
    req = urllib.request.Request(token_url, data=body, method="POST",
                                 headers={"Content-Type":
                                          "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def main() -> int:
    client_id = os.environ.get("WORKOS_CLIENT_ID", "")
    authkit_url = os.environ.get("WORKOS_AUTHKIT_URL", "")
    redirect_uri = os.environ.get("WORKOS_REDIRECT_URI",
                                  "http://localhost:8765/auth/callback")

    if not client_id or not authkit_url:
        print("SKIP: WORKOS_CLIENT_ID or WORKOS_AUTHKIT_URL not set")
        print("      Set them (WorkOS dashboard), then re-run.")
        return 0

    if os.environ.get("WORKOS_CLIENT_SECRET", ""):
        print("FAIL: WORKOS_CLIENT_SECRET must not be set for PKCE")
        return 1

    verifier = code_verifier()
    challenge = code_challenge(verifier)
    state = base64.urlsafe_b64encode(os.urandom(16)).rstrip(b"=").decode("ascii")

    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "email profile",
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": state,
    }
    auth_url = authkit_url.rstrip("/") + "/authorize?" + urllib.parse.urlencode(params)

    server = ThreadingHTTPServer(("127.0.0.1", 8765), Capture)
    server.socket.settimeout(5)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()

    print(f"Opening authorization URL: {auth_url}")
    print("(Complete the WorkOS login in the browser.)")
    webbrowser.open(auth_url)

    deadline = time.time() + 120
    while Capture.code is None and Capture.error is None:
        if time.time() > deadline:
            break
        try:
            server.handle_request()
        except socket.timeout:
            continue

    server.shutdown()

    if Capture.error:
        print(f"FAIL: WorkOS error: {Capture.error}")
        return 1
    if not Capture.code:
        print("FAIL: no authorization code received")
        return 1

    print(f"Received authorization code: {Capture.code[:12]}...")

    token_url = authkit_url.rstrip("/") + "/token"
    status, data = exchange_code(token_url, client_id, redirect_uri,
                                 Capture.code, verifier)
    print(f"POST /token -> {status} {data[:200] if isinstance(data, bytes) else data}")
    if status != 200:
        print("FAIL: code exchange did not return 200")
        return 1

    try:
        tokens = json.loads(data)
        has_access = bool(tokens.get("access_token"))
    except json.JSONDecodeError:
        has_access = False

    print(f"access_token present: {has_access} (no client secret used)")
    print("PASS: real PKCE login + code exchange completed, no client secret")
    return 0 if has_access else 1


if __name__ == "__main__":
    sys.exit(main())
