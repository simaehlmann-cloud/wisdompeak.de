// Menü (Hamburger) und Filter/Screenshot-Blättern für alle Seiten
{
  const b = document.getElementById('menu'), h = b && b.closest('header');
  if (b) {
    const set = o => { h.classList.toggle('open', o); b.setAttribute('aria-expanded', o); b.setAttribute('aria-label', o ? 'Menü schließen' : 'Menü öffnen'); };
    b.addEventListener('click', () => set(!h.classList.contains('open')));
    document.getElementById('nav').addEventListener('click', e => { if (e.target.closest('a')) set(false); });
    addEventListener('keydown', e => { if (e.key === 'Escape') set(false); });
  }

  const cats = document.getElementById('cats'), list = document.getElementById('list');
  if (cats && list) {
    cats.addEventListener('click', e => {
      const btn = e.target.closest('button'); if (!btn) return;
      for (const x of cats.children) x.setAttribute('aria-pressed', x === btn);
      for (const c of list.children) c.hidden = btn.dataset.k !== 'alle' && !c.dataset.cat.split(' ').includes(btn.dataset.k);
    });
  }

  // Auswahl Normal/Schulversion: nur eine offen, schließen bei Klick daneben oder Escape
  const picks = document.querySelectorAll('details.pick');
  picks.forEach(d => d.addEventListener('toggle', () => { if (d.open) picks.forEach(o => { if (o !== d) o.open = false; }); }));
  document.addEventListener('click', e => picks.forEach(d => { if (d.open && !d.contains(e.target)) d.open = false; }));
  addEventListener('keydown', e => { if (e.key === 'Escape') picks.forEach(d => d.open = false); });

  const shots = document.getElementById('shots');
  if (shots) {
    const go = d => shots.scrollBy({ left: d * shots.clientWidth * 0.8, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    document.querySelectorAll('.shotnav button').forEach(x => x.addEventListener('click', () => go(+x.dataset.d)));
    shots.addEventListener('keydown', e => { if (e.key === 'ArrowRight') go(1); if (e.key === 'ArrowLeft') go(-1); });
  }
}
