/* Renders the life of a disposable room. Used by the real room page (stages come
   from the desk) and by the solo demo (stages are simulated and say so). */
(function (root) {
  'use strict';
  var ICON = { done: '✓', active: '', pending: '', failed: '!' };
  var SR = { done: 'done', active: 'in progress', pending: 'not yet', failed: 'failed' };

  function render(list, stages, opts) {
    opts = opts || {};
    var byId = {};
    Array.prototype.forEach.call(list.children, function (li) { byId[li.dataset.id] = li; });
    stages.forEach(function (s) {
      var li = byId[s.id];
      if (!li) {
        li = document.createElement('li');
        li.dataset.id = s.id;
        li.className = 'lc-stage';
        li.innerHTML = '<span class="lc-dot" aria-hidden="true"></span>' +
          '<span class="lc-text"><span class="lc-label"></span>' +
          '<span class="lc-note"></span><span class="lc-sr"></span></span>';
        list.appendChild(li);
      }
      li.dataset.state = s.state;
      li.classList.toggle('lc-simulated', !!opts.simulated);
      li.querySelector('.lc-dot').textContent = ICON[s.state] || '';
      li.querySelector('.lc-label').textContent = s.label;
      li.querySelector('.lc-note').textContent = s.note || '';
      li.querySelector('.lc-sr').textContent = ' (' + SR[s.state] + ')';
    });
  }
  root.MMLifecycle = { render: render };
})(window);
