/* The Room: a drawing of the disposable computer whose every part is driven by a
   real lifecycle phase (from the desk) or, in the solo demo, a simulated one.
   It never receives a limit. "Gone" is drawn only for phase destroyed/closed_unused,
   which the desk reports only after the Sprites API answered 404. A simulated room
   is hatched, dashed and stamped, and can never be mistaken for a real one. */
(function (root) {
  'use strict';
  var SVG = 'http://www.w3.org/2000/svg';
  var TEMPLATE =
    '<svg class="mc-svg" viewBox="0 0 320 424" role="img" aria-labelledby="mc-title">' +
    '<title id="mc-title">The disposable room</title>' +
    '<defs>' +
    '<linearGradient id="mc-silver" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#d7dae1"/></linearGradient>' +
    '<linearGradient id="mc-gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f6dd95"/><stop offset="1" stop-color="#b8893a"/></linearGradient>' +
    '<pattern id="mc-hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="8" height="8" fill="none"/><line x1="0" y1="0" x2="0" y2="8" stroke="#0c0d10" stroke-opacity=".10" stroke-width="2"/></pattern>' +
    '<pattern id="mc-hazard" width="16" height="16" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="16" height="16" fill="#b3392f"/><rect width="8" height="16" fill="#0c0d10"/></pattern>' +
    '<clipPath id="mc-slot-clip"><rect x="0" y="0" width="320" height="156"/></clipPath>' +
    '</defs>' +
    '<g class="mc-body">' +
    '<rect class="mc-hazard" x="34" y="50" width="252" height="302" rx="30" fill="none" stroke="url(#mc-hazard)" stroke-width="10"/>' +
    '<rect class="mc-chassis" x="40" y="56" width="240" height="290" rx="26" fill="url(#mc-silver)" stroke="#aeb3bd" stroke-width="2"/>' +
    '<rect class="mc-hatch" x="40" y="56" width="240" height="290" rx="26" fill="url(#mc-hatch)"/>' +
    '<rect x="84" y="70" width="140" height="28" rx="7" fill="#0c0d10"/>' +
    '<text class="mc-name" x="154" y="89" text-anchor="middle" fill="#ecd9a0" font-family="ui-monospace,Menlo,monospace" font-size="11"></text>' +
    '<circle class="mc-lamp" cx="255" cy="84" r="8"/>' +
    '<rect x="40" y="108" width="240" height="3" fill="url(#mc-gold)" opacity=".85"/>' +
    '<g fill="#b4b9c3"><circle cx="64" cy="80" r="3.5"/><circle cx="64" cy="322" r="3.5"/><circle cx="256" cy="322" r="3.5"/></g>' +
    '<g stroke="#b4b9c3" stroke-width="3" stroke-linecap="round"><line x1="120" y1="290" x2="200" y2="290"/><line x1="128" y1="297" x2="192" y2="297"/></g>' +
    '<g class="mc-slot mc-slot-1"><rect x="58" y="146" width="62" height="12" rx="6" fill="#15171c"/><rect class="mc-glow" x="62" y="149" width="54" height="6" rx="3"/>' +
    '<g clip-path="url(#mc-slot-clip)"><g class="mc-coin"><circle cx="89" cy="146" r="17" fill="url(#mc-gold)" stroke="#8a6524" stroke-width="1.5"/><text x="89" y="152" text-anchor="middle" font-family="Inter,sans-serif" font-weight="800" font-size="17" fill="#5b3f0f">M</text></g></g></g>' +
    '<g class="mc-slot mc-slot-2"><rect x="200" y="146" width="62" height="12" rx="6" fill="#15171c"/><rect class="mc-glow" x="204" y="149" width="54" height="6" rx="3"/>' +
    '<g clip-path="url(#mc-slot-clip)"><g class="mc-coin"><circle cx="231" cy="146" r="17" fill="url(#mc-gold)" stroke="#8a6524" stroke-width="1.5"/><text x="231" y="152" text-anchor="middle" font-family="Inter,sans-serif" font-weight="800" font-size="17" fill="#5b3f0f">M</text></g></g></g>' +
    '<text class="mc-slot-label mc-l1" x="89" y="180" text-anchor="middle"></text><text class="mc-slot-label mc-l2" x="231" y="180" text-anchor="middle"></text>' +
    '<rect x="108" y="196" width="104" height="86" rx="16" fill="#0c0d10"/>' +
    '<g class="mc-idle" fill="#3b3e46"><circle cx="138" cy="239" r="5"/><circle cx="160" cy="239" r="5"/><circle cx="182" cy="239" r="5"/></g>' +
    '<g class="mc-think" fill="#ecd9a0"><circle cx="138" cy="239" r="5"/><circle cx="160" cy="239" r="5"/><circle cx="182" cy="239" r="5"/></g>' +
    '<g class="mc-glyph mc-g-overlap" fill="none" stroke="#f3d98b" stroke-width="5"><circle cx="146" cy="239" r="22"/><circle cx="174" cy="239" r="22"/></g>' +
    '<g class="mc-glyph mc-g-apart" fill="none" stroke="#9aa0ab" stroke-width="5"><circle cx="134" cy="239" r="16"/><circle cx="186" cy="239" r="16"/></g>' +
    '<text class="mc-fuse-label" x="84" y="311" font-family="Inter,sans-serif" font-size="9" font-weight="700" letter-spacing="1.4" fill="#6c7078">LIFESPAN</text>' +
    '<rect x="84" y="318" width="152" height="8" rx="4" fill="#c3c7cf"/><rect class="mc-fuse" x="84" y="318" width="152" height="8" rx="4" fill="url(#mc-gold)"/>' +
    '<path class="mc-crack" d="M60 70 L92 150 L70 190 L110 250 L84 330" fill="none" stroke="#b3392f" stroke-width="3" stroke-linejoin="round"/>' +
    '</g>' +
    '<g class="mc-tomb"><rect x="40" y="56" width="240" height="290" rx="26" fill="none" stroke="#8c9097" stroke-width="2" stroke-dasharray="6 7"/>' +
    '<g class="mc-tg mc-tg-overlap" fill="none" stroke="#b8893a" stroke-width="5"><circle cx="146" cy="142" r="22"/><circle cx="174" cy="142" r="22"/></g>' +
    '<g class="mc-tg mc-tg-apart" fill="none" stroke="#8c9097" stroke-width="5"><circle cx="134" cy="142" r="16"/><circle cx="186" cy="142" r="16"/></g>' +
    '<text class="mc-tomb-1" x="160" y="214" text-anchor="middle" font-family="Inter,sans-serif" font-weight="700" font-size="20" fill="#0c0d10"></text>' +
    '<text class="mc-tomb-2" x="160" y="240" text-anchor="middle" font-family="ui-monospace,Menlo,monospace" font-size="11" fill="#4d5158"></text>' +
    '<text class="mc-tomb-3" x="160" y="262" text-anchor="middle" font-family="Inter,sans-serif" font-size="11" fill="#6c7078"></text></g>' +
    '<g class="mc-stamp" transform="rotate(-3 160 384)"><rect x="50" y="362" width="220" height="44" rx="8" fill="#fff" stroke="#0c0d10" stroke-width="3" stroke-dasharray="7 5"/>' +
    '<text class="mc-stamp-text" x="160" y="392" text-anchor="middle" font-family="Inter,sans-serif" font-weight="800" font-size="21" letter-spacing="3.5" fill="#0c0d10">SIMULATION</text></g>' +
    '</svg>';

  var CAPTION = {
    creating: 'Building a fresh computer for this one question.',
    waiting_partner: 'Running. Waiting for the second person.',
    sealing: function (n) { return n + ' of 2 limits sealed. The desk never receives them.'; },
    deciding: 'Both sealed. The room is computing the verdict.',
    destroy_pending: 'Verdict is in. Delete sent. Waiting for the Sprites API to answer 404.',
    destroy_failed: 'NOT confirmed gone. The room may still exist. Retrying.',
    destroyed: 'Confirmed gone: the Sprites API answered 404.',
    closed_unused: 'Closed without a verdict. Confirmed gone (404).',
    failed: 'Never built. Nothing was stored.'
  };
  var CAPTION_SIM = {
    creating: 'Simulated: a fresh computer would be built here.',
    waiting_partner: 'Simulated: waiting for the second person.',
    sealing: function (n) { return 'Simulated: ' + n + ' of 2 limits sealed.'; },
    deciding: 'Simulated: both sealed, the rules are running in your browser.',
    destroy_pending: 'Simulated: a real room would now wait for a 404.',
    destroyed: 'Simulated destruction. Nothing was deleted, because nothing existed.'
  };
  var LAMP = { creating: 'off', waiting_partner: 'amber', sealing: 'amber', deciding: 'ink', destroy_pending: 'blink', destroy_failed: 'red', destroyed: 'off', closed_unused: 'off', failed: 'off' };

  var ctx = null;
  function beep(freq, ms, type, gain, when) {
    if (!ctx) return;
    var t0 = ctx.currentTime + (when || 0), o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type || 'sine'; o.frequency.value = freq;
    g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(gain || 0.06, t0 + 0.01);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + ms / 1000);
    o.connect(g); g.connect(ctx.destination); o.start(t0); o.stop(t0 + ms / 1000 + 0.02);
  }
  var SOUNDS = {
    coin: function () { beep(988, 90, 'triangle', 0.07); beep(1319, 140, 'triangle', 0.06, 0.08); },
    verdict: function (o) { if (o === 'overlap' || o === 'mutual') { beep(523, 260, 'sine', .07); beep(659, 260, 'sine', .06, .04); beep(784, 420, 'sine', .06, .08); } else { beep(330, 300, 'sine', .06); beep(311, 460, 'sine', .05, .16); } },
    gone: function () { beep(196, 700, 'sine', .07); beep(98, 1100, 'sine', .06, .25); },
    fail: function () { beep(140, 220, 'sawtooth', .05); beep(120, 320, 'sawtooth', .05, .24); }
  };

  function mount(host, opts) {
    opts = opts || {};
    host.classList.add('mc');
    host.innerHTML = TEMPLATE +
      (opts.caption === false ? '' : '<p class="mc-caption" aria-live="polite"></p>') +
      (opts.sound === false ? '' : '<button class="mc-sound" type="button" aria-pressed="false">Sound off</button>');
    var svg = host.querySelector('.mc-svg'), cap = host.querySelector('.mc-caption') || document.createElement('p');
    var soundBtn = host.querySelector('.mc-sound') || document.createElement('button');
    var sound = false, last = { phase: null, sealed: 0, outcome: null };
    var fuseEl = host.querySelector('.mc-fuse');
    soundBtn.addEventListener('click', function () {
      sound = !sound;
      soundBtn.setAttribute('aria-pressed', String(sound)); soundBtn.textContent = sound ? 'Sound on' : 'Sound off';
      if (sound) { try { ctx = ctx || new (window.AudioContext || window.webkitAudioContext)(); SOUNDS.coin(); } catch (e) { sound = false; soundBtn.textContent = 'Sound unavailable'; } }
    });

    function update(s) {
      var phase = CAPTION[s.phase] ? s.phase : 'creating';
      var sealed = Math.max(0, Math.min(2, s.sealed || 0));
      var sim = !!s.simulated;
      host.dataset.phase = phase; host.dataset.sim = String(sim);
      svg.setAttribute('data-phase', phase); svg.setAttribute('data-sim', String(sim));
      svg.setAttribute('data-sealed', String(sealed));
      svg.setAttribute('data-outcome', s.outcome || '');
      svg.setAttribute('data-lamp', LAMP[phase] || 'off');
      var slot1 = host.querySelector('.mc-slot-1'), slot2 = host.querySelector('.mc-slot-2');
      // Which coin is in first is unknown to the desk; the demo knows and says so.
      var order = s.sealedOrder || [true, false];
      var full = [sealed >= 1, sealed >= 2];
      if (s.slots) full = s.slots;
      slot1.setAttribute('data-full', String(!!full[0])); slot2.setAttribute('data-full', String(!!full[1]));
      var labels = s.slotLabels || ['1', '2'];
      host.querySelector('.mc-l1').textContent = labels[0]; host.querySelector('.mc-l2').textContent = labels[1];
      var nm = s.name || '';
      if (nm.length > 18) nm = nm.slice(0, 8) + '…' + nm.slice(-6);
      host.querySelector('.mc-name').textContent = nm;
      var g = (s.outcome === 'overlap' || s.outcome === 'mutual') ? 'overlap' : (s.outcome ? 'apart' : '');
      svg.setAttribute('data-glyph', g);
      var fuse = s.fuse == null ? 1 : Math.max(0, Math.min(1, s.fuse));
      fuseEl.setAttribute('width', String(152 * fuse));
      var gone = phase === 'destroyed' || phase === 'closed_unused';
      var t1 = host.querySelector('.mc-tomb-1'), t2 = host.querySelector('.mc-tomb-2'), t3 = host.querySelector('.mc-tomb-3');
      var word = s.label ? s.label.charAt(0) + s.label.slice(1).toLowerCase() : 'Simulated';
      host.querySelector('.mc-stamp-text').textContent = (s.label || 'SIMULATION').toUpperCase();
      t1.textContent = sim ? word : (phase === 'closed_unused' ? 'Closed' : 'Gone');
      t2.textContent = nm;
      t3.textContent = gone ? (sim ? 'nothing was deleted' : (s.goneAt ? 'confirmed ' + s.goneAt + ' · 404' : 'confirmed · 404')) : '';
      var table = sim ? CAPTION_SIM : CAPTION;
      var c = table[phase] || CAPTION[phase];
      cap.textContent = typeof c === 'function' ? c(sealed) : c;
      host.setAttribute('data-caption-state', phase);
      if (sound) {
        if (sealed > last.sealed) SOUNDS.coin();
        if (s.outcome && !last.outcome) SOUNDS.verdict(s.outcome);
        if (gone && last.phase !== phase) SOUNDS.gone();
        if (phase === 'destroy_failed' && last.phase !== phase) SOUNDS.fail();
      }
      last = { phase: phase, sealed: sealed, outcome: s.outcome };
    }
    if (opts.initial) update(opts.initial);
    return { update: update, el: host };
  }
  root.MMMachine = { mount: mount };
})(window);
