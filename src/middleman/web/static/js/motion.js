(() => {
  const preference = window.matchMedia('(prefers-reduced-motion: reduce)');
  if (!preference.matches) return;
  for (const image of document.querySelectorAll('img[data-still]')) {
    image.src = image.dataset.still || image.src.replace(/\.webp$/, '.png');
  }
})();
