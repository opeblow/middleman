/* Landing hero: an ILLUSTRATION of one room's life, looping. It is labelled as an
   illustration (stamp + dashed edge) and talks to nothing. Reduced motion: one still frame. */
(function () {
  'use strict';
  var host = document.getElementById('hero-room');
  if (!host || !window.MMMachine) return;
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var strip = document.querySelectorAll('.life-strip li');
  var base = { simulated: true, label: 'ILLUSTRATION', name: 'mm-room-1a2b3c', slotLabels: ['YOU', 'THEM'], fuse: 1 };
  var m = MMMachine.mount(host, { caption: false, sound: false });
  var FRAMES = [
    [1700, 'born', { phase: 'creating' }],
    [1000, 'born', { phase: 'waiting_partner', slots: [false, false] }],
    [1200, 'sealed', { phase: 'sealing', sealed: 1, slots: [true, false], fuse: .8 }],
    [1300, 'sealed', { phase: 'sealing', sealed: 2, slots: [true, true], fuse: .7 }],
    [1700, 'answered', { phase: 'deciding', sealed: 2, slots: [true, true], fuse: .62 }],
    [1900, 'answered', { phase: 'destroy_pending', sealed: 2, slots: [true, true], outcome: 'overlap', fuse: .6 }],
    [3000, 'gone', { phase: 'destroyed', sealed: 2, slots: [true, true], outcome: 'overlap', fuse: 0 }]
  ];
  function show(i) {
    var f = FRAMES[i], o = {};
    Object.keys(base).forEach(function (k) { o[k] = base[k]; });
    Object.keys(f[2]).forEach(function (k) { o[k] = f[2][k]; });
    m.update(o);
    strip.forEach(function (li) { li.classList.toggle('on', li.dataset.step === f[1]); });
  }
  if (reduced) { show(5); return; }
  var i = 0, timer = null;
  function step() { show(i); var d = FRAMES[i][0]; i = (i + 1) % FRAMES.length; timer = setTimeout(step, d); }
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) { clearTimeout(timer); timer = null; } else if (!timer) step();
  });
  step();
})();
