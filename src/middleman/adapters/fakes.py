from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from middleman.domain.conditions import conditions_for
from middleman.domain.rules import Mode

from .http import AdapterError
from .workos import pkce_pair


@dataclass
class FakeRoom:
    name: str
    url: str
    files: dict[str, bytes] = field(default_factory=dict)
    write_working_dirs: dict[str, str] = field(default_factory=dict)
    service: dict[str, object] | None = None
    alive: bool = True


class FakeSpritesAdapter:
    """In-memory stand-in for the direct Sprites API adapter (local only, no Fly calls)."""

    def __init__(self, room_base_url: str = 'http://localhost:8766', capacity: int = 2) -> None:
        self.room_base_url = room_base_url.rstrip('/')
        self.capacity = capacity
        self.rooms: dict[str, FakeRoom] = {}

    def create_room(self, name: str, *, public: bool = True) -> str:
        if not name.startswith('mm-room-'):
            raise AdapterError('refusing name without mm-room- prefix')
        if sum(1 for r in self.rooms.values() if r.alive) >= self.capacity:
            raise AdapterError('No computer available right now')
        url = f'{self.room_base_url}/r/{name}/'
        self.rooms[name] = FakeRoom(name=name, url=url)
        return url

    def write_file(
        self,
        name: str,
        path: str,
        data: bytes,
        *,
        working_dir: str = '/home/sprite/app',
    ) -> None:
        room = self._get(name)
        room.files[path] = data
        room.write_working_dirs[path] = working_dir

    def start_service(
        self,
        name: str,
        service: str,
        cmd: str,
        args: list[str],
        directory: str,
        env: dict[str, str],
        http_port: int,
    ) -> None:
        room = self._get(name)
        room.service = {
            'service': service,
            'cmd': cmd,
            'args': args,
            'dir': directory,
            'env': dict(env),
            'http_port': http_port,
        }

    def destroy_room(self, name: str) -> None:
        room = self.rooms.get(name)  # like the real API, destroying a missing room is fine
        if room is not None:
            room.alive = False

    def get_room(self, name: str) -> bool:
        room = self.rooms.get(name)
        return bool(room and room.alive)

    def is_alive(self, name: str) -> bool:
        return self.get_room(name)

    def _get(self, name: str) -> FakeRoom:
        room = self.rooms.get(name)
        if room is None or not room.alive:
            raise AdapterError('room not found')
        return room


class FakeDeepgramAdapter:
    """Deterministic local STT/TTS: audio bytes are treated as the spoken text."""

    def __init__(self, transcripts: dict[bytes, str] | None = None) -> None:
        self.transcripts = transcripts or {}
        self.speak_calls: list[str] = []
        self.listen_calls: list[tuple[bytes, str | None]] = []

    def listen(self, audio: bytes, content_type: str | None = None) -> str:
        self.listen_calls.append((audio, content_type))
        if audio in self.transcripts:
            return self.transcripts[audio]
        return audio.decode('utf-8', errors='replace').strip()

    def speak(self, text: str) -> bytes:
        self.speak_calls.append(text)
        return b'\x00' * 16


class FakePineconeAdapter:
    """Matches the fixed condition phrase list locally; stores nothing."""

    def __init__(self) -> None:
        self.fail = False
        self.calls: list[str] = []

    def seed(self) -> None:
        return None

    def suggest(self, mode: Mode, text: str) -> list[tuple[str, float]]:
        self.calls.append(text)
        if self.fail:
            raise AdapterError('pinecone down')
        lower = text.lower()
        out: list[tuple[str, float]] = []
        for cond in conditions_for(mode):
            if any(phrase.strip().lower() in lower for phrase in cond.phrases):
                out.append((cond.id, 0.9))
        return out


class FakeBoxAdapter:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.fail = False

    def upload_receipt(self, name: str, content: bytes) -> str:
        if self.fail:
            raise AdapterError('box unavailable')
        file_id = hashlib.sha256(f'{name}:{len(self.files)}'.encode()).hexdigest()[:16]
        self.files[file_id] = content
        return file_id

    def read_receipt(self, file_id: str) -> bytes:
        if file_id not in self.files:
            raise AdapterError('file not found')
        return self.files[file_id]


class FakeWorkOSAdapter:
    def __init__(self, desk_url: str = 'http://localhost:8765') -> None:
        self.desk_url = desk_url.rstrip('/')
        self._pending: dict[str, tuple[str, str]] = {}

    def authorization_url(self, state: str, code_challenge: str, redirect_uri: str) -> str:
        self._pending[state] = ('fake-code-' + state, redirect_uri)
        return f'{self.desk_url}/auth/fake-login?state={state}'

    def exchange_code(self, code: str, code_verifier: str, redirect_uri: str) -> str:
        return 'user-' + code.removeprefix('fake-code-')

    @staticmethod
    def pkce_pair() -> tuple[str, str]:
        return pkce_pair()
