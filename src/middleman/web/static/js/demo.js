/* Solo judge demo. Everything here is synthetic and local: no network calls.
   The landlord's limit is demo data, disclosed after the verdict. The verdict
   itself is computed by MMRules (shared vectors with the Python rules). */
(function () {
  'use strict';
  var shell = document.querySelector('.demo-shell');
  var LIMIT = parseInt(shell.dataset.pairLimit, 10) || 2;
  var KEY = 'mm-demo-v1';
  var LANDLORDS = [
    { min: 1650, cond: [] },
    { min: 1850, cond: [['pets', 'refuse']] },
    { min: 2300, cond: [['parking', 'refuse']] }
  ];
  var LABEL = { pets: 'pets', parking: 'parking' };
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var STEP_MS = reduced ? 0 : 750;

  var $ = function (id) { return document.getElementById(id); };
  var form = $('seal-form'), roomCard = $('room-card'), verdictCard = $('verdict-card'), guardCard = $('guard-card');
  var steps = document.querySelectorAll('.demo-steps li');

  function load() { try { return JSON.parse(sessionStorage.getItem(KEY)); } catch (e) { return null; } }
  function save(s) { try { sessionStorage.setItem(KEY, JSON.stringify(s)); } catch (e) { /* private mode */ } }
  function fresh() {
    var a = new Uint32Array(1); crypto.getRandomValues(a);
    return { landlord: a[0] % LANDLORDS.length, attempts: 0 };
  }
  var state = load() || fresh();
  save(state);

  function money(n) { return '$' + n.toLocaleString('en-US'); }
  function setStep(n) {
    steps.forEach(function (li, i) {
      li.classList.toggle('past', i + 1 < n);
      if (i + 1 === n) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current');
    });
  }
  function show(card) {
    [form, roomCard, verdictCard, guardCard].forEach(function (c) { c.hidden = c !== card; });
  }
  function attemptsLine() {
    $('attempts').textContent = 'Room ' + Math.min(state.attempts + 1, LIMIT) + ' of ' + LIMIT +
      ' allowed today for this pair (a demo of the real inference guard).';
  }

  function parseAmount(raw) {
    var m = /^\s*\$?\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(k)?\s*$/i.exec(raw || '');
    if (!m) return null;
    var n = parseFloat(m[1].replace(/,/g, '')) * (m[2] ? 1000 : 1);
    n = Math.round(n);
    return n >= 1 && n <= 1e12 ? n : null;
  }

  function frames(roomName, sealedNote) {
    function st(created, joined, sealedState, sealedLabel, decided, destroyed, destroyedLabel, notes) {
      notes = notes || {};
      return [
        { id: 'created', label: 'Room created', state: created, note: notes.created || '' },
        { id: 'joined', label: 'Landlord joined (demo data)', state: joined, note: '' },
        { id: 'sealed', label: sealedLabel, state: sealedState, note: notes.sealed || '' },
        { id: 'decided', label: 'Verdict reached', state: decided, note: notes.decided || '' },
        { id: 'destroyed', label: destroyedLabel, state: destroyed, note: notes.destroyed || '' }
      ];
    }
    var made = 'A fresh computer, born for this one question (simulated).';
    return [
      st('done', 'active', 'pending', 'Limits sealed (0 of 2)', 'pending', 'pending', 'Destruction confirmed', { created: made }),
      st('done', 'done', 'active', 'Limits sealed (0 of 2)', 'pending', 'pending', 'Destruction confirmed', { created: made }),
      st('done', 'done', 'active', 'Limits sealed (1 of 2)', 'pending', 'pending', 'Destruction confirmed', { created: made, sealed: 'The landlord sealed (demo data).' }),
      st('done', 'done', 'done', 'Both limits sealed', 'active', 'pending', 'Destruction confirmed', { created: made, sealed: sealedNote }),
      st('done', 'done', 'done', 'Both limits sealed', 'done', 'active', 'Destroying — a real room waits here for a 404', { created: made, sealed: sealedNote, decided: 'Computed by the overlap rules. Only this answer leaves the room.' }),
      st('done', 'done', 'done', 'Both limits sealed', 'done', 'done', 'Destruction simulated, not confirmed', { created: made, sealed: sealedNote, decided: 'Computed by the overlap rules. Only this answer leaves the room.', destroyed: 'No Sprite existed, so there was no 404 to wait for. In a real room this step turns green only after the Sprites API says 404.' })
    ];
  }

  function play(outcome, landlord, amount) {
    show(roomCard); setStep(2);
    var name = 'mm-room-demo-' + Array.prototype.map.call(crypto.getRandomValues(new Uint8Array(3)), function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
    $('room-name').textContent = name + '  ·  simulated, no such Sprite';
    var list = $('lifecycle'); list.replaceChildren();
    var fs = frames(name, 'Your limit went to the room, not to any desk.');
    var i = 0;
    (function tick() {
      MMLifecycle.render(list, fs[i], { simulated: true });
      i += 1;
      if (i < fs.length) setTimeout(tick, STEP_MS); else setTimeout(function () { verdict(outcome, landlord); }, STEP_MS);
    })();
  }

  function verdict(outcome, landlord) {
    show(verdictCard); setStep(3);
    var yes = outcome === 'overlap';
    $('verdict-title').textContent = yes ? 'You overlap.' : 'No overlap.';
    $('verdict-sub').textContent = yes
      ? 'Go and shake on it. Maya and the landlord each learned exactly this — and nothing else.'
      : 'Nothing else to report — not the gap, not who was closer, not whether it was the money or a condition.';
    var refuses = landlord.cond.map(function (c) { return LABEL[c[0]]; });
    $('reveal').textContent = 'The landlord (synthetic) had sealed a minimum of ' + money(landlord.min) +
      (refuses.length ? ' and refuses ' + refuses.join(' and ') : ' with no conditions') + '.';
    $('again').hidden = false;
    $('verdict-title').focus();
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var err = $('amount-error'); err.textContent = '';
    if (state.attempts >= LIMIT) { show(guardCard); return; }
    var amount = parseAmount($('amount').value);
    if (amount === null) { err.textContent = 'Enter a whole amount, like 1,900.'; $('amount').focus(); return; }
    var conds = Array.prototype.map.call(form.querySelectorAll('input[name=cond]:checked'), function (c) { return [c.value, 'need']; });
    var landlord = LANDLORDS[state.landlord];
    var outcome = MMRules.decideMoney({ amount: amount, conditions: conds }, { amount: landlord.min, conditions: landlord.cond });
    state.attempts += 1; save(state);
    $('amount').value = '';  // the number is never stored, not even in this page
    play(outcome, landlord, amount);
  });

  function again() {
    if (state.attempts >= LIMIT) { show(guardCard); setStep(3); guardCard.querySelector('h2').scrollIntoView({ block: 'nearest' }); return; }
    show(form); setStep(1); attemptsLine(); $('amount').focus();
  }
  function reset() { state = fresh(); save(state); show(form); setStep(1); attemptsLine(); $('amount').focus(); }
  $('again').addEventListener('click', again);
  $('reset').addEventListener('click', reset);
  $('reset2').addEventListener('click', reset);

  show(form); attemptsLine();
})();
