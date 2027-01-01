/* The offer call: a solo, fully local, clearly simulated demo. No network calls.
   Jordan's budget is synthetic demo data, disclosed after the verdict. The verdict
   is computed by MMRules (shared vectors with the Python rules). The attempt
   counter lives in this tab only: it illustrates the real server-side rule and
   is NOT a security control. */
(function () {
  'use strict';
  var shell = document.querySelector('.demo-shell');
  var LIMIT = parseInt(shell.dataset.pairLimit, 10) || 2;
  var KEY = 'mm-demo-v2';
  var EMPLOYERS = [
    { max: 96000, cond: [] },
    { max: 104000, cond: [['remote', 'refuse']] },
    { max: 74000, cond: [] }
  ];
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var HOLD_MS = 900, STEP = reduced ? 0 : 1100;
  var $ = function (id) { return document.getElementById(id); };
  var SCENES = ['scene-ask', 'scene-told', 'scene-room', 'scene-verdict', 'scene-guard'];
  var machine = MMMachine.mount($('machine'), { initial: { phase: 'creating', simulated: true, name: 'mm-room-demo', slotLabels: ['YOU', 'JORDAN'], fuse: 1 } });
  machine.update({ phase: 'waiting_partner', simulated: true, name: 'mm-room-demo', slotLabels: ['YOU', 'JORDAN'], fuse: 1, slots: [false, false] });

  function load() { try { return JSON.parse(sessionStorage.getItem(KEY)); } catch (e) { return null; } }
  function save(s) { try { sessionStorage.setItem(KEY, JSON.stringify(s)); } catch (e) { /* private mode */ } }
  function fresh() { var a = new Uint32Array(1); crypto.getRandomValues(a); return { employer: a[0] % EMPLOYERS.length, attempts: 0 }; }
  var state = load() || fresh(); save(state);
  var timers = [];
  function later(fn, ms) { timers.push(setTimeout(fn, ms)); }
  function clearTimers() { timers.forEach(clearTimeout); timers = []; }

  function money(n) { return '$' + n.toLocaleString('en-US'); }
  function scene(id) { SCENES.forEach(function (s) { $(s).hidden = s !== id; }); }
  function attemptsLine() {
    $('attempts').textContent = 'Demo rooms used: ' + state.attempts + ' of ' + LIMIT + ' (a demo of the real repeat-question guard).';
  }
  function parseAmount(raw) {
    var m = /^\s*\$?\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(k)?\s*$/i.exec(raw || '');
    if (!m) return null;
    var n = Math.round(parseFloat(m[1].replace(/,/g, '')) * (m[2] ? 1000 : 1));
    return n >= 20000 && n <= 500000 ? n : null;
  }
  function readInput() {
    var err = $('amount-error'); err.textContent = '';
    var amount = parseAmount($('amount').value);
    if (amount === null) { err.textContent = 'Enter a whole yearly amount between 20,000 and 500,000, like 82,000.'; $('amount').focus(); return null; }
    return amount;
  }
  function setM(o) {
    var base = { simulated: true, name: 'mm-room-demo', slotLabels: ['YOU', 'JORDAN'], fuse: 1 };
    Object.keys(o).forEach(function (k) { base[k] = o[k]; });
    machine.update(base);
  }

  /* --- path 1: just say it --- */
  function told() {
    var amount = readInput(); if (amount === null) return;
    var e = EMPLOYERS[state.employer];
    scene('scene-told');
    var gap = e.max - amount;
    $('told-title').textContent = gap > 0
      ? 'Make-believe: Jordan offers exactly ' + money(amount) + '.'
      : 'Make-believe: Jordan says that is above budget.';
    $('told-body').textContent = gap > 0
      ? 'Assumption: once Jordan hears your floor, Jordan offers no more than it. In this simulation Jordan’s budget was ' + money(e.max) + ', so ' + money(gap) + ' a year would go unspent. Invented numbers, invented recruiter.'
      : 'Assumption: Jordan’s simulated budget is below your number. Now Jordan knows your floor, and you still do not know the budget.';
    $('told-title').focus();
  }

  /* --- path 2: the room --- */
  function run(amount, needRemote) {
    var e = EMPLOYERS[state.employer];
    var outcome = MMRules.decideMoney({ amount: e.max, conditions: e.cond }, { amount: amount, conditions: needRemote ? [['remote', 'need']] : [] });
    state.attempts += 1; save(state);
    $('amount').value = '';  // the number is never kept on this page
    clearTimers();
    scene('scene-room');
    $('scene-room').scrollIntoView({ block: 'start', behavior: reduced ? 'auto' : 'smooth' });
    setM({ phase: 'creating' });
    $('room-line').textContent = 'A fresh computer is being built for this one question.';
    later(function () { setM({ phase: 'waiting_partner', slots: [false, false] }); $('room-line').textContent = 'Jordan joins. Nothing has been said yet.'; }, STEP);
    later(function () { setM({ phase: 'sealing', slots: [true, false], sealed: 1 }); $('room-title').innerHTML = 'Sealed.<br><em>The number left your hands.</em>'; $('room-line').textContent = 'Your limit is inside. Jordan’s coin is still in their pocket.'; }, STEP * 2);
    later(function () { setM({ phase: 'sealing', slots: [true, true], sealed: 2 }); $('room-line').textContent = 'Northwind’s budget goes in (demo data). Neither of you can see the other’s.'; }, STEP * 3.2);
    later(function () { setM({ phase: 'deciding', slots: [true, true], sealed: 2 }); $('room-title').innerHTML = 'Deciding.<br><em>Rules, not a chatbot.</em>'; $('room-line').textContent = 'A fixed rule compares two numbers and any non-negotiables. It can only answer yes or no.'; }, STEP * 4.2);
    later(function () { setM({ phase: 'destroy_pending', slots: [true, true], sealed: 2, outcome: outcome }); $('room-title').innerHTML = 'Verdict in.<br><em>Now the room is deleted.</em>'; $('room-line').textContent = 'A real room waits for the Sprites API to answer 404 before saying gone. This one is a drawing.'; }, STEP * 5.6);
    later(function () { setM({ phase: 'destroyed', slots: [true, true], sealed: 2, outcome: outcome, fuse: 0 }); }, STEP * 6.8);
    later(function () { verdict(outcome, amount, needRemote); }, STEP * 7.6);
  }
  function lifecycleFrames() {
    var notes = 'Simulated';
    return [
      { id: 'created', label: 'Room created', state: 'done', note: 'A drawing, not a Sprite.' },
      { id: 'joined', label: 'Jordan joined (demo data)', state: 'done', note: '' },
      { id: 'sealed', label: 'Both limits sealed', state: 'done', note: 'Your limit went to the room, not to any desk.' },
      { id: 'decided', label: 'Verdict reached', state: 'done', note: 'Computed by the overlap rules, in your browser.' },
      { id: 'destroyed', label: 'Destruction simulated, not confirmed', state: 'done', note: notes + ': a real room waits for a 404 here.' }
    ];
  }
  function verdict(outcome, amount, needRemote) {
    var e = EMPLOYERS[state.employer];
    scene('scene-verdict');
    var yes = outcome === 'overlap';
    $('verdict-title').textContent = yes ? 'You overlap.' : 'No overlap.';
    $('verdict-sub').textContent = yes
      ? 'There is room to talk. Maya and Jordan each learned exactly this, and nothing else.'
      : 'Nothing else to report: not the gap, not who was closer, not whether it was money or a condition.';
    $('led-revealed').textContent = yes ? 'You overlap.' : 'No overlap.';
    $('led-private').textContent = 'Your ' + money(amount) + (needRemote ? ' and your need to work remotely' : '') + ', and Jordan’s budget. Neither reached the other person, or any server.';
    $('led-demo').textContent = 'Shown here only because Jordan is synthetic: Northwind’s sealed budget was ' + money(e.max) + (e.cond.length ? ' and it refuses remote work' : '') +
      '. In a real room nobody ever sees the other side’s number, and “you overlap” is not an offer: it only means there is room to talk.';
    MMLifecycle.render($('lifecycle'), lifecycleFrames(), { simulated: true });
    $('verdict-title').focus();
  }

  /* --- press and hold to seal --- */
  var btn = $('seal-btn'), holdTimer = null, holdStart = 0, holding = false;
  function ring(p) { btn.style.setProperty('--hold', String(p)); }
  function cancelHold() { holding = false; clearInterval(holdTimer); ring(0); btn.classList.remove('is-holding'); }
  function seal() {
    if (state.attempts >= LIMIT) { scene('scene-guard'); return; }
    var amount = readInput(); if (amount === null) return;
    run(amount, $('need-remote').checked);
  }
  btn.addEventListener('pointerdown', function (ev) {
    if (ev.button !== 0 && ev.pointerType === 'mouse') return;
    if (reduced) return;
    ev.preventDefault();
    if (state.attempts >= LIMIT) { scene('scene-guard'); return; }
    if (readInput() === null) return;
    holding = true; holdStart = Date.now(); btn.classList.add('is-holding');
    holdTimer = setInterval(function () {
      var p = Math.min(1, (Date.now() - holdStart) / HOLD_MS); ring(p);
      if (p >= 1) { cancelHold(); seal(); }
    }, 30);
  });
  ['pointerup', 'pointerleave', 'pointercancel'].forEach(function (t) { btn.addEventListener(t, function () { if (holding) cancelHold(); }); });
  btn.addEventListener('click', function (ev) {
    if (ev.detail === 0 || reduced) { seal(); }   // keyboard, assistive tech, reduced motion: one press
  });
  btn.addEventListener('contextmenu', function (ev) { ev.preventDefault(); });
  $('amount').addEventListener('keydown', function (ev) { if (ev.key === 'Enter') { ev.preventDefault(); seal(); } });
  $('tell-btn').addEventListener('click', told);
  $('told-back').addEventListener('click', function () { scene('scene-ask'); $('amount').focus(); });

  function back() {
    if (state.attempts >= LIMIT) { scene('scene-guard'); return; }
    clearTimers(); scene('scene-ask'); attemptsLine();
    setM({ phase: 'waiting_partner', slots: [false, false] }); $('amount').focus();
  }
  function reset() { state = fresh(); save(state); back(); }
  $('again').addEventListener('click', back);
  $('reset').addEventListener('click', reset);
  $('reset2').addEventListener('click', reset);
  scene('scene-ask'); attemptsLine();
})();
