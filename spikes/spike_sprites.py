"""Spike: Sprites lifecycle through the custom connector, run INSIDE a Sprite (Sprites 1).

Discovers the sprites-api gateway URL with `curl https://api.sprites.dev/v1/gateway/list`.
No Sprites key or token anywhere in this script or its environment.

Usage (inside the mm-desk Sprite): python3 spike_sprites.py

Creates mm-room-test-<hex>, writes a tiny /health server, starts it as a service,
polls /health, DELETEs the Sprite, then GETs expecting 404. Cleans up in finally.
Runs once from the terminal, not as a service.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request


def connector_gateway(provider: str) -> str:
    """Sprites 1: list connected providers and return a gateway_base_url for <provider>."""
    result = subprocess.run(
        ["curl", "-sS", "https://api.sprites.dev/v1/gateway/list"],
        capture_output=True, text=True, check=True,
    )
    data = json.loads(result.stdout)
    for conn in data.get("connections", []):
        if conn.get("provider") == provider:
            return conn["gateway_base_url"]
    raise RuntimeError(f"No connected gateway for provider: {provider}")


def request(method: str, url: str, body: bytes | None = None,
            content_type: str | None = None, timeout: int = 30):
    headers: dict[str, str] = {}
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except Exception as exc:  # noqa: BLE001
        return 0, f"REQUEST_ERROR: {exc!r}".encode()


def main() -> int:
    base = connector_gateway("sprites-api")
    print(f"sprites-api gateway: {base}")

    name = f"mm-room-test-{os.urandom(4).hex()}"
    print(f"sprite name: {name}")

    created = False
    try:
        # 1. POST create (name starts with mm-room-)
        body = json.dumps({"name": name, "url_settings": {"auth": "public"}}).encode()
        status, data = request("POST", f"{base}/v1/sprites", body, "application/json")
        print(f"POST /v1/sprites -> {status} {data[:120]}")
        if status != 201:
            print("FAIL: create did not return 201")
            return 1
        sprite = json.loads(data)
        sprite_url = sprite["url"]
        created = True

        # 2. PUT fs/write with raw bytes (application/octet-stream)
        server_py = "\n".join([
            "from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer",
            "",
            "class H(BaseHTTPRequestHandler):",
            "    def do_GET(self):",
            "        if self.path == \"/health\":",
            "            self.send_response(200)",
            "            self.send_header(\"Content-Type\", \"application/json\")",
            "            self.end_headers()",
            "            self.wfile.write(b'{\"ok\":true}')",
            "        else:",
            "            self.send_response(404)",
            "            self.end_headers()",
            "    def log_message(self, *a): pass",
            "",
            "ThreadingHTTPServer((\"0.0.0.0\", 8080), H).serve_forever()",
            "",
        ]).encode()
        files = {
            "/home/sprite/app/room/server.py": server_py,
            "/home/sprite/app/room/state.json": b"{}\n",
        }
        for path, content in files.items():
            status, data = request("PUT",
                                   f"{base}/v1/sprites/{name}/fs/write?path={path}",
                                   content, "application/octet-stream")
            print(f"PUT fs/write {path} -> {status} {data[:80]}")
            if status not in (200, 201, 204):
                print("FAIL: file write rejected")
                return 1

        # 3. PUT service (start the tiny /health server on the new Sprite)
        body = json.dumps({
            "cmd": "python3", "args": ["-m", "room.server"],
            "dir": "/home/sprite/app", "env": {}, "http_port": 8080,
        }).encode()
        status, data = request("PUT", f"{base}/v1/sprites/{name}/services/room",
                               body, "application/json")
        print(f"PUT services/room -> {status} {data[:120]}")
        if status not in (200, 201, 202, 204):
            print("FAIL: service start rejected")
            return 1

        # 4. Poll /health on the new Sprite (bounded)
        healthy = False
        deadline = time.time() + 45
        while time.time() < deadline:
            status, data = request("GET", f"{sprite_url}/health", timeout=5)
            if status == 200 and b'"ok":true' in data:
                healthy = True
                break
            time.sleep(1)
        print(f"GET <url>/health -> healthy={healthy}")
        if not healthy:
            print("FAIL: room did not become healthy")
            return 1

        # 5. DELETE the Sprite
        status, data = request("DELETE", f"{base}/v1/sprites/{name}")
        print(f"DELETE /v1/sprites/{name} -> {status} {data[:80]}")
        if status not in (200, 202, 204):
            print("FAIL: delete not accepted")
            return 1

        # 6. GET expecting 404
        status, data = request("GET", f"{base}/v1/sprites/{name}")
        print(f"GET /v1/sprites/{name} -> {status} {data[:80]}")
        if status != 404:
            print("FAIL: GET did not return 404 after delete")
            return 1

        print("PASS: create/write/start/poll/delete/GET-404 verified inside Sprite, "
              "no Sprites token anywhere")
        return 0
    finally:
        if created:
            # Best-effort cleanup if we exited before DELETE succeeded.
            try:
                request("DELETE", f"{base}/v1/sprites/{name}", timeout=10)
            except Exception:  # noqa: BLE001
                pass


if __name__ == "__main__":
    sys.exit(main())
