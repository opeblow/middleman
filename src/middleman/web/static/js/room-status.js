/* The party's view of one room: what phase it is in, in plain words, straight
   from the desk. Nothing here ever sees a limit. "Destroyed" is only shown when
   the desk reports a confirmed 404 (destroyed === true). */
(function () {
  'use strict';
  var main = document.getElementById('main');
  var rid = encodeURIComponent(main.dataset.room), csrf = main.dataset.csrf;
  var $ = function (id) { return document.getElementById(id); };
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var machine = MMMachine.mount($('machine'), { initial: { phase: 'creating', name: 'mm-room-' + main.dataset.room } });
  var VERDICT = {
    overlap: [['You overlap.'], ['Go and'], ['shake on it.', 1]],
    no_overlap: [['No overlap.'], ['Nothing else'], ['to report.', 1]],
    mutual: [['It is'], ['mutual.', 1]],
    not_this_time: [['Not this'], ['time.', 1]]
  };
  var LINES = {
    creating: { k: 'Step 0', h: [['Making your'], ['computer.', 1]], b: 'Preparing a disposable room for your secret. This usually takes a few seconds.' },
    waiting_partner: { k: 'Your computer is ready', h: [['Your secret.'], ['Your room.'], ['Your call.', 1]], b: 'Open your room to enter a limit. Share the invite with exactly one other person.' },
    sealing: { k: 'Sealing', h: [['Both sides'], ['are sealing.', 1]], b: 'Open your room to seal your limit. The room answers as soon as both sides have sealed.' },
    deciding: { k: 'Deciding', h: [['The room'], ['is deciding.', 1]], b: 'Both limits are sealed. The overlap rules are running inside the room.' },
    failed: { k: 'Room not created', h: [['We could not'], ['make your room.', 1]], b: 'Nothing was created, so there is nothing to clean up and no limit left anywhere. Try again in a moment.' },
    closed_unused: { k: 'Closed', h: [['This room closed'], ['without a verdict.', 1]], b: 'It was cancelled or it expired before both sides sealed. The room has been destroyed and nothing was decided.' }
  };
  var timer = null, verdictSeen = false, muted = false, audio = null, privacyLoaded = false;

  function headline(parts) {
    var h = $('headline'); h.replaceChildren();
    parts.forEach(function (p, i) {
      if (i) h.appendChild(document.createElement('br'));
      var s = document.createElement('span'); if (p[1]) s.className = 'm'; s.textContent = p[0]; h.appendChild(s);
    });
  }
  function banner(text, bad) {
    var b = $('banner'); b.hidden = !text; b.textContent = text || ''; b.classList.toggle('bad', !!bad);
  }
  function show(id, on) { $(id).hidden = !on; }
  function fuseOf(d) {
    if (d.destroyed) return 0;
    var left = d.expires_at - (d.now || Math.floor(Date.now() / 1000));
    return Math.max(0, Math.min(1, left / (d.ttl_seconds || 1800)));
  }
  function list(id, items) {
    var ul = $(id); ul.replaceChildren();
    items.forEach(function (t) { var li = document.createElement('li'); li.textContent = t; ul.appendChild(li); });
  }

  async function loadPrivacy() {
    if (privacyLoaded) return;
    var r = await fetch('/api/rooms/' + rid + '/privacy'); if (!r.ok) return;
    var d = await r.json(); privacyLoaded = true;
    var dest = d.destruction;
    $('privacy-destruction').textContent = dest.state === 'confirmed'
      ? 'Destruction confirmed at ' + new Date(dest.confirmed_at * 1000).toLocaleString() + '. ' + dest.meaning
      : dest.state === 'failed' ? 'Destruction is NOT confirmed. ' + dest.meaning
      : 'Destruction is still pending. ' + dest.meaning;
    list('p-revealed', d.revealed); list('p-never', d.never_sent_to_desk);
    list('p-providers', d.provider_exposure); list('p-not', d.not_claimed);
    show('privacy', true);
  }

  function renderJournal(d) {
    var ol = $('journal'); ol.replaceChildren();
    (d.journal || []).forEach(function (e) {
      var li = document.createElement('li');
      var t = document.createElement('time'); t.textContent = new Date(e.ts * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
      li.append(t, ' ', e.text); ol.appendChild(li);
    });
    $('journal-meta').textContent = d.steward_checked_at ? '· last check ' + Math.max(0, Math.floor(Date.now() / 1000) - d.steward_checked_at) + ' s ago' : '';
  }

  function render(d) {
    renderJournal(d);
    var phase = d.phase;
    $('lifecycle').setAttribute('aria-label', 'Room lifecycle');
    MMLifecycle.render($('lifecycle'), d.stages);
    var hasVerdict = !!d.outcome;
    machine.update({
      phase: phase, sealed: d.sealed_count, outcome: d.outcome || null, fuse: fuseOf(d),
      name: 'mm-room-' + main.dataset.room,
      goneAt: d.destroyed_at ? new Date(d.destroyed_at * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''
    });
    show('open-room', false); show('cancel', false); show('retry', false); show('again', false); show('verdict-tools', hasVerdict);
    banner('');
    $('invite').replaceChildren();
    if (hasVerdict) {
      $('kicker').textContent = 'The verdict';
      headline(VERDICT[d.outcome] || [['The verdict'], ['is ready.', 1]]);
      if (phase === 'destroyed') {
        $('body').textContent = 'Destruction confirmed: the Sprites API now answers 404 for this room. The receipt records the outcome only.';
      } else if (phase === 'destroy_failed') {
        $('body').textContent = 'The verdict stands, but we could not confirm the room is gone.';
        banner('Destruction is NOT confirmed. The room may still exist. The desk keeps retrying — you can also retry now.', true);
        show('retry', true);
      } else {
        $('body').textContent = 'The verdict is in. The room is being destroyed — we only say "destroyed" once the Sprites API answers 404.';
      }
      loadPrivacy();
    } else {
      var L = LINES[phase] || LINES.creating;
      $('kicker').textContent = L.k; headline(L.h); $('body').textContent = L.b;
      if (phase === 'sealing' || phase === 'waiting_partner') show('open-room', true);
      if ((phase === 'waiting_partner' || phase === 'sealing') && d.is_creator) show('cancel', true);
      if (phase === 'sealing') $('body').textContent = L.b + ' ' + d.sealed_count + ' of 2 sealed.';
      if (phase === 'failed' || phase === 'closed_unused') show('again', true);
      if (phase === 'failed') banner('Room creation failed. Nothing was stored. The free plan only allows two rooms at once, so if others are busy, wait a minute and try again.', true);
      if (phase === 'destroy_failed') {
        banner('Cleanup of this room is NOT confirmed. The room may still exist. The desk keeps retrying — you can retry now.', true); show('retry', true);
      }
      if (phase === 'waiting_partner' && d.is_creator) loadInvite();
    }
    var done = d.destroyed || phase === 'failed';
    clearTimeout(timer);
    if (!done) timer = setTimeout(poll, phase === 'destroy_failed' ? 5000 : 1500);
  }

  async function loadInvite() {
    var r = await fetch('/api/rooms/' + rid + '/invite');
    if (!r.ok) {
      // Invites are stored only as hashes, so after a desk restart the link cannot be shown again.
      $('invite').textContent = 'The invite link can no longer be shown (the desk restarted and keeps only a hash of it). Cancel this room and make a new one.';
      return;
    }
    var j = await r.json(), wrap = $('invite');
    var label = document.createElement('label'); label.className = 'k'; label.textContent = 'Single-use invite link'; label.htmlFor = 'invite-url';
    var input = document.createElement('input'); input.id = 'invite-url'; input.readOnly = true; input.value = j.invite_url;
    var btn = document.createElement('button'); btn.className = 'pill quiet'; btn.type = 'button'; btn.textContent = 'Copy link';
    btn.onclick = function () { navigator.clipboard.writeText(input.value).then(function () { $('msg').textContent = 'Invite link copied.'; }); };
    wrap.append(label, document.createElement('br'), input, ' ', btn);
  }

  async function poll() {
    var r;
    try { r = await fetch('/api/rooms/' + rid); } catch (e) {
      banner('Connection lost. Retrying…', false); timer = setTimeout(poll, 3000); return;
    }
    if (r.status === 401 || r.status === 302) {
      banner('', false); $('headline').textContent = 'Your session ended.'; $('kicker').textContent = 'Signed out';
      $('body').textContent = 'Your room is not affected. Sign in again to get back to it.';
      var a = $('again'); a.textContent = 'Sign in again'; a.href = '/auth/login?next=' + encodeURIComponent('/room/' + rid); a.hidden = false;
      return;
    }
    if (r.status === 404) {
      $('headline').textContent = 'Room not found.'; $('kicker').textContent = 'Not found';
      $('body').textContent = 'This room does not exist, or you are not one of its two people.';
      $('again').hidden = false; return;
    }
    if (!r.ok) { banner('The desk had a problem. Retrying…', false); timer = setTimeout(poll, 4000); return; }
    render(await r.json());
  }

  $('cancel').onclick = async function () {
    var b = $('cancel'); b.disabled = true; $('msg').textContent = 'Cancelling room…';
    var r = await fetch('/api/rooms/' + rid + '/cancel', { method: 'POST', headers: { 'X-CSRF-Token': csrf } });
    var d = await r.json();
    if (!r.ok) { $('msg').textContent = d.message || 'Could not cancel'; b.disabled = false; return; }
    $('msg').textContent = 'Room deletion verified.'; poll();
  };
  $('retry').onclick = async function () {
    var b = $('retry'); b.disabled = true; $('msg').textContent = 'Retrying destruction…';
    var r = await fetch('/api/rooms/' + rid + '/retry-destroy', { method: 'POST', headers: { 'X-CSRF-Token': csrf } });
    var d = await r.json().catch(function () { return {}; });
    $('msg').textContent = r.ok && d.destroyed ? 'Destruction confirmed.' : (d.message || 'Still not confirmed. The desk will keep trying.');
    b.disabled = false; poll();
  };
  $('receipt').onclick = async function () {
    var b = $('receipt'); b.disabled = true; var r = await fetch('/api/rooms/' + rid + '/receipt');
    if (!r.ok) { b.textContent = 'Receipt pending — retry'; b.disabled = false; return; }
    var a = document.createElement('a'); a.href = URL.createObjectURL(await r.blob()); a.download = 'middleman-receipt.txt'; a.click();
    URL.revokeObjectURL(a.href); b.disabled = false;
  };
  $('muteVerdict').onclick = function () {
    muted = !muted; var m = $('muteVerdict'); m.textContent = muted ? 'Unmute' : 'Mute'; m.setAttribute('aria-pressed', String(muted)); if (audio) audio.muted = muted;
  };
  $('readVerdict').onclick = async function () {
    var r = await fetch('/api/rooms/' + rid + '/speech');
    if (!r.ok) { $('msg').textContent = 'Speech is unavailable right now.'; return; }
    var url = URL.createObjectURL(await r.blob()); audio = new Audio(url); audio.muted = muted;
    audio.onended = function () { URL.revokeObjectURL(url); audio = null; };
    try { await audio.play(); } catch (e) { $('msg').textContent = 'Tap to play the verdict audio.'; }
  };
  poll();
})();
