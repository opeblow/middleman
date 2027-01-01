from __future__ import annotations

import json
import secrets
import time
import urllib.parse
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs

from middleman.adapters.factory import AdapterBundle
from middleman.adapters.workos import pkce_pair
from middleman.config import Config
from middleman.http_util import (
    MAX_JSON_BYTES,
    HttpError,
    content_security_policy,
    escape,
    parse_query,
    read_body,
    read_json,
    redirect,
    send_bytes,
    send_html,
    send_json,
)
from middleman.security.csrf import csrf_token, verify_csrf
from middleman.security.sessions import (
    clear_cookie_header,
    cookie_header,
    read_cookie,
    sign_session,
    verify_session_claims,
)

from .services import DeskService, ServiceError
from .test_report import load_test_report, render_tests_page

_WEB = Path(__file__).resolve().parents[1] / 'web' / 'templates'
_MAX_PENDING_OAUTH = 1000


def _safe_next(raw: str) -> str:
    if not raw or not raw.startswith('/') or raw.startswith('//') or '\\' in raw:
        return '/'
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        return '/'
    parts = urllib.parse.urlsplit(raw)
    if parts.scheme or parts.netloc:
        return '/'
    return raw


@dataclass
class DeskContext:
    config: Config
    adapters: AdapterBundle
    service: DeskService
    oauth: dict[str, tuple[str, str, int]] = field(default_factory=dict)
    rooms_by_id: dict[str, str] = field(default_factory=dict)


def make_handler(ctx: DeskContext) -> type[BaseHTTPRequestHandler]:
    config = ctx.config

    class DeskHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def _cookie(self) -> str | None:
            raw = self.headers.get('Cookie', '')
            return read_cookie(raw)

        def _session(self) -> tuple[str, str] | None:
            tok = self._cookie()
            if not tok:
                return None
            try:
                return verify_session_claims(tok, config.secret)
            except ValueError:
                return None

        def _user(self) -> str | None:
            claims = self._session()
            return claims[0] if claims is not None else None

        def _require_session(self) -> tuple[str, str]:
            claims = self._session()
            if claims is None:
                raise HttpError(401, 'Sign in first')
            return claims

        def _require_user(self) -> str:
            return self._require_session()[0]

        def _csrf_html(self, user: str, sid: str) -> str:
            tok = csrf_token(user, config.secret, sid)
            return f'<input type="hidden" name="csrf" value="{escape(tok)}">'

        def _check_form_csrf(self, user: str, sid: str, fields: dict[str, list[str]]) -> None:
            provided = fields.get('csrf', [''])[0]
            if not verify_csrf(csrf_token(user, config.secret, sid), provided):
                raise HttpError(403, 'Bad CSRF token')

        def _check_header_csrf(self, user: str, sid: str) -> None:
            provided = self.headers.get('X-CSRF-Token', '')
            if not verify_csrf(csrf_token(user, config.secret, sid), provided):
                raise HttpError(403, 'Bad CSRF token')

        def _template(self, name: str, *, script: str = '') -> str:
            text = (_WEB / name).read_text(encoding='utf-8')
            if script and script not in text:
                return text.replace('</html>', script + '</html>')
            return text

        def _dispatch(self, method: str) -> None:
            try:
                path, query = parse_query(self.path)
                segments = [s for s in path.split('/') if s]
                if method == 'GET' and path == '/health':
                    send_json(self, 200, {'ok': True})
                    return
                if method == 'GET' and path == '/tests':
                    send_html(self, 200, render_tests_page())
                    return
                if method == 'GET' and path == '/api/tests':
                    send_json(self, 200, load_test_report())
                    return
                if method == 'GET' and path in ('/', '/index.html'):
                    script = '<script src="/static/js/app.js"></script>'
                    send_html(self, 200, self._template('hero.html', script=script))
                    return
                if method == 'GET' and path == '/static/js/app.js':
                    body = (_WEB.parent / 'static' / 'js' / 'app.js').read_bytes()
                    send_bytes(self, 200, body, 'application/javascript; charset=utf-8')
                    return
                if method == 'GET' and path.startswith('/static/'):
                    rel = path.removeprefix('/static/')
                    target = (_WEB.parent / 'static' / rel).resolve()
                    static_root = (_WEB.parent / 'static').resolve()
                    if static_root not in target.parents or not target.is_file():
                        send_json(self, 404, {'message': 'Not found'})
                        return
                    suffix = target.suffix.lower()
                    mime = {
                        '.js': 'application/javascript; charset=utf-8',
                        '.css': 'text/css; charset=utf-8',
                        '.png': 'image/png',
                        '.webp': 'image/webp',
                        '.svg': 'image/svg+xml',
                        '.woff2': 'font/woff2',
                    }.get(suffix, 'application/octet-stream')
                    send_bytes(self, 200, target.read_bytes(), mime)
                    return
                if method == 'GET' and path == '/auth/login':
                    self._login(query)
                    return
                if method == 'GET' and path == '/auth/callback':
                    self._callback(query)
                    return
                if method == 'GET' and path == '/auth/fake-login' and config.mode == 'fake':
                    self._fake_login(query)
                    return
                if method == 'POST' and path == '/auth/fake-login' and config.mode == 'fake':
                    self._fake_login_post()
                    return
                if method == 'POST' and path == '/auth/logout':
                    claims = self._session()
                    if claims is not None:
                        user, sid = claims
                        raw_body = read_body(self, MAX_JSON_BYTES)
                        fields = parse_qs(raw_body.decode('utf-8')) if raw_body else {}
                        self._check_form_csrf(user, sid, fields)
                    redirect(
                        self, '/', {'Set-Cookie': clear_cookie_header(secure=config.secure_cookies)}
                    )
                    return
                if method == 'GET' and path == '/create':
                    self._create_page()
                    return
                if method == 'POST' and path == '/api/rooms':
                    self._create_room()
                    return
                if method == 'GET' and path == '/api/rooms/active':
                    user = self._require_user()
                    send_json(self, 200, {'room': ctx.service.active_room(user)})
                    return
                if method == 'POST' and path == '/api/verdict':
                    self._verdict()
                    return
                if len(segments) >= 2 and segments[0] == 'r':
                    if method == 'GET':
                        self._join(segments[1], query)
                        return
                if (
                    method == 'POST'
                    and len(segments) == 4
                    and segments[:2] == ['api', 'rooms']
                    and segments[3] == 'cancel'
                ):
                    self._cancel_room(segments[2])
                    return
                if method == 'GET' and len(segments) == 2 and segments[0] == 'room':
                    self._room_page(segments[1])
                    return
                if len(segments) >= 3 and segments[0] == 'api' and segments[1] == 'rooms':
                    self._room_api(method, segments)
                    return
                send_json(self, 404, {'message': 'Not found'})
            except HttpError as exc:
                send_json(self, exc.status, {'message': exc.message})
            except ServiceError as exc:
                send_json(self, exc.status, {'message': exc.message})
            except Exception:
                send_json(self, 500, {'message': 'Desk error'})

        def _login(self, query: dict[str, str]) -> None:
            verifier, challenge = pkce_pair()
            state = secrets.token_urlsafe(24)
            now = int(time.time())
            for old_state, pending in tuple(ctx.oauth.items()):
                if now - pending[2] > 600:
                    ctx.oauth.pop(old_state, None)
            while len(ctx.oauth) >= _MAX_PENDING_OAUTH:
                oldest = next(iter(ctx.oauth))
                ctx.oauth.pop(oldest, None)
            nxt = _safe_next(query.get('next', '/'))
            ctx.oauth[state] = (verifier, nxt, now)
            url = ctx.adapters.workos.authorization_url(
                state, challenge, f'{config.desk_url}/auth/callback'
            )
            redirect(self, url)

        def _callback(self, query: dict[str, str]) -> None:
            state = query.get('state', '')
            code = query.get('code', '')
            pending = ctx.oauth.pop(state, None)
            if pending is None or not code:
                raise HttpError(400, 'Login state expired or invalid. Please sign in again.')
            verifier, nxt, created_at = pending
            if int(time.time()) - created_at > 600:
                raise HttpError(400, 'Login state expired. Please sign in again.')
            user = ctx.adapters.workos.exchange_code(
                code, verifier, f'{config.desk_url}/auth/callback'
            )
            token = sign_session(user, config.secret)
            redirect(self, nxt, {'Set-Cookie': cookie_header(token, secure=config.secure_cookies)})

        def _fake_login(self, query: dict[str, str]) -> None:
            state = escape(query.get('state', ''))
            page = self._template('local_login.html').replace('__STATE__', state)
            room = urllib.parse.urlsplit(config.room_base_url)
            if (
                room.scheme not in ('http', 'https')
                or not room.hostname
                or room.username is not None
                or room.password is not None
            ):
                raise HttpError(500, 'Invalid local room origin')
            room_origin = f'{room.scheme}://{room.netloc}'
            policy = content_security_policy(f"'self' {room_origin}")
            send_html(self, 200, page, {'Content-Security-Policy': policy})

        def _fake_login_post(self) -> None:
            raw_body = read_body(self, MAX_JSON_BYTES)
            fields = parse_qs(raw_body.decode('utf-8')) if raw_body else {}
            state = fields.get('state', [''])[0]
            user = fields.get('user', [''])[0].strip()
            pending = ctx.oauth.pop(state, None)
            if pending is None or not user or len(user) > 80:
                raise HttpError(400, 'Local login state expired or invalid. Please start again.')
            _, nxt, created_at = pending
            if int(time.time()) - created_at > 600:
                raise HttpError(400, 'Local login state expired. Please start again.')
            token = sign_session(user, config.secret)
            redirect(self, nxt, {'Set-Cookie': cookie_header(token, secure=config.secure_cookies)})

        def _create_page(self) -> None:
            claims = self._session()
            if claims is None:
                redirect(self, '/auth/login?next=/create')
                return
            user, sid = claims
            page = self._template('create.html')
            page = page.replace('__USER__', escape(user)).replace(
                '__CSRF__', self._csrf_html(user, sid)
            )
            send_html(self, 200, page)

        def _create_room(self) -> None:
            user, sid = self._require_session()
            self._check_header_csrf(user, sid)
            data = read_json(self)
            mode = data.get('mode')
            role = data.get('role')
            if not isinstance(mode, str) or not isinstance(role, str):
                raise HttpError(400, 'mode and role required')
            created = ctx.service.create_room(mode, role, user)
            ctx.service.invites[(created.id, user)] = created.invite
            send_json(
                self,
                201,
                {
                    'id': created.id,
                    'sprite_url': created.sprite_url,
                    'status': created.status,
                    'invite': created.invite,
                    'room_url': f'{config.desk_url}/room/{created.id}',
                },
            )

        def _join(self, room_id: str, query: dict[str, str]) -> None:
            invite = query.get('i', '')
            user = self._user()
            if user is None:
                target = f'/r/{room_id}?i={urllib.parse.quote(invite, safe="")}'
                redirect(self, f'/auth/login?next={urllib.parse.quote(target, safe="")}')
                return
            url = ctx.service.join(room_id, invite, user)
            redirect(self, url)

        def _room_page(self, room_id: str) -> None:
            user, sid = self._require_session()
            csrf = csrf_token(user, config.secret, sid)
            page = (
                '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                '<title>The Middleman - Your room</title><link rel="stylesheet" href="/static/css/tokens.css">'
                '<link rel="stylesheet" href="/static/css/flows.css">'
                '<style>body{position:relative;min-height:100vh;overflow-x:hidden;padding:40px clamp(20px,5vw,72px)}'
                '.room-status{position:relative;z-index:1;width:min(100%,760px);padding-top:clamp(40px,12vh,130px)}'
                '.room-status h1{font:600 clamp(46px,6vw,72px)/.99 "Inter Display",Inter,sans-serif;letter-spacing:-.06em;margin:12px 0 20px}'
                '.room-status #body{max-width:520px}.status-art{position:absolute;right:3vw;top:13vh;width:min(45vw,560px);aspect-ratio:1;opacity:.72;pointer-events:none}.status-art img{width:100%;height:100%;object-fit:contain}'
                'p{color:var(--body);line-height:1.6}.pill{display:inline-block;background:var(--ink);color:#fff;border:0;border-radius:99px;padding:14px 26px;font-weight:600;text-decoration:none;min-height:44px;cursor:pointer}'
                'input{font:inherit;padding:12px;border:1px solid var(--line);border-radius:8px;min-width:0;max-width:100%;width:min(480px,100%)}'
                'p.k{color:var(--muted);font-size:14px}'
                '@media(max-width:600px){body{padding:24px 20px}.room-status{padding-top:40px}.status-art{top:70px;right:0;width:70vw;opacity:.18}#links{display:flex;flex-wrap:wrap;gap:10px}#invite{margin-top:14px}#invite input{width:100%}.pill{padding-inline:18px}}</style>'
                '<div class="status-art" aria-hidden="true"><img id="status-art-image" src="/static/assets/hero.webp" data-still="/static/assets/hero.png" alt=""></div>'
                '<main class="room-status"><p class="k" id="kicker">Step 0</p><h1 id="headline">Making your<br>computer.</h1>'
                '<p id="body">Preparing a disposable room for your secret.</p>'
                f'<div id="links"><a class="pill" href="/api/rooms/{escape(room_id)}/ticket">Open your room</a> '
                '<button class="pill" id="cancel" type="button">Cancel room</button></div>'
                '<div id="invite"></div><p id="msg" aria-live="polite"></p></main><script>'
                f'const rid={json.dumps(room_id)};'
                f'const csrf={json.dumps(csrf)};'
                "const esc=s=>String(s).replace(/[&<>\"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'})[c]);"
                'let inviteRendered=false,verdictRendered=false,verdictAudio=null,muted=false;'
                "async function poll(){const r=await fetch('/api/rooms/'+rid);if(!r.ok){document.getElementById('msg').textContent='Sign in to view this room';return}"
                "const d=await r.json();const k=document.getElementById('kicker'),h=document.getElementById('headline'),b=document.getElementById('body'),inv=document.getElementById('invite');"
                "const nextArt=d.destroyed?'/static/assets/gone.webp':d.outcome?'/static/assets/verdict.webp':'/static/assets/hero.webp';"
                "const artEl=document.getElementById('status-art-image');if(!artEl.src.endsWith(nextArt))artEl.src=nextArt;"
                "if(d.outcome){k.textContent='The verdict';"
                "const headlines={overlap:'You overlap.<br>Go and<br><em>shake on it.</em>',"
                "no_overlap:'No overlap.<br>Nothing else<br><em>to report.</em>',"
                "mutual:'It is<br><em>mutual.</em>',not_this_time:'Not this<br><em>time.</em>'};"
                "h.innerHTML=(headlines[d.outcome]||'The verdict<br>is ready.').replace('<em>','<span style=\"color:var(--muted)\">').replace('</em>','</span>');"
                "b.textContent=d.destroyed?'The room URL no longer exists. The receipt records the outcome only.':'Deciding...';"
                'if(!verdictRendered){verdictRendered=true;'
                'inv.innerHTML=\'<button class="pill" id="receipt" type="button">Save receipt to Box</button> \'+'
                '\'<button class="pill" id="readVerdict" type="button">Read verdict aloud</button> \'+'
                '\'<button class="pill" id="muteVerdict" type="button" aria-pressed="false">Mute</button>\';'
                "const rb=document.getElementById('receipt');rb.onclick=async()=>{rb.disabled=true;const rr=await fetch('/api/rooms/'+rid+'/receipt');"
                "if(!rr.ok){rb.textContent='Receipt pending — retry';rb.disabled=false;return}"
                "const link=document.createElement('a');link.href=URL.createObjectURL(await rr.blob());link.download='middleman-receipt.txt';link.click();"
                'URL.revokeObjectURL(link.href);rb.disabled=false};'
                "const mb=document.getElementById('muteVerdict');"
                "mb.onclick=()=>{muted=!muted;mb.textContent=muted?'Unmute':'Mute';mb.setAttribute('aria-pressed',String(muted));if(verdictAudio)verdictAudio.muted=muted};"
                "document.getElementById('readVerdict').onclick=async()=>{const rr=await fetch('/api/rooms/'+rid+'/speech');"
                "if(!rr.ok){document.getElementById('msg').textContent='Speech is unavailable right now.';return}"
                'const url=URL.createObjectURL(await rr.blob());verdictAudio=new Audio(url);verdictAudio.muted=muted;'
                'verdictAudio.onended=()=>{URL.revokeObjectURL(url);verdictAudio=null};'
                "try{await verdictAudio.play()}catch(e){document.getElementById('msg').textContent='Tap to play the verdict audio.'}}};"
                "if(d.destroyed){document.getElementById('links').innerHTML='<p class=\"k\">Self-destruct complete</p>'}}"
                "else{k.textContent='Your computer is ready';h.innerHTML='Your secret.<br>Your room.<br><span style=\"color:var(--muted)\">Your call.</span>';"
                "b.textContent='Open your room to enter a limit. Share the invite when you are ready.';"
                "if(!inviteRendered){const ir=await fetch('/api/rooms/'+rid+'/invite');if(ir.ok){const j=await ir.json();inviteRendered=true;inv.innerHTML='<input readonly value=\"'+esc(j.invite_url)+'\"> <button class=\"pill\" onclick=\"navigator.clipboard.writeText(this.previousElementSibling.value)\">Copy link</button>'}}}"
                'if(!d.destroyed) setTimeout(poll,1500)}poll();'
                "document.getElementById('cancel').onclick=async()=>{const b=document.getElementById('cancel');b.disabled=true;"
                "document.getElementById('msg').textContent='Cancelling room...';"
                "const r=await fetch('/api/rooms/'+rid+'/cancel',{method:'POST',headers:{'X-CSRF-Token':csrf}});"
                "const d=await r.json();if(!r.ok){document.getElementById('msg').textContent=d.message||'Could not cancel';b.disabled=false;return}"
                "document.getElementById('msg').textContent='Room deletion verified.';document.getElementById('links').replaceChildren()};</script>"
            )
            send_html(self, 200, page)

        def _room_api(self, method: str, segments: list[str]) -> None:
            user = self._require_user()
            room_id = segments[2]
            if method == 'GET' and len(segments) >= 4:
                tail = segments[3]
                if tail == 'ticket':
                    redirect(self, ctx.service.ticket_url(room_id, user))
                    return
                if tail == 'invite':
                    send_json(
                        self, 200, {'invite_url': ctx.service.stored_invite_url(room_id, user)}
                    )
                    return
                if tail == 'receipt':
                    send_bytes(
                        self, 200, ctx.service.receipt(room_id, user), 'text/plain; charset=utf-8'
                    )
                    return
                if tail == 'speech':
                    text = ctx.service.speech_text(room_id, user)
                    send_bytes(self, 200, ctx.adapters.deepgram.speak(text), 'audio/mpeg')
                    return
                send_json(self, 404, {'message': 'Not found'})
                return
            if method == 'GET':
                send_json(self, 200, ctx.service.status(room_id, user))
                return
            send_json(self, 404, {'message': 'Not found'})

        def _verdict(self) -> None:
            body = read_body(self, MAX_JSON_BYTES)
            signature = self.headers.get('X-Signature', '')
            try:
                data = json.loads(body)
            except ValueError as exc:
                raise HttpError(400, 'invalid json') from exc
            if not isinstance(data, dict) or set(data) != {'room', 'outcome'}:
                raise HttpError(400, 'unknown fields')
            room = data['room']
            outcome = data['outcome']
            if not isinstance(room, str) or not isinstance(outcome, str):
                raise HttpError(400, 'bad types')
            ctx.service.verdict(room, outcome, signature, body)
            send_json(self, 200, {'ok': True})

        def _cancel_room(self, room_id: str) -> None:
            user, sid = self._require_session()
            self._check_header_csrf(user, sid)
            ctx.service.cancel_room(room_id, user)
            send_json(self, 200, {'ok': True})

        def _dispatch_get(self) -> None:
            self._dispatch('GET')

        def _dispatch_post(self) -> None:
            self._dispatch('POST')

        def do_GET(self) -> None:
            self._dispatch('GET')

        def do_POST(self) -> None:
            self._dispatch('POST')

    return DeskHandler
