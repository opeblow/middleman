from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from middleman.domain.conditions import MODES
from middleman.domain.rules import Mode

from .http import AdapterError, _json_body, _request

INDEX_NAME = 'middleman-conditions'
API_VERSION = '2026-10'
TOP_K = 5

HttpRequest = Callable[..., tuple[int, bytes]]


class PineconeSeedError(AdapterError):
    def __init__(self, mode: str, status: int | None = None) -> None:
        super().__init__(f'Pinecone seed failed for {mode} (status: {status})')
        self.mode = mode
        self.status = status


class PineconeAdapter:
    """Real adapter: fixed-list records search/upsert through the Pinecone gateway."""

    def __init__(
        self, gateway: str, text_field: str = 'text', *, request: HttpRequest = _request
    ) -> None:
        self.gateway = gateway.rstrip('/')
        self.text_field = text_field.strip() or 'text'
        self._request = request

    def _require(self) -> str:
        if not self.gateway:
            raise AdapterError('PINECONE_GATEWAY not set (run locally with MM_MODE=fake)')
        return self.gateway

    def _url(self, mode: Mode, action: str) -> str:
        return f'{self._require()}/indexes/{INDEX_NAME}/records/namespaces/{mode}/{action}'

    def suggest(self, mode: Mode, text: str) -> list[tuple[str, float]]:
        body = _json_body({'query': {'inputs': {self.text_field: text}, 'top_k': TOP_K}})
        status, resp = self._request(
            self._url(mode, 'search'),
            'POST',
            body=body,
            content_type='application/json',
            headers={'X-Pinecone-Api-Version': API_VERSION},
        )
        if status != 200:
            raise AdapterError(f'Pinecone search returned {status}')
        try:
            data: Any = json.loads(resp)
            hits = data['result']['hits']
            return [(str(hit['_id']), float(hit['_score'])) for hit in hits]
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise AdapterError('unexpected Pinecone search response') from exc

    def seed(self) -> None:
        for mode, spec in MODES.items():
            lines = [
                _json_body(
                    {
                        '_id': cond.id,
                        self.text_field: f'{cond.label}: {", ".join(cond.phrases)}',
                    }
                )
                for cond in spec.conditions
            ]
            status, _ = self._request(
                self._url(mode, 'upsert'),
                'POST',
                body=b'\n'.join(lines) + b'\n',
                content_type='application/x-ndjson',
                headers={'X-Pinecone-Api-Version': API_VERSION},
            )
            if status not in (200, 201, 202):
                raise PineconeSeedError(mode, status)
