from __future__ import annotations

import json

from middleman.security.signatures import sign_body

from .conftest import LocalApp
from .test_flow import call, sign_in


def test_receipt_pending_can_retry_after_box_recovers(local_app: LocalApp) -> None:
    app = local_app
    alice = sign_in(app, 'alice')
    status, _, response = call(
        app,
        'POST',
        f'{app.desk_url}/api/rooms',
        json.dumps({'mode': 'rent', 'role': 'tenant'}).encode(),
        {**alice, 'Content-Type': 'application/json'},
    )
    assert status == 201, response
    room_id = json.loads(response)['id']
    service = app.sprites.desk_service
    assert service is not None
    row = service.repo.get(room_id)
    assert row is not None
    key = bytes.fromhex(row.room_key)

    verdict = json.dumps({'room': room_id, 'outcome': 'overlap'}, separators=(',', ':')).encode()
    signature = sign_body(verdict, key)
    app.bundle.box.fail = True
    status, _, response = call(
        app,
        'POST',
        f'{app.desk_url}/api/verdict',
        verdict,
        {'Content-Type': 'application/json', 'X-Signature': signature},
    )
    assert status == 200, response

    receipt_url = f'{app.desk_url}/api/rooms/{room_id}/receipt'
    status, _, response = call(app, 'GET', receipt_url, headers=alice)
    assert status == 503
    assert 'Receipt pending' in response

    app.bundle.box.fail = False
    status, _, response = call(app, 'GET', receipt_url, headers=alice)
    assert status == 200
    assert room_id in response and 'overlap' in response

    status, _, response = call(
        app,
        'POST',
        f'{app.desk_url}/api/verdict',
        verdict,
        {'Content-Type': 'application/json', 'X-Signature': signature},
    )
    assert status == 200, response
