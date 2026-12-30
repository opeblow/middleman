"""Unverified direct Sprites API lifecycle spike; run only inside mm-desk."""

from __future__ import annotations

import secrets
import sys
import time
import urllib.error
import urllib.request

from middleman.adapters.http import AdapterError
from middleman.adapters.sprites import SpritesAdapter


def main() -> int:
    sprites = SpritesAdapter()
    name = f'mm-room-test-{secrets.token_hex(4)}'
    created = False
    try:
        url = sprites.create_room(name)
        created = True
        server = b"""from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.path == '/health' else 404)
        self.end_headers()
        self.wfile.write(b'{\"ok\":true}' if self.path == '/health' else b'')
    def log_message(self, *args): pass
ThreadingHTTPServer(('0.0.0.0', 8080), H).serve_forever()
"""
        sprites.write_file(name, 'room/server.py', server, working_dir='/home/sprite/app')
        sprites.start_service(
            name,
            'room',
            'python3',
            ['room/server.py'],
            '/home/sprite/app',
            {},
            8080,
        )
        deadline = time.monotonic() + 45
        healthy = False
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(f'{url.rstrip("/")}/health', timeout=5) as response:
                    healthy = response.status == 200
            except (urllib.error.URLError, TimeoutError):
                time.sleep(1)
                continue
            if healthy:
                break
        print(f'Room service healthy: {healthy}')
        if not healthy:
            return 1
        sprites.destroy_room(name)
        created = False
        if sprites.get_room(name):
            print('Room still exists after destroy.')
            return 1
        print('Direct Sprites API create/write/start/delete check passed.')
        return 0
    except AdapterError:
        print('Direct Sprites API spike failed; see desk service status without printing response data.')
        return 1
    finally:
        if created:
            try:
                sprites.destroy_room(name)
            except AdapterError:
                pass


if __name__ == '__main__':
    sys.exit(main())
