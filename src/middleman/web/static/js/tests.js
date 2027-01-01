(() => {
  const buttons = Array.from(document.querySelectorAll('.filter-btn'));
  if (!buttons.length) return;

  const items = Array.from(document.querySelectorAll('[data-status]'));

  function matches(status, filter) {
    if (filter === 'all') return true;
    if (filter === 'partial') return status === 'partial' || status === 'pending' || status === 'skipped';
    return status === filter;
  }

  for (const button of buttons) {
    button.addEventListener('click', () => {
      const filter = button.dataset.filter || 'all';
      for (const other of buttons) {
        const active = other === button;
        other.classList.toggle('is-active', active);
        other.setAttribute('aria-pressed', String(active));
      }
      for (const item of items) {
        const status = (item.dataset.status || '').toLowerCase();
        item.classList.toggle('is-hidden', !matches(status, filter));
      }
    });
  }
})();
