from __future__ import annotations

from middleman.domain.rules import Mode

from .http import UnverifiedAdapterError


class PineconeAdapter:
    """Real adapter: exact hosted-inference gateway paths unconfirmed until Dec 30 spike."""

    def __init__(self, gateway: str) -> None:
        self.gateway = gateway.rstrip('/')

    def suggest(self, mode: Mode, text: str) -> list[tuple[str, float]]:
        raise UnverifiedAdapterError(
            'Pinecone embed/query gateway paths unconfirmed; verify with spike_sponsors.py on Dec 30'
        )
