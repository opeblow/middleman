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
    verify_session,
)

from .services import DeskService, ServiceError

_WEB = Path(__file__).resolve().parents[1] / 'web' / 'templates'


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

        def _user(self) -> str | None:
            tok = self._cookie()
            if not tok:
                return None
            try:
                return verify_session(tok, config.secret)
            except ValueError:
                return None

        def _require_user(self) -> str:
            user = self._user()
            if user is None:
                raise HttpError(401, 'Sign in first')
            return user

        def _csrf_html(self, user: str) -> str:
            tok = csrf_token(user, config.secret)
            return f'<input type="hidden" name="csrf" value="{escape(tok)}">'

        def _check_form_csrf(self, user: str, fields: dict[str, list[str]]) -> None:
            provided = fields.get('csrf', [''])[0]
            if not verify_csrf(csrf_token(user, config.secret), provided):
                raise HttpError(403, 'Bad CSRF token')

        def _check_header_csrf(self, user: str) -> None:
            provided = self.headers.get('X-CSRF-Token', '')
            if not verify_csrf(csrf_token(user, config.secret), provided):
                raise HttpError(403, 'Bad CSRF token')

        def _template(self, name: str, *, script: str = '') -> str:
            text = (_WEB / name).read_text(encoding='utf-8')
            if script and script not in text:
                return text.replace('</html>', script + '</html>')
            return text

        def _dispatch(self, method: str) -> None:
            try:
                ctx.service.sweep()
                path, query = parse_query(self.path)
                segments = [s for s in path.split('/') if s]
                if method == 'GET' and path == '/health':
                    send_json(self, 200, {'ok': True})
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
                    user = self._user()
                    if user is not None:
                        length = int(self.headers.get('Content-Length', '0') or '0')
                        fields = parse_qs(self.rfile.read(length).decode('utf-8')) if length else {}
                        self._check_form_csrf(user, fields)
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
            nxt = query.get('next', '/')
            if not nxt.startswith('/') or nxt.startswith('//'):
                nxt = '/'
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
            page = (
                '<!doctype html><meta charset="utf-8"><title>Local sign-in</title>'
                '<style>body{font:16px system-ui,sans-serif;background:#F6F7F9;color:#0C0D10;padding:64px}'
                'input,button{font:inherit;padding:10px 14px;margin:8px 0}button{background:#0C0D10;color:#fff;border:0;border-radius:99px;padding:12px 24px}</style>'
                '<h1>Local fake sign-in</h1><p>Not WorkOS. For local testing only.</p>'
                f'<form method="post" action="/auth/fake-login"><input type="hidden" name="state" value="{state}">'
                '<label>Account name <input name="user" value="alice" required></label><br>'
                '<button type="submit">Sign in</button></form>'
            )
            send_html(self, 200, page)

        def _fake_login_post(self) -> None:
            length = int(self.headers.get('Content-Length', '0') or '0')
            if length > MAX_JSON_BYTES:
                raise HttpError(413, 'payload too large')
            fields = parse_qs(self.rfile.read(length).decode('utf-8'))
            state = fields.get('state', [''])[0]
            user = fields.get('user', [''])[0].strip()
            pending = ctx.oauth.pop(state, None)
            if pending is None or not user:
                raise HttpError(400, 'Local login state expired or invalid. Please start again.')
            _, nxt, created_at = pending
            if int(time.time()) - created_at > 600:
                raise HttpError(400, 'Local login state expired. Please start again.')
            token = sign_session(user, config.secret)
            redirect(self, nxt, {'Set-Cookie': cookie_header(token, secure=config.secure_cookies)})

        def _create_page(self) -> None:
            user = self._user()
            if user is None:
                redirect(self, '/auth/login?next=/create')
                return
            page = (
                '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                '<title>The Middleman - What are we settling?</title>'
                '<link rel="stylesheet" href="/static/css/tokens.css">'
                '<style>*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px Inter,system-ui,sans-serif;padding:40px 72px}'
                'h1{font:600 64px/1.05 "Inter Display",Inter,sans-serif;letter-spacing:-2.4px;margin:12px 0 32px}'
                '.row{border:1px solid var(--line);border-radius:12px;background:#fff;padding:18px 24px;margin:10px 0;cursor:pointer;display:flex;justify-content:space-between;max-width:640px}'
                '.pill{background:var(--ink);color:#fff;border:0;border-radius:99px;padding:14px 26px;font-weight:600;cursor:pointer;min-height:44px}'
                'p.k{color:var(--muted);font-size:14px}</style>'
                f'<p class="k">Signed in as {escape(user)}</p><h1>What are we<br>settling?</h1>'
                '<div id="modes"></div><div id="roles"></div>'
                f'<form method="post" action="/api/rooms" id="f">{self._csrf_html(user)}'
                '<input type="hidden" name="mode" id="mode"><input type="hidden" name="role" id="role">'
                '<button class="pill" type="submit">Make your computer</button></form>'
                '<p id="msg" aria-live="polite"></p><script>'
                "const data={rent:['tenant','landlord'],price:['buyer','seller'],salary:['employer','candidate'],mistletoe:['yes_no','yes_no']};"
                "let mode='';let role='';const modes=document.getElementById('modes'),roles=document.getElementById('roles');"
                "for(const m of Object.keys(data)){const d=document.createElement('div');d.className='row';d.textContent=m;d.onclick=()=>{mode=m;document.getElementById('mode').value=m;roles.innerHTML='';data[m].forEach(r=>{const p=document.createElement('div');p.className='row';p.textContent=r;p.onclick=()=>{role=r;document.getElementById('role').value=r;p.style.borderColor='#0C0D10'};roles.append(p)})};modes.append(d)}"
                "document.getElementById('f').onsubmit=async e=>{e.preventDefault();const r=await fetch('/api/rooms',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':document.querySelector('[name=csrf]').value},body:JSON.stringify({mode,role})});const j=await r.json();if(!r.ok){document.getElementById('msg').textContent=j.message||'Could not create';return}location.href='/room/'+j.id};"
                '</script>'
            )
            send_html(self, 200, page)

        def _create_room(self) -> None:
            user = self._require_user()
            self._check_header_csrf(user)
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
            user = self._require_user()
            csrf = csrf_token(user, config.secret)
            page = (
                '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                '<title>The Middleman - Your room</title><link rel="stylesheet" href="/static/css/tokens.css">'
                '<style>*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px Inter,system-ui,sans-serif;padding:40px 72px}'
                'h1{font:600 64px/1.05 "Inter Display",Inter,sans-serif;letter-spacing:-2.4px;margin:12px 0 24px}'
                'p{color:var(--body);line-height:1.6}.pill{display:inline-block;background:var(--ink);color:#fff;border:0;border-radius:99px;padding:14px 26px;font-weight:600;text-decoration:none;min-height:44px;cursor:pointer}'
                'input{font:inherit;padding:12px;border:1px solid var(--line);border-radius:8px;min-width:320px}'
                'p.k{color:var(--muted);font-size:14px}</style>'
                '<p class="k" id="kicker">Step 0</p><h1 id="headline">Making your<br>computer.</h1>'
                '<p id="body">Preparing a disposable room for your secret.</p>'
                f'<div id="links"><a class="pill" href="/api/rooms/{escape(room_id)}/ticket">Open your room</a> '
                '<button class="pill" id="cancel" type="button">Cancel room</button></div>'
                '<div id="invite"></div><p id="msg" aria-live="polite"></p><script>'
                f'const rid={json.dumps(room_id)};'
                f'const csrf={json.dumps(csrf)};'
                "const esc=s=>String(s).replace(/[&<>\"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'})[c]);"
                "async function poll(){const r=await fetch('/api/rooms/'+rid);if(!r.ok){document.getElementById('msg').textContent='Sign in to view this room';return}"
                "const d=await r.json();const k=document.getElementById('kicker'),h=document.getElementById('headline'),b=document.getElementById('body'),inv=document.getElementById('invite');"
                "if(d.outcome){k.textContent='The verdict';"
                "const headlines={overlap:'You overlap.<br>Go and<br><em>shake on it.</em>',"
                "no_overlap:'No overlap.<br>Nothing else<br><em>to report.</em>',"
                "mutual:'It is<br><em>mutual.</em>',not_this_time:'Not this<br><em>time.</em>'};"
                "h.innerHTML=(headlines[d.outcome]||'The verdict<br>is ready.').replace('<em>','<span style=\"color:var(--muted)\">').replace('</em>','</span>');"
                "b.textContent=d.destroyed?'The room URL no longer exists. The receipt records the outcome only.':'Deciding...';"
                'inv.innerHTML=\'<button class="pill" id="receipt" type="button">Save receipt to Box</button> \'+'
                '\'<button class="pill" id="readVerdict" type="button">Read verdict aloud</button> \'+'
                '\'<button class="pill" id="muteVerdict" type="button" aria-pressed="false">Mute</button>\';'
                "const rb=document.getElementById('receipt');rb.onclick=async()=>{rb.disabled=true;const rr=await fetch('/api/rooms/'+rid+'/receipt');"
                "if(!rr.ok){rb.textContent='Receipt pending — retry';rb.disabled=false;return}"
                "const link=document.createElement('a');link.href=URL.createObjectURL(await rr.blob());link.download='middleman-receipt.txt';link.click();"
                'URL.revokeObjectURL(link.href);rb.disabled=false};'
                "let verdictAudio=null,muted=false;const mb=document.getElementById('muteVerdict');"
                "mb.onclick=()=>{muted=!muted;mb.textContent=muted?'Unmute':'Mute';mb.setAttribute('aria-pressed',String(muted));if(verdictAudio)verdictAudio.muted=muted};"
                "document.getElementById('readVerdict').onclick=async()=>{const rr=await fetch('/api/rooms/'+rid+'/speech');"
                "if(!rr.ok){document.getElementById('msg').textContent='Speech is unavailable right now.';return}"
                'const url=URL.createObjectURL(await rr.blob());verdictAudio=new Audio(url);verdictAudio.muted=muted;'
                'verdictAudio.onended=()=>{URL.revokeObjectURL(url);verdictAudio=null};'
                "try{await verdictAudio.play()}catch(e){document.getElementById('msg').textContent='Tap to play the verdict audio.'}};"
                "if(d.destroyed){document.getElementById('links').innerHTML='<p class=\"k\">Self-destruct complete</p>'}}"
                "else{k.textContent='Your computer is ready';h.innerHTML='Your secret.<br>Your room.<br><span style=\"color:var(--muted)\">Your call.</span>';"
                "b.textContent='Open your room to enter a limit. Share the invite when you are ready.';"
                "const ir=await fetch('/api/rooms/'+rid+'/invite');if(ir.ok){const j=await ir.json();inv.innerHTML='<input readonly value=\"'+esc(j.invite_url)+'\"> <button class=\"pill\" onclick=\"navigator.clipboard.writeText(this.previousElementSibling.value)\">Copy link</button>'}}"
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
            user = self._require_user()
            self._check_header_csrf(user)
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
