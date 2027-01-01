from __future__ import annotations

import json
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit

from middleman.domain.conditions import conditions_for
from middleman.domain.units import describe_unit
from middleman.http_util import (
    MAX_AUDIO_BYTES,
    HttpError,
    escape,
    parse_query,
    read_body,
    read_json,
    send_bytes,
    send_html,
    send_json,
)

from .services import RoomError, RoomService

_ENTRY_HTML = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Middleman - Enter your limit</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230C0D10'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%23C8A95C'/%3E%3C/svg%3E">
<style>
:root{--bg:#F6F7F9;--ink:#0C0D10;--body:#4D5158;--muted:#8C9097;--line:#DCDEE3;--gold:#C8A95C}
*{box-sizing:border-box}body{margin:0;min-width:320px;min-height:100vh;background:var(--bg);color:var(--ink);font:16px Inter,system-ui,sans-serif;padding:0 clamp(22px,6.7vw,112px);overflow-x:hidden}
.topbar{height:86px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #e5e6e9;max-width:1320px;margin:auto}.brand{font-size:16px;letter-spacing:.13em;font-weight:800;color:var(--ink);text-decoration:none}.brand span{color:var(--gold)}.room-tag{font-size:11px;letter-spacing:.13em;color:var(--muted);font-weight:700}
.layout{max-width:1320px;margin:0 auto;display:grid;grid-template-columns:minmax(0,1fr) minmax(390px,.82fr);gap:clamp(40px,7vw,110px);align-items:start;padding:clamp(42px,6vh,72px) 0 70px}.intro{min-width:0;padding-top:12px}.k{color:var(--muted);font-size:13px;letter-spacing:.12em;text-transform:uppercase;font-weight:700;margin:0 0 18px}.intro h1{font:600 clamp(48px,6.5vw,88px)/.99 'Inter Display',Inter,system-ui,sans-serif;letter-spacing:-.065em;margin:0 0 24px;max-width:740px}.intro h1 span{color:var(--muted)}.intro-copy{font-size:17px;line-height:1.65;color:var(--body);max-width:560px;margin:0}.art{width:min(100%,470px);margin:18px auto 0;display:block;object-fit:contain;filter:drop-shadow(0 24px 32px rgba(12,13,16,.06))}
.panel{background:#fff;border:1px solid var(--line);border-radius:25px;padding:clamp(24px,3vw,42px);box-shadow:0 22px 60px rgba(12,13,16,.055)}.panel-top{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:22px}.step{font-size:12px;letter-spacing:.11em;text-transform:uppercase;font-weight:700;color:var(--muted)}.lock{font-size:12px;color:var(--body)}.panel h2{font:600 28px/1.1 'Inter Display',Inter,sans-serif;letter-spacing:-.04em;margin:0 0 8px}.hint{color:var(--body);font-size:14px;line-height:1.5;margin:0 0 22px}
input,button{font:inherit}input[type=text],input[type=number]{border:1px solid var(--line);border-radius:13px;padding:15px 16px;background:#fff;width:100%;min-width:0;min-height:54px;color:var(--ink);outline:none}input:focus{border-color:var(--ink);box-shadow:0 0 0 3px rgba(12,13,16,.08)}
.pill{background:var(--ink);color:#fff;border:1px solid var(--ink);border-radius:99px;padding:14px 21px;font-weight:600;cursor:pointer;min-height:52px;transition:transform .18s,background .18s}.pill:hover{transform:translateY(-1px);background:#25272c}.pill:focus-visible{outline:3px solid var(--gold);outline-offset:3px}.row{display:flex;align-items:center;flex-wrap:wrap;gap:10px;margin:12px 0}.audio-row{display:grid;grid-template-columns:1fr auto}.audio-row #audio{grid-column:1/-1}.secondary{background:#fff;color:var(--ink);border-color:var(--line)}.secondary:hover{background:#f8f8f9}.semantic{display:block;font-size:13px;line-height:1.45;color:#4d5158;margin:4px 0 8px}.semantic span{display:block;color:#6c7078;margin-left:24px;font-size:12px}.money-row{margin-top:10px}.unit{font-weight:600;color:#4d5158;white-space:nowrap}.money-row input{max-width:100%}.choice-row{display:grid;grid-template-columns:1fr 1fr}.choice-row .pill{background:#fff;color:var(--ink);border-color:var(--line)}.choice-row .pill:hover{border-color:var(--ink)}
.conditions-label{font-size:13px;font-weight:650;color:var(--body);margin:22px 0 8px}.cond{display:flex;align-items:center;gap:9px;border:1px solid var(--line);border-radius:13px;padding:11px 12px;margin:8px 0;background:#fff;font-size:13px;color:var(--body)}.cond input{accent-color:var(--ink)}.cond select{margin-left:auto;border:1px solid var(--line);border-radius:8px;background:#fff;padding:7px;color:var(--ink)}#seal{width:100%;margin-top:20px;min-height:56px}#msg{min-height:22px;color:var(--body);font-size:14px;margin:12px 0 0}.privacy-note{border-top:1px solid #eceef0;padding-top:16px;margin-top:18px;color:var(--muted);font-size:12px;line-height:1.5}
@media(max-width:900px){body{padding-inline:clamp(20px,5vw,48px)}.layout{grid-template-columns:minmax(0,1fr) minmax(340px,.9fr);gap:32px}.intro h1{font-size:clamp(48px,7vw,68px)}.panel{padding:26px}}
@media(max-width:700px){.topbar{height:68px}.room-tag{font-size:10px}.layout{display:flex;flex-direction:column;align-items:stretch;gap:22px;padding:34px 0 48px}.intro h1{font-size:clamp(46px,12vw,64px);margin-bottom:16px}.intro-copy{font-size:15px}.art{width:min(68%,250px);margin:8px auto 0}.room-caption{text-align:center;font-size:13px;color:#4d5158;margin:6px auto 0;max-width:340px}.panel{border-radius:21px;padding:22px 18px}.panel-top{margin-bottom:18px}.panel h2{font-size:25px}.audio-row{grid-template-columns:1fr}.audio-row #audio{grid-column:auto}.audio-row button{width:100%}.pill{min-height:50px}.step{font-size:10px}}
.mistletoe-mode{text-transform:none;letter-spacing:0;font-size:15px}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{scroll-behavior:auto!important;transition:none!important}}
.money-row{display:flex;align-items:center;gap:12px}.money-row input{flex:1;min-width:0}.unit{white-space:nowrap;font-weight:650;font-size:13px;color:var(--ink)}__MACHINE_CSS__</style>
<body>
<header class="topbar"><a class="brand" href="#">THE MIDDLE<span>MAN</span></a><span class="room-tag">PRIVATE ROOM · SECURE ENTRY</span></header>
<main class="layout"><section class="intro"><p class="k __MODE_CLASS__">__STEP_LABEL__</p><h1 id="headline">__HEADLINE__</h1>
<p class="intro-copy" id="intro">__INTRO__</p><div class="art" id="roomMachine"></div><p class="room-caption" id="roomCaption" aria-live="polite">Your limit has not been sealed yet.</p></section>
<section class="panel"><div class="panel-top"><span class="step">Step 1 of 3</span><span class="lock">Private to this room</span></div><h2>Enter your side.</h2><p class="hint">Your response stays private while the room checks for a match.</p>
<input id="ticket" type="hidden" value="__TICKET__">
<div class="row audio-row" id="limitInputRow"><button class="pill" id="speak" type="button">Hold to speak</button>
<input id="audio" type="text" placeholder="Or type: 850,000" aria-label="Your limit">
<button class="pill secondary" id="hear" type="button">Check what was heard</button></div>
<label class="semantic"><input type="checkbox" id="semantic"> Also ask Pinecone for synonyms. <span>Off by default: suggestions are matched inside this room and nothing leaves it. If you tick this, your words go to Pinecone with amounts removed, but names, places and other words are <b>not</b> removed.</span></label>
__AMOUNT_FIELD__
__MISTLETOE_FIELD__
<p class="conditions-label">Conditions (optional)</p>
<div id="conditions"></div>
<button class="pill" id="seal" type="button">Seal it</button>
<p id="msg" aria-live="polite"></p><p class="privacy-note">The room receives your response directly. The long-lived desk does not receive your private limit.</p></section></main>
<script>__MACHINE_JS__

const machine = MMMachine.mount(document.getElementById('roomMachine'), {caption:false, sound:false, initial:{phase:'sealing', sealed:0, slots:[false,false], slotLabels:['YOU','THEM'], name:'__ROOM_NAME__', fuse:1}});
const caption = (t) => { document.getElementById('roomCaption').textContent = t; };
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
    const cb = document.createElement('input'); cb.type='checkbox'; cb.value=c.id; cb.checked=suggested.slice(0,5).includes(c.id);
    const stance = document.createElement('select'); stance.innerHTML='<option value="need">Need</option><option value="refuse">Refuse</option>';
    wrap.append(cb, document.createTextNode(' '+c.label+' '), stance); box.append(wrap);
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
const semanticOn = () => { const c = document.getElementById('semantic'); return !!(c && c.checked); };
document.getElementById('hear').onclick = async () => {
  const audio = document.getElementById('audio').value;
  const resp = await fetch(API_BASE + 'api/type',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ticket,text:audio,semantic:semanticOn()})});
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
      const resp = await fetch(API_BASE + 'api/hear', {method:'POST', headers:{'Content-Type':blob.type,'X-Ticket':ticket,'X-Semantic':semanticOn()?'1':'0'}, body: blob});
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
  setMsg(resp.ok ? 'Sealed. Your limit is in the room.' : (data.message||'Could not seal'));
  if (resp.ok) {
    const n = data.sealed_count || 1;
    machine.update({phase: n >= 2 ? 'deciding' : 'sealing', sealed: n, slots:[true, n >= 2], slotLabels:['YOU','THEM'], name:'__ROOM_NAME__', fuse:1});
    caption(n >= 2 ? 'Both sealed. The room is computing the verdict.' : 'Sealed. 1 of 2 limits sealed; waiting for the other side.');
    document.getElementById('roomMachine').scrollIntoView({block:'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'});
  }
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
                if method == 'GET' and (
                    path.endswith('/assets/speak.webp') or path.endswith('/assets/speak.png')
                ):
                    self._asset(path.rsplit('/', 1)[-1])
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

        def _asset(self, filename: str) -> None:
            mime_map = {'speak.webp': 'image/webp', 'speak.png': 'image/png'}
            mime = mime_map.get(filename)
            if mime is None:
                send_json(self, 404, {'message': 'Not found'})
                return
            target = Path(__file__).resolve().parents[1] / 'web' / 'static' / 'assets' / filename
            if not target.is_file():
                send_json(self, 404, {'message': 'Not found'})
                return
            send_bytes(self, 200, target.read_bytes(), mime)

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
                    'Speak or type your limit'
                    + (
                        f' in <b>{escape(describe_unit(service.config.unit))}</b>'
                        if service.config.unit
                        else ''
                    )
                    + '. Nothing is sealed until you press <b>Seal it</b>.'
                )
            )
            amount_field = (
                ''
                if mistletoe
                else (
                    '<div class="row money-row" id="amountRow"><input id="amount" type="number" min="1" '
                    'placeholder="Amount" aria-label="Amount"><span class="unit">__UNIT__</span></div>'
                )
            )
            mistletoe_field = (
                '<div id="mistletoe"><div class="row choice-row"><button class="pill" id="yes" type="button">Yes</button> '
                '<button class="pill" id="no" type="button">No</button></div></div>'
                if mistletoe
                else '<div id="mistletoe" style="display:none"><div class="row">'
                '<button class="pill" id="yes" type="button">Yes</button> <button class="pill" id="no" type="button">No</button>'
                '</div></div>'
            )
            static_dir = Path(__file__).resolve().parents[1] / 'web' / 'static'
            machine_css = (static_dir / 'css' / 'machine.css').read_text(encoding='utf-8')
            machine_js = (static_dir / 'js' / 'machine.js').read_text(encoding='utf-8')
            page = (
                _ENTRY_HTML.replace('__MACHINE_CSS__', machine_css)
                .replace('__MACHINE_JS__', machine_js)
                .replace('__ROOM_NAME__', 'mm-room-' + escape(service.config.room_id))
                .replace('__TICKET__', ticket)
                .replace('__MODE_JSON__', json.dumps(mode))
                .replace('__MISTLETOE_JSON__', json.dumps(mistletoe))
                .replace('__CONDITIONS_JSON__', json.dumps(conds))
                .replace(
                    '__AMOUNT_FIELD__',
                    amount_field.replace('__UNIT__', escape(describe_unit(service.config.unit))),
                )
                .replace('__MISTLETOE_FIELD__', mistletoe_field)
                .replace('__MODE_CLASS__', 'mistletoe-mode' if mistletoe else '')
                .replace(
                    '__STEP_LABEL__',
                    'Mistletoe' if mistletoe else f'{escape(mode)} · {escape(participant.role)}',
                )
                .replace('__HEADLINE__', headline)
                .replace('__INTRO__', intro)
            )
            send_html(self, 200, page)

        def _hear(self, name: str) -> None:
            service = self._service(name)
            ticket = self.headers.get('X-Ticket', '')
            if not isinstance(ticket, str) or not ticket:
                raise HttpError(400, 'ticket required')
            data = read_body(self, MAX_AUDIO_BYTES)
            content_type = self.headers.get('Content-Type', 'application/octet-stream')
            semantic = self.headers.get('X-Semantic', '') == '1'
            send_json(self, 200, service.hear(ticket, data, content_type, semantic))

        def _type(self, name: str) -> None:
            service = self._service(name)
            data = read_json(self)
            ticket = data.get('ticket')
            text = data.get('text')
            if not isinstance(ticket, str) or not isinstance(text, str):
                raise HttpError(400, 'ticket and text required')
            send_json(self, 200, service.typed(ticket, text, data.get('semantic') is True))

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
            threading.Thread(target=service.report_if_ready, daemon=True).start()

        def do_GET(self) -> None:
            self._dispatch('GET')

        def do_POST(self) -> None:
            self._dispatch('POST')

    return RoomHandler
