from __future__ import annotations

import base64
import hashlib
import json
import secrets
import urllib.parse

from .http import UnverifiedAdapterError, _json_body, _request


def pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
    )
    return verifier, challenge


class WorkOSAdapter:
    """Real adapter: AuthKit PKCE, no client secret. Confirm with spike_workos.py on Dec 30."""

    def __init__(self, client_id: str, authkit_url: str) -> None:
        self.client_id = client_id
        self.authkit_url = authkit_url.rstrip('/')

    def _require(self) -> str:
        if not self.client_id or not self.authkit_url:
            raise UnverifiedAdapterError('WORKOS_CLIENT_ID / WORKOS_AUTHKIT_URL not set')
        return self.authkit_url

    def authorization_url(self, state: str, code_challenge: str, redirect_uri: str) -> str:
        base = self._require()
        params = urllib.parse.urlencode(
            {
                'client_id': self.client_id,
                'response_type': 'code',
                'redirect_uri': redirect_uri,
                'state': state,
                'code_challenge': code_challenge,
                'code_challenge_method': 'S256',
                'provider': 'authkit',
            }
        )
        return f'{base}/user_management/authorize?{params}'

    def exchange_code(self, code: str, code_verifier: str, redirect_uri: str) -> str:
        base = self._require()
        status, body = _request(
            f'{base}/user_management/authenticate',
            'POST',
            body=_json_body(
                {
                    'client_id': self.client_id,
                    'grant_type': 'authorization_code',
                    'code': code,
                    'code_verifier': code_verifier,
                    'redirect_uri': redirect_uri,
                }
            ),
            content_type='application/json',
        )
        if status != 200:
            raise UnverifiedAdapterError(f'WorkOS authenticate returned {status}')
        try:
            data = json.loads(body)
            user = data['user']
            return str(user['id'])
        except (KeyError, TypeError, ValueError) as exc:
            raise UnverifiedAdapterError(
                'WorkOS token response did not include user; confirm via spike'
            ) from exc
