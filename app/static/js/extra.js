(() => {
  const themes = [['#4968FF','#7657F6',0],['#10172A','#0891b2',-40],['#7657F6','#f4636f',60],['#0f766e','#16a34a',-95],['#7b3f6e','#e8926f',90],['#10172A','#4338ca',15]];
  const apply = i => {
    const [a, b] = themes[i] || themes[0], r = document.documentElement.style;
    r.setProperty('--primary', a); r.setProperty('--hue', (themes[i] || themes[0])[2] + 'deg'); r.setProperty('--violet', b);
    r.setProperty('--grad', `linear-gradient(135deg,${a},${b})`);
    try { localStorage.setItem('theme-grad', i); } catch (e) {}
  };
  let saved = 0; try { saved = +localStorage.getItem('theme-grad') || 0; } catch (e) {}
  const box = document.createElement('div'); box.className = 'themes';
  themes.forEach(([a, b], i) => {
    const btn = document.createElement('button'); btn.title = ['Aurora','Ocean','Sunset','Emerald','Rose Gold','Midnight'][i];
    btn.style.background = `linear-gradient(135deg,${a},${b})`; btn.onclick = () => apply(i); box.append(btn);
  });
  const bar = document.createElement('div'); bar.id = 'progress'; document.body.append(box, bar); apply(saved);
  addEventListener('scroll', () => bar.style.width = 100 * scrollY / Math.max(1, document.body.scrollHeight - innerHeight) + '%');
  document.querySelectorAll('[data-search]').forEach(s => s.oninput = () => document.querySelectorAll('.item-col')
    .forEach(c => c.hidden = !c.textContent.toLowerCase().includes(s.value.toLowerCase())));
  document.querySelectorAll('[data-confirm]').forEach(f => f.addEventListener('submit', e => { if (!confirm('Delete this item?')) e.preventDefault(); }));
  document.querySelectorAll('[data-preview]').forEach(i => i.onchange = () => i.files[0] && (document.getElementById('preview').src = URL.createObjectURL(i.files[0])));
})();
(() => {
  const els = document.querySelectorAll('.main .row > [class*=col], .glass-card');
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver(list => list.forEach(x => { if (x.isIntersecting) { x.target.classList.add('in'); io.unobserve(x.target); } }));
    els.forEach(el => { if (!el.closest('[data-aos]') && !el.classList.contains('rise')) { el.classList.add('reveal'); io.observe(el); } });
  }
  const nav = document.querySelector('.av-nav');
  if (nav) addEventListener('scroll', () => nav.classList.toggle('scrolled', scrollY > 10));
})();
