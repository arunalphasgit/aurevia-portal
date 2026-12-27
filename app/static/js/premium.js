(() => {
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches, fine = matchMedia('(pointer: fine)').matches;
  if (!still && fine) {
    const move = (sel, fn) => document.querySelectorAll(sel).forEach(el => {
      el.addEventListener('pointermove', e => { const r = el.getBoundingClientRect(); el.style.transform = fn((e.clientX - r.left) / r.width - .5, (e.clientY - r.top) / r.height - .5); });
      el.addEventListener('pointerleave', () => el.style.transform = '');
    });
    move('.av-card.hover-lift, .feature, .av-hero-visual', (x, y) => `perspective(900px) rotateX(${-y * 7}deg) rotateY(${x * 7}deg)`);
    move('.btn-lg, .btn-grad', (x, y) => `translate(${x * 10}px, ${y * 8}px)`);
    const hero = document.querySelector('.av-home-hero');
    if (hero) { const c = document.createElement('canvas'); c.id = 'spark'; hero.prepend(c); c.style.position = 'absolute';
      const g = c.getContext('2d'), w = c.width = hero.offsetWidth, h = c.height = hero.offsetHeight; c.style.width = '100%'; c.style.height = '100%';
      const p = Array.from({length: 45}, () => [Math.random() * w, Math.random() * h, Math.random() * 2 + 1]);
      (function draw() { g.clearRect(0, 0, w, h); g.fillStyle = '#fff'; p.forEach(d => { d[1] = (d[1] - d[2] * .15 + h) % h; g.beginPath(); g.arc(d[0], d[1], d[2], 0, 7); g.fill(); }); requestAnimationFrame(draw); })();
    }
  }
  const dlg = document.createElement('dialog'); dlg.id = 'cmd';
  const input = Object.assign(document.createElement('input'), {className: 'form-control mb-2', placeholder: 'Search pages'}), list = document.createElement('div');
  const links = new Map();
  document.querySelectorAll('.av-nav a.nav-link, .sidebar a.item, .av-nav a.dropdown-item').forEach(a => links.set(a.href, a.textContent.trim()));
  const show = () => { list.replaceChildren(...[...links].filter(([, t]) => t.toLowerCase().includes(input.value.toLowerCase())).map(([href, t]) => Object.assign(document.createElement('a'), {href, textContent: t}))); };
  const open = () => { input.value = ''; show(); dlg.open || dlg.showModal(); };
  input.oninput = show; dlg.onclick = e => e.target === dlg && dlg.close();
  dlg.append(input, list);
  const btn = Object.assign(document.createElement('button'), {id: 'cmdBtn', className: 'icon-btn', title: 'Search pages (Ctrl+K)', onclick: open});
  btn.innerHTML = '<i class="bi bi-search"></i>';
  document.body.append(dlg, btn);
  addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); open(); } });
})();
