(function () {
  const root = document.documentElement;
  const saved = localStorage.getItem('aurevia-theme');
  if (saved) root.setAttribute('data-bs-theme', saved);

  function hideLoader() { const l = document.getElementById('loader'); if (l) l.classList.add('done'); }
  window.addEventListener('load', () => setTimeout(hideLoader, 250));
  setTimeout(hideLoader, 2500);
  window.addEventListener('pageshow', e => { document.body.classList.remove('leaving'); if (e.persisted) hideLoader(); });

  document.addEventListener('DOMContentLoaded', () => {
    if (window.AOS) AOS.init({ duration: 700, once: true, offset: 40 });

    // theme toggle
    const tbtn = document.getElementById('themeBtn');
    const sync = () => { if (tbtn) tbtn.innerHTML = root.getAttribute('data-bs-theme') === 'dark' ? '<i class="bi bi-sun-fill"></i>' : '<i class="bi bi-moon-stars-fill"></i>'; };
    sync();
    if (tbtn) tbtn.addEventListener('click', () => {
      const n = root.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-bs-theme', n); localStorage.setItem('aurevia-theme', n); sync();
      if (window.Chart) { Chart.defaults.color = n === 'dark' ? '#cbd5e1' : '#475569'; Object.values(Chart.instances).forEach(c => c.update()); }
    });

    // toasts
    document.querySelectorAll('.toast').forEach(t => new bootstrap.Toast(t, { delay: 4500 }).show());

    // counters
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (!e.isIntersecting) return; io.unobserve(e.target);
      const el = e.target, target = parseFloat(el.dataset.target), dec = (el.dataset.target.split('.')[1] || '').length, t0 = performance.now();
      (function step(t) { const p = Math.min((t - t0) / 1200, 1), v = target * (1 - Math.pow(1 - p, 3)); el.textContent = v.toFixed(dec); if (p < 1) requestAnimationFrame(step); })(t0);
    }), { threshold: .4 });
    document.querySelectorAll('.counter').forEach(c => io.observe(c));

    // ripple
    document.addEventListener('click', e => {
      const b = e.target.closest('.btn'); if (!b) return;
      const r = b.getBoundingClientRect(), s = Math.max(r.width, r.height), sp = document.createElement('span');
      sp.className = 'ripple'; sp.style.cssText = `width:${s}px;height:${s}px;left:${e.clientX - r.left - s / 2}px;top:${e.clientY - r.top - s / 2}px`;
      b.appendChild(sp); setTimeout(() => sp.remove(), 600);
    });

    // page transitions
    document.addEventListener('click', e => {
      const a = e.target.closest('a[href]');
      if (!a || a.target === '_blank' || a.hasAttribute('data-nt') || a.hasAttribute('data-bs-toggle') || e.ctrlKey || e.metaKey) return;
      const u = new URL(a.href, location.href);
      if (u.origin !== location.origin || (u.pathname === location.pathname && u.hash) || u.protocol.startsWith('javascript')) return;
      e.preventDefault(); document.body.classList.add('leaving'); setTimeout(() => location.href = a.href, 200);
    });

    // validation + shake
    document.querySelectorAll('form.needs-validation').forEach(f => f.addEventListener('submit', e => {
      if (!f.checkValidity()) {
        e.preventDefault(); e.stopPropagation();
        f.querySelectorAll(':invalid').forEach(i => { i.classList.add('shake'); setTimeout(() => i.classList.remove('shake'), 450); });
        const first = f.querySelector(':invalid'); if (first) first.focus({ preventScroll: false });
      } else {
        const b = f.querySelector('button[type=submit]:not([data-keep])');
        if (b && !f.hasAttribute('data-confirm')) setTimeout(() => { b.disabled = true; b.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Please wait...'; }, 10);
      }
      f.classList.add('was-validated');
    }));
    document.querySelectorAll('.is-invalid').forEach(i => { i.classList.add('shake'); i.addEventListener('input', () => i.classList.remove('is-invalid')); });

    // password toggle
    document.querySelectorAll('.pw-toggle').forEach(b => b.addEventListener('click', () => {
      const i = b.parentElement.querySelector('input'); i.type = i.type === 'password' ? 'text' : 'password';
      b.innerHTML = i.type === 'password' ? '<i class="bi bi-eye"></i>' : '<i class="bi bi-eye-slash"></i>';
    }));

    // confirm modal for destructive forms
    const modalEl = document.getElementById('confirmModal');
    if (modalEl) {
      const modal = new bootstrap.Modal(modalEl); let pending = null;
      document.querySelectorAll('form[data-confirm]').forEach(f => f.addEventListener('submit', e => {
        if (f.dataset.ok) return; e.preventDefault(); pending = f;
        document.getElementById('confirmText').textContent = f.dataset.confirm; modal.show();
      }));
      document.getElementById('confirmYes').addEventListener('click', () => { if (pending) { pending.dataset.ok = 1; pending.submit(); } });
    }

    // photo preview
    document.querySelectorAll('input[type=file][data-preview]').forEach(inp => inp.addEventListener('change', () => {
      const f = inp.files[0], img = document.getElementById(inp.dataset.preview);
      if (f && img) { img.src = URL.createObjectURL(f); img.style.display = 'inline-block'; const p = document.getElementById(inp.dataset.preview + 'Ph'); if (p) p.style.display = 'none'; }
    }));

    // role tabs on login
    document.querySelectorAll('.role-tabs button').forEach(b => b.addEventListener('click', () => {
      document.querySelectorAll('.role-tabs button').forEach(x => x.classList.remove('active')); b.classList.add('active');
      document.getElementById('roleInput').value = b.dataset.role;
    }));

    // confetti for thank-you
    if (document.querySelector('.thanks')) {
      const cols = ['#2563EB', '#7C3AED', '#16A34A', '#F59E0B'];
      for (let i = 0; i < 60; i++) { const c = document.createElement('i'); c.className = 'confetti'; c.style.cssText = `left:${Math.random() * 100}vw;background:${cols[i % 4]};animation-duration:${2 + Math.random() * 2.5}s;animation-delay:${Math.random()}s`; document.body.appendChild(c); setTimeout(() => c.remove(), 5500); }
    }
  });

  // Chart helpers
  window.avChart = function (id, cfg) {
    const el = document.getElementById(id); if (!el || !window.Chart) return;
    Chart.defaults.font.family = "'Plus Jakarta Sans',sans-serif";
    Chart.defaults.color = root.getAttribute('data-bs-theme') === 'dark' ? '#cbd5e1' : '#475569';
    cfg.options = Object.assign({ responsive: true, maintainAspectRatio: false, animation: { duration: 1200, easing: 'easeOutQuart' } }, cfg.options || {});
    return new Chart(el, cfg);
  };
  window.AV_COLORS = ['#2563EB', '#7C3AED', '#14213D', '#16A34A', '#F59E0B', '#0EA5E9', '#EC4899'];
})();
