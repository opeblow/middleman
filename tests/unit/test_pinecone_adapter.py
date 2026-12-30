from __future__ import annotations

import json
from collections.abc import Callable

import pytest

from middleman.adapters.http import AdapterError
from middleman.adapters.pinecone import API_VERSION, INDEX_NAME, PineconeAdapter, PineconeSeedError
from middleman.domain.conditions import (
    MODES,
    SUGGESTION_THRESHOLD,
    condition_ids,
    suggest_conditions,
)
from middleman.domain.rules import Mode

Request = Callable[..., tuple[int, bytes]]


def _capture(
    responses: list[tuple[int, bytes]],
    calls: list[dict[str, object]],
) -> Request:
    def fake_request(url: str, method: str, **kwargs: object) -> tuple[int, bytes]:
        calls.append({'url': url, 'method': method, **kwargs})
        return responses.pop(0)

    return fake_request


def test_search_posts_records_search_and_returns_id_score() -> None:
    calls: list[dict[str, object]] = []
    payload = {
        'result': {
            'hits': [
                {'_id': 'pets', '_score': 0.62, 'fields': {'text': 'Pets allowed'}},
                {'_id': 'parking', '_score': 0.25, 'fields': {'text': 'Parking'}},
            ]
        }
    }
    adapter = PineconeAdapter(
        'https://pinecone.gateway/',
        request=_capture([(200, json.dumps(payload).encode())], calls),
    )

    assert adapter.suggest('rent', 'pets allowed') == [('pets', 0.62), ('parking', 0.25)]
    call = calls[0]
    assert call['url'] == (
        f'https://pinecone.gateway/indexes/{INDEX_NAME}/records/namespaces/rent/search'
    )
    assert call['method'] == 'POST'
    assert call['content_type'] == 'application/json'
    assert call['headers'] == {'X-Pinecone-Api-Version': API_VERSION}
    assert json.loads(call['body']) == {'query': {'inputs': {'text': 'pets allowed'}, 'top_k': 5}}


def test_search_uses_text_field_override_and_never_sets_api_key() -> None:
    calls: list[dict[str, object]] = []
    adapter = PineconeAdapter(
        'https://pinecone.gateway',
        'chunk_text',
        request=_capture([(200, b'{"result":{"hits":[]}}')], calls),
    )

    assert adapter.suggest('price', 'delivery included') == []
    headers = dict(calls[0]['headers'])
    assert 'Api-Key' not in headers
    assert headers['X-Pinecone-Api-Version'] == API_VERSION
    assert json.loads(calls[0]['body']) == {
        'query': {'inputs': {'chunk_text': 'delivery included'}, 'top_k': 5}
    }


def test_search_error_reports_status_without_response_body() -> None:
    secret = 'private-user-limit-999'
    adapter = PineconeAdapter(
        'https://pinecone.gateway',
        request=_capture([(400, f'error: {secret}'.encode())], []),
    )

    with pytest.raises(AdapterError, match='Pinecone search returned 400') as exc:
        adapter.suggest('rent', secret)
    assert secret not in str(exc.value)


def test_seed_uploads_fixed_list_ndjson_per_mode() -> None:
    calls: list[dict[str, object]] = []
    adapter = PineconeAdapter(
        'https://pinecone.gateway',
        request=_capture([(201, b'') for _ in MODES], calls),
    )

    adapter.seed()
    assert len(calls) == len(MODES)
    for call, (mode, spec) in zip(calls, MODES.items(), strict=True):
        assert call['url'] == (
            f'https://pinecone.gateway/indexes/{INDEX_NAME}/records/namespaces/{mode}/upsert'
        )
        assert call['method'] == 'POST'
        assert call['content_type'] == 'application/x-ndjson'
        assert call['headers'] == {'X-Pinecone-Api-Version': API_VERSION}
        records = [json.loads(line) for line in call['body'].decode().splitlines()]
        assert [r['_id'] for r in records] == [c.id for c in spec.conditions]
        assert all('text' in r for r in records)
        assert all('private' not in r['text'] for r in records)


def test_seed_failure_reports_redacted_status() -> None:
    secret = 'private-user-limit-999'
    calls: list[dict[str, object]] = []
    adapter = PineconeAdapter(
        'https://pinecone.gateway',
        request=_capture([(201, b''), (500, f'bad {secret}'.encode())], calls),
    )

    with pytest.raises(PineconeSeedError, match='status: 500') as exc:
        adapter.seed()
    assert secret not in str(exc.value)
    assert len(calls) == 2


@pytest.mark.parametrize('mode', ['rent', 'price', 'salary', 'mistletoe'])
def test_seed_uses_only_known_condition_ids(mode: Mode) -> None:
    assert condition_ids(mode)
    assert all(c.phrases for c in MODES[mode].conditions)


def test_threshold_suits_cosine_similarity_scores() -> None:
    assert 0.4 <= SUGGESTION_THRESHOLD <= 0.6
    matches = [('pets', 0.62), ('parking', 0.3), ('water', 0.51)]
    assert suggest_conditions('rent', matches) == ['pets', 'water']
