"""Spike: Deepgram, Pinecone, Box through connectors, run INSIDE a Sprite.

Discovers each gateway URL with `sprite-env connectors find <provider>`.
No sponsor key or token anywhere in this script or its environment.

Usage (inside a test Sprite): python spike_sponsors.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request


def connector_gateway(provider: str) -> str:
    result = subprocess.run(
        ["sprite-env", "connectors", "find", provider],
        capture_output=True, text=True, check=True,
    )
    output = result.stdout.strip()
    try:
        data = json.loads(output)
        if isinstance(data, dict):
            for key in ("url", "gateway", "gateway_url", "endpoint"):
                if key in data:
                    return str(data[key])
        return output
    except json.JSONDecodeError:
        return output


def request(method: str, url: str, body: bytes | None = None,
            content_type: str | None = None, accept: str | None = None,
            timeout: int = 60):
    headers: dict[str, str] = {}
    if content_type:
        headers["Content-Type"] = content_type
    if accept:
        headers["Accept"] = accept
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except Exception as exc:  # noqa: BLE001
        return 0, f"REQUEST_ERROR: {exc!r}".encode()


def spike_deepgram(base: str) -> bool:
    # TTS first -> audio bytes
    body = json.dumps({"text": "You overlap."}).encode()
    status, audio = request("POST", f"{base}/v1/speak", body, "application/json",
                            accept="audio/mpeg")
    print(f"Deepgram /v1/speak -> {status} "
          f"{len(audio) if isinstance(audio, bytes) else 0} bytes")
    if status != 200:
        print(f"  {audio[:120] if isinstance(audio, bytes) else audio}")
        return False
    # STT on that audio
    status, text = request("POST", f"{base}/v1/listen", audio, "audio/mpeg")
    print(f"Deepgram /v1/listen -> {status} {text[:200] if isinstance(text, bytes) else text}")
    return status == 200


def spike_pinecone(base: str) -> bool:
    # Embed (hosted inference: llama-text-embed-v2)
    body = json.dumps({"inputs": ["caution fee"], "model": "llama-text-embed-v2"}).encode()
    status, emb = request("POST", f"{base}/v1/embed", body, "application/json")
    print(f"Pinecone embed -> {status} {emb[:120] if isinstance(emb, bytes) else emb}")
    if status != 200:
        return False
    # Query index
    body = json.dumps({"vector": [0.1] * 128, "top_k": 5}).encode()
    status, q = request("POST", f"{base}/v1/query", body, "application/json")
    print(f"Pinecone query -> {status} {q[:200] if isinstance(q, bytes) else q}")
    return status == 200


def spike_box(base: str) -> bool:
    # Upload a small file (attributes before file, per Box connector)
    attributes = json.dumps({"name": "spike-test.txt", "parent": {"id": "0"}})
    body = (b"--boundary\r\nContent-Disposition: form-data; name=\"attributes\"\r\n\r\n"
            + attributes.encode() + b"\r\n"
            b"--boundary\r\nContent-Disposition: form-data; name=\"file\"; "
            b'filename="spike-test.txt"\r\nContent-Type: text/plain\r\n\r\n'
            b"hello\r\n--boundary--\r\n")
    status, resp = request("POST", f"{base}/upload/files/content", body,
                           "multipart/form-data; boundary=boundary")
    print(f"Box upload -> {status} {resp[:200] if isinstance(resp, bytes) else resp}")
    if status not in (200, 201, 202):
        return False
    # Try to read it back
    try:
        data = json.loads(resp)
        file_id = (data.get("entries") or [{}])[0].get("id")
    except Exception:
        file_id = None
    if file_id:
        status, content = request("GET", f"{base}/files/{file_id}/content")
        print(f"Box download -> {status} {content[:80] if isinstance(content, bytes) else content}")
        return status == 200
    return True


def main() -> int:
    results = []

    dg = connector_gateway("deepgram")
    print(f"deepgram gateway: {dg}")
    results.append(("deepgram", spike_deepgram(dg)))

    pc = connector_gateway("pinecone")
    print(f"pinecone gateway: {pc}")
    results.append(("pinecone", spike_pinecone(pc)))

    bx = connector_gateway("box")
    print(f"box gateway: {bx}")
    results.append(("box", spike_box(bx)))

    for name, ok in results:
        print(f"{name}: {'PASS' if ok else 'FAIL'}")
    return 0 if all(ok for _, ok in results) else 1


if __name__ == "__main__":
    sys.exit(main())
