(() => {
  const links = Array.from(document.querySelectorAll('.site-nav a[href^="#"]'));
  if (!('IntersectionObserver' in window)) return;

  const linkById = new Map(
    links.map((link) => [decodeURIComponent(link.hash.slice(1)), link])
  );
  const observer = new IntersectionObserver(
    (entries) => {
      const visible = entries
        .filter((entry) => entry.isIntersecting)
        .sort((first, second) => second.intersectionRatio - first.intersectionRatio)[0];
      if (!visible) return;
      for (const link of links) link.removeAttribute('aria-current');
      linkById.get(visible.target.id)?.setAttribute('aria-current', 'location');
    },
    { rootMargin: '-18% 0px -58% 0px', threshold: [0, 0.2, 0.5, 0.8] }
  );

  for (const id of linkById.keys()) {
    const section = document.getElementById(id);
    if (section) observer.observe(section);
  }
})();
