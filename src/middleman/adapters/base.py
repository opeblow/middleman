from __future__ import annotations

from typing import Protocol

from middleman.domain.rules import Mode


class SpriteAdapter(Protocol):
    def create_room(self, name: str, *, public: bool = True) -> str: ...
    def write_file(
        self,
        name: str,
        path: str,
        data: bytes,
        *,
        working_dir: str = '/home/sprite/app',
    ) -> None: ...
    def start_service(
        self,
        name: str,
        service: str,
        cmd: str,
        args: list[str],
        directory: str,
        env: dict[str, str],
        http_port: int,
    ) -> None: ...
    def destroy_room(self, name: str) -> None: ...
    def get_room(self, name: str) -> bool: ...


class DeepgramAdapter(Protocol):
    def listen(self, audio: bytes, content_type: str | None = None) -> str: ...
    def speak(self, text: str) -> bytes: ...


class PineconeAdapter(Protocol):
    def suggest(self, mode: Mode, text: str) -> list[tuple[str, float]]: ...
    def seed(self) -> None: ...


class BoxAdapter(Protocol):
    def upload_receipt(self, name: str, content: bytes) -> str: ...
    def read_receipt(self, file_id: str) -> bytes: ...


class WorkOSAdapter(Protocol):
    def authorization_url(self, state: str, code_challenge: str, redirect_uri: str) -> str: ...
    def exchange_code(self, code: str, code_verifier: str, redirect_uri: str) -> str: ...
