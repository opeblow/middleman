from __future__ import annotations

import json

import pytest

from middleman.adapters import deepgram
from middleman.adapters.deepgram import DeepgramAdapter


def test_listen_sends_binary_audio_type_and_smart_format(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    def request(
        url: str,
        method: str,
        *,
        body: bytes | None = None,
        content_type: str | None = None,
    ) -> tuple[int, bytes]:
        captured.update(url=url, method=method, body=body, content_type=content_type)
        response = {'results': {'channels': [{'alternatives': [{'transcript': '850,000 naira'}]}]}}
        return 200, json.dumps(response).encode()

    monkeypatch.setattr(deepgram, '_request', request)
    audio = b'\x00\x01audio-bytes'
    transcript = DeepgramAdapter('https://gateway.example').listen(audio, 'audio/webm')

    assert transcript == '850,000 naira'
    assert captured == {
        'url': 'https://gateway.example/v1/listen?smart_format=true',
        'method': 'POST',
        'body': audio,
        'content_type': 'audio/webm',
    }
