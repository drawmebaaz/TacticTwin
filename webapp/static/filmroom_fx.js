
(() => {
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduced || window.matchMedia('(pointer: coarse)').matches) return;
  const bindDepth = (el, intensity = 16) => {
    if (!el) return;
    const reset = () => {
      el.style.setProperty('--px', '0px');
      el.style.setProperty('--py', '0px');
      el.style.setProperty('--rx', '0');
      el.style.setProperty('--ry', '0');
    };
    let pending = null;
    let frameHandle = 0;
    const paint = () => {
      frameHandle = 0;
      if (!pending || !el.isConnected) return;
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height) return;
      const mx = (pending[0] - r.left) / r.width - 0.5;
      const my = (pending[1] - r.top) / r.height - 0.5;
      el.style.setProperty('--px', `${(-mx * intensity).toFixed(2)}px`);
      el.style.setProperty('--py', `${(-my * intensity).toFixed(2)}px`);
      el.style.setProperty('--rx', `${(mx * 5).toFixed(2)}`);
      el.style.setProperty('--ry', `${(-my * 5).toFixed(2)}`);
    };
    el.addEventListener('pointermove', (e) => {
      pending = [e.clientX, e.clientY];
      if (!frameHandle) frameHandle = requestAnimationFrame(paint);
    }, {passive:true});
    el.addEventListener('pointerleave', () => {
      if (frameHandle) cancelAnimationFrame(frameHandle);
      frameHandle = 0;
      pending = null;
      reset();
    }, {passive:true});
    reset();
  };
  const hero = document.querySelector('.cinema-hero');
  bindDepth(hero, 22);
  document.querySelectorAll('.reel-tile').forEach(el => bindDepth(el, 16));
  bindDepth(document.querySelector('.moment-visual'), 10);
  document.querySelectorAll('.page-intro').forEach(el => bindDepth(el, 10));
  const onScroll = () => {
    const y = window.scrollY || window.pageYOffset || 0;
    if (hero) hero.style.setProperty('--scroll-shift', `${(y * -0.08).toFixed(2)}px`);
    document.querySelectorAll('.page-intro').forEach((el, idx) => {
      const rect = el.getBoundingClientRect();
      const shift = Math.max(-18, Math.min(18, (window.innerHeight - rect.top) * -0.02));
      el.style.setProperty('--scroll-shift', `${shift.toFixed(2)}px`);
    });
  };
  let ticking = false;
  window.addEventListener('scroll', () => {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => { onScroll(); ticking = false; });
  }, {passive:true});
  onScroll();
})();

/* Progressive, unobtrusive reveal: disabled when reduced motion is requested. */
(() => {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const groups = document.querySelectorAll('#page-home .showcase-reels, #page-home .moment-feature');
  if (!('IntersectionObserver' in window)) return;
  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) { entry.target.classList.add('is-visible'); observer.unobserve(entry.target); }
    });
  }, { threshold:0.07, rootMargin:'0px 0px 120px 0px' });
  groups.forEach(group => { group.classList.add('reveal-ready'); observer.observe(group); });
})();
