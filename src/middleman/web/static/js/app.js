for (const el of document.querySelectorAll('.pill')) {
  if (el.textContent.trim() === 'Start a secret') {
    el.addEventListener('click', () => { window.location.href = '/create'; });
  }
}
