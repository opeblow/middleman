from __future__ import annotations

import json
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlsplit

from middleman.domain.conditions import conditions_for
from middleman.http_util import (
    MAX_AUDIO_BYTES,
    HttpError,
    escape,
    parse_query,
    read_json,
    send_html,
    send_json,
)

from .services import RoomError, RoomService

_ENTRY_HTML = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Middleman - Enter your limit</title>
<style>
:root{--bg:#F6F7F9;--ink:#0C0D10;--body:#4D5158;--muted:#8C9097;--line:#DCDEE3}
*{box-sizing:border-box}body{margin:0;min-width:320px;min-height:100vh;background:var(--bg);color:var(--ink);font:16px Inter,system-ui,sans-serif;padding:clamp(22px,5vw,72px);overflow-x:hidden}
h1{font:600 clamp(42px,6vw,68px)/1.02 'Inter Display',Inter,sans-serif;letter-spacing:-.055em;margin:12px 0 24px;max-width:780px}
p{color:var(--body);line-height:1.6}p.k{color:var(--muted);font-size:14px;margin:0}
input,button{font:inherit}input[type=text],input[type=number]{border:1px solid var(--line);border-radius:9px;padding:13px 14px;background:#fff;width:min(420px,100%);min-width:0;min-height:48px}
.pill{background:var(--ink);color:#fff;border:0;border-radius:99px;padding:14px 22px;font-weight:600;cursor:pointer;min-height:48px}
.row{display:flex;align-items:center;flex-wrap:wrap;gap:10px;margin:18px 0}.cond{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line);border-radius:99px;padding:8px 14px;margin:4px;background:#fff;font-size:14px}
#conditions{max-width:900px}#msg{min-height:24px;color:var(--body);margin-top:16px}
@media(max-width:600px){body{padding:24px 18px}h1{font-size:clamp(40px,12vw,54px);margin-bottom:18px}.row{align-items:stretch;gap:9px}.row input[type=text],.row input[type=number]{flex:1 1 100%}.pill{padding-inline:18px}.cond{font-size:12px;padding:8px 11px}}
</style>
<body>
<p class="k">Step 1 of 3</p><h1 id="headline">Say your number.<br>Only the middle<br><span style="color:var(--muted)">hears it.</span></h1>
<p id="intro">Speak or type your limit. Nothing is sealed until you press <b>Seal it</b>.</p>
<input id="ticket" type="hidden" value="__TICKET__">
<div class="row" id="limitInputRow"><button class="pill" id="speak" type="button">Hold to speak</button>
<input id="audio" type="text" placeholder="Or type: 850,000" aria-label="Your limit">
<button class="pill" id="hear" type="button">Check what was heard</button></div>
__AMOUNT_FIELD__
__MISTLETOE_FIELD__
<div id="conditions"></div>
<div class="row"><button class="pill" id="seal" type="button">Seal it</button></div>
<p id="msg" aria-live="polite"></p>
<script>
const ticket = document.getElementById('ticket').value;
const mode = __MODE_JSON__;
const isMistletoe = __MISTLETOE_JSON__;
// Resolve the API base from this page so it works both when the room is mounted
// at /r/{name}/ (local) and at the Sprite root / (deployed). A leading slash
// would break the mounted case; a trailing-slash base handles both.
const API_BASE = new URL('.', location.href).pathname;
const setMsg = t => document.getElementById('msg').textContent = t;
const esc = s => String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
function renderConditions(suggested){
  const list = __CONDITIONS_JSON__;
  const box = document.getElementById('conditions');
  box.innerHTML = '';
  for (const c of list){
    const wrap = document.createElement('label'); wrap.className='cond';
    const cb = document.createElement('input'); cb.type='checkbox'; cb.value=c.id; cb.checked=suggested.includes(c.id);
    const stance = document.createElement('select'); stance.innerHTML='<option value="need">Need</option><option value="refuse">Refuse</option>';
    wrap.append(cb, document.createTextNode(' '+esc(c.label)+' '), stance); box.append(wrap);
  }
}
renderConditions([]);
const moneyRow = document.getElementById('amountRow');
const mistletoeBox = document.getElementById('mistletoe');
if (isMistletoe) {
  if (moneyRow) moneyRow.style.display = 'none';
  document.getElementById('limitInputRow').style.display = 'none';
  if (mistletoeBox) mistletoeBox.style.display = 'block';
} else {
  if (moneyRow) moneyRow.style.display = 'block';
  if (mistletoeBox) mistletoeBox.style.display = 'none';
}
let mistletoeAnswer = null;
document.getElementById('yes').onclick = () => { mistletoeAnswer = true; document.getElementById('yes').style.borderColor = '#0C0D10'; document.getElementById('no').style.borderColor = ''; };
document.getElementById('no').onclick = () => { mistletoeAnswer = false; document.getElementById('no').style.borderColor = '#0C0D10'; document.getElementById('yes').style.borderColor = ''; };
document.getElementById('hear').onclick = async () => {
  const audio = document.getElementById('audio').value;
  const resp = await fetch(API_BASE + 'api/type',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ticket,text:audio})});
  const data = await resp.json();
  if(!resp.ok){ setMsg(data.message||'Could not hear that'); return; }
  setMsg('Heard: '+data.transcript);
  if (!isMistletoe && data.amount) document.getElementById('amount').value = data.amount;
  else setMsg('Heard: '+data.transcript+' - please type the amount');
  renderConditions(data.conditions||[]);
};
let rec = null;
let recordTimer = null;
let starting = false;
let speakHeld = false;
const speakButton = document.getElementById('speak');
const startRecording = async () => {
  if (starting || rec) return;
  starting = true;
  if (!navigator.mediaDevices || !window.MediaRecorder) { starting = false; setMsg('Microphone not available; type your limit instead.'); return; }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({audio:true});
    if (!speakHeld) { stream.getTracks().forEach(t => t.stop()); return; }
    rec = new MediaRecorder(stream);
    const current = rec;
    const chunks = [];
    current.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
    current.start();
    setMsg('Listening... release to stop.');
    recordTimer = setTimeout(() => { if (rec === current) stopRecording(); }, 15000);
    current.onstop = async () => {
      stream.getTracks().forEach(t => t.stop());
      const mime = current.mimeType || 'audio/webm';
      if (rec === current) rec = null;
      const blob = new Blob(chunks, {type: mime});
      const resp = await fetch(API_BASE + 'api/hear', {method:'POST', headers:{'Content-Type':blob.type,'X-Ticket':ticket}, body: blob});
      const data = await resp.json();
      if (!resp.ok) { setMsg(data.message||'Could not hear that'); return; }
      setMsg('Heard: '+data.transcript);
      if (!isMistletoe && data.amount) document.getElementById('amount').value = data.amount;
      renderConditions(data.conditions||[]);
    };
    current.onerror = () => { stream.getTracks().forEach(t => t.stop()); setMsg('Microphone error; type your limit instead.'); };
  } catch (e) { setMsg('Microphone blocked; type your limit instead.'); }
  finally { starting = false; }
};
const stopRecording = () => {
  speakHeld = false;
  if (recordTimer) clearTimeout(recordTimer);
  recordTimer = null;
  if (rec && rec.state !== 'inactive') rec.stop();
};
if (speakButton) {
  speakButton.addEventListener('pointerdown', event => { event.preventDefault(); speakHeld = true; startRecording(); });
  speakButton.addEventListener('pointerup', stopRecording);
  speakButton.addEventListener('pointercancel', stopRecording);
  speakButton.addEventListener('pointerleave', stopRecording);
  speakButton.addEventListener('keydown', event => {
    if ((event.key === ' ' || event.key === 'Enter') && !event.repeat) { event.preventDefault(); speakHeld = true; startRecording(); }
  });
  speakButton.addEventListener('keyup', event => {
    if (event.key === ' ' || event.key === 'Enter') stopRecording();
  });
}
document.getElementById('seal').onclick = async () => {
  const conditions = [...document.querySelectorAll('#conditions .cond')].filter(w=>w.querySelector('input').checked)
    .map(w=>({id:w.querySelector('input').value,stance:w.querySelector('select').value}));
  let body;
  if (isMistletoe) {
    if (mistletoeAnswer === null) { setMsg('Choose yes or no before sealing.'); return; }
    body = {ticket, conditions, answer: mistletoeAnswer};
  } else {
        const amountVal = document.getElementById('amount').value;
        body = {ticket, conditions, amount: amountVal ? +amountVal : null, answer: null};
  }
  const resp = await fetch(API_BASE + 'api/seal',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const data = await resp.json();
  setMsg(resp.ok ? 'Sealed. Your room is deciding.' : (data.message||'Could not seal'));
};
</script></body></html>
"""


def make_handler(
    service_for_name: Callable[[str], RoomService | None],
    is_alive: Callable[[str], bool],
) -> type[BaseHTTPRequestHandler]:
    class RoomHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def _service(self, name: str) -> RoomService:
            service = service_for_name(name)
            if service is None:
                raise HttpError(404, 'Room not found')
            return service

        def _room_name(self) -> str:
            parts = urlsplit(self.path)
            segments = [s for s in parts.path.split('/') if s]
            if segments and segments[0] == 'r' and len(segments) > 1:
                return segments[1]
            return ''

        def _dispatch(self, method: str) -> None:
            try:
                name = self._room_name()
                if name and not is_alive(name):
                    send_json(self, 404, {'message': 'Room gone'})
                    return
                path, query = parse_query(self.path)
                if method == 'GET' and path.endswith('/health'):
                    send_json(self, 200, {'ok': True})
                    return
                if method == 'GET' and (path == '/' or path.endswith('/r/' + name + '/')):
                    self._entry(name, query)
                    return
                if method == 'POST' and path.endswith('/api/hear'):
                    self._hear(name)
                    return
                if method == 'POST' and path.endswith('/api/seal'):
                    self._seal(name)
                    return
                if method == 'POST' and path.endswith('/api/type'):
                    self._type(name)
                    return
                send_json(self, 404, {'message': 'Not found'})
            except HttpError as exc:
                send_json(self, exc.status, {'message': exc.message})
            except RoomError as exc:
                send_json(self, exc.status, {'message': exc.message})
            except Exception:
                send_json(self, 500, {'message': 'Room error'})

        def _entry(self, name: str, query: dict[str, str]) -> None:
            service = self._service(name)
            raw_ticket = query.get('t', '')
            participant = service._ticket(raw_ticket)
            ticket = escape(raw_ticket)
            mode = service.config.mode
            mistletoe = mode == 'mistletoe'
            conds = [{'id': c.id, 'label': c.label} for c in conditions_for(mode)]
            headline = (
                'Do you like them?<br>Only the middle<br><span style="color:var(--muted)">hears it.</span>'
                if mistletoe
                else 'Say your number.<br>Only the middle<br><span style="color:var(--muted)">hears it.</span>'
            )
            intro = (
                'You are joining Mistletoe mode as a participant. Pick yes or no. '
                'Nothing is sealed until you press <b>Seal it</b>.'
                if mistletoe
                else (
                    f'You are joining {escape(mode)} as {escape(participant.role)}. '
                    'Speak or type your limit. Nothing is sealed until you press <b>Seal it</b>.'
                )
            )
            amount_field = (
                ''
                if mistletoe
                else (
                    '<div class="row" id="amountRow"><input id="amount" type="number" min="1" '
                    'placeholder="Amount in naira" aria-label="Amount in naira"></div>'
                )
            )
            mistletoe_field = (
                '<div id="mistletoe"><div class="row"><button class="pill" id="yes" type="button">Yes</button> '
                '<button class="pill" id="no" type="button">No</button></div></div>'
                if mistletoe
                else '<div id="mistletoe" style="display:none"><div class="row">'
                '<button class="pill" id="yes" type="button">Yes</button> <button class="pill" id="no" type="button">No</button>'
                '</div></div>'
            )
            page = (
                _ENTRY_HTML.replace('__TICKET__', ticket)
                .replace('__MODE_JSON__', json.dumps(mode))
                .replace('__MISTLETOE_JSON__', json.dumps(mistletoe))
                .replace('__CONDITIONS_JSON__', json.dumps(conds))
                .replace('__AMOUNT_FIELD__', amount_field)
                .replace('__MISTLETOE_FIELD__', mistletoe_field)
                .replace('<h1 id="headline">Say your number.', f'<h1 id="headline">{headline}')
                .replace('<p id="intro">Speak or type your limit.', f'<p id="intro">{intro}')
            )
            send_html(self, 200, page)

        def _hear(self, name: str) -> None:
            service = self._service(name)
            ticket = self.headers.get('X-Ticket', '')
            if not isinstance(ticket, str) or not ticket:
                raise HttpError(400, 'ticket required')
            length = int(self.headers.get('Content-Length', '0') or '0')
            if length > MAX_AUDIO_BYTES:
                remaining = min(length, MAX_AUDIO_BYTES * 4)
                while remaining > 0:
                    chunk = self.rfile.read(min(65536, remaining))
                    if not chunk:
                        break
                    remaining -= len(chunk)
                send_json(self, 413, {'message': 'payload too large'})
                return
            data = self.rfile.read(length) if length else b''
            content_type = self.headers.get('Content-Type', 'application/octet-stream')
            send_json(self, 200, service.hear(ticket, data, content_type))

        def _type(self, name: str) -> None:
            service = self._service(name)
            data = read_json(self)
            ticket = data.get('ticket')
            text = data.get('text')
            if not isinstance(ticket, str) or not isinstance(text, str):
                raise HttpError(400, 'ticket and text required')
            send_json(self, 200, service.typed(ticket, text))

        def _seal(self, name: str) -> None:
            service = self._service(name)
            data = read_json(self)
            ticket = data.get('ticket')
            if not isinstance(ticket, str):
                raise HttpError(400, 'ticket required')
            result = service.seal(
                ticket,
                data.get('amount'),
                data.get('answer'),
                data.get('conditions'),
            )
            send_json(self, 200, result)
            self.wfile.flush()
            service.report_if_ready()

        def do_GET(self) -> None:
            self._dispatch('GET')

        def do_POST(self) -> None:
            self._dispatch('POST')

    return RoomHandler
