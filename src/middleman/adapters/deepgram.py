from __future__ import annotations

import json

from .http import AdapterError, _json_body, _request


class DeepgramAdapter:
    """Real adapter: Deepgram listen and speak through the gateway."""

    def __init__(self, gateway: str) -> None:
        self.gateway = gateway.rstrip('/')

    def _require(self) -> str:
        if not self.gateway:
            raise AdapterError('DEEPGRAM_GATEWAY not set (run locally with MM_MODE=fake)')
        return self.gateway

    def listen(self, audio: bytes, content_type: str | None = None) -> str:
        base = self._require()
        status, body = _request(
            f'{base}/v1/listen?smart_format=true',
            'POST',
            body=audio,
            content_type=content_type or 'application/octet-stream',
        )
        if status != 200:
            raise AdapterError(f'listen returned {status}')
        data = json.loads(body)
        try:
            return str(data['results']['channels'][0]['alternatives'][0]['transcript'])
        except (KeyError, IndexError, TypeError) as exc:
            raise AdapterError('unexpected listen response') from exc

    def speak(self, text: str) -> bytes:
        base = self._require()
        status, body = _request(
            f'{base}/v1/speak?model=aura-asteria-en',
            'POST',
            body=_json_body({'text': text}),
            content_type='application/json',
        )
        if status != 200:
            raise AdapterError(f'speak returned {status}')
        return body
