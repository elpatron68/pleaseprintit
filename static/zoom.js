// Auftragsliste: Vorschaubild beim Überfahren mit der Maus groß und unbeschnitten zeigen.
// Nur bei echter Maus (hover), auf Touchgeräten bleibt die Liste wie sie ist.
if (matchMedia('(hover:hover) and (pointer:fine)').matches) {
  const box = document.createElement('div');
  box.className = 'thumb-zoom';
  box.hidden = true;
  const big = document.createElement('img');
  big.alt = '';
  box.append(big);
  document.body.append(box);

  const place = (img) => {
    const r = img.getBoundingClientRect();
    const w = box.offsetWidth, h = box.offsetHeight, gap = 12;
    let x = r.right + gap;
    if (x + w > innerWidth - gap) x = Math.max(gap, r.left - w - gap);
    const y = Math.min(Math.max(gap, r.top + r.height / 2 - h / 2), innerHeight - h - gap);
    box.style.left = x + 'px';
    box.style.top = Math.max(gap, y) + 'px';
  };

  for (const img of document.querySelectorAll('.orders .thumb img')) {
    img.addEventListener('mouseenter', () => {
      big.src = img.currentSrc || img.src;
      box.hidden = false;
      if (big.complete) place(img); else big.onload = () => place(img);
      place(img);
    });
    img.addEventListener('mouseleave', () => { box.hidden = true; });
  }
  addEventListener('scroll', () => { box.hidden = true; }, { passive: true });
}
