// Löschen erst nach 1,5 s Gedrückthalten (Maus, Finger, Leertaste, Enter). Loslassen bricht ab.
document.querySelectorAll('button[data-hold]').forEach(function (button) {
  let timer, byKey = false;
  function start() {
    if (timer) return;
    button.classList.add('holding');
    timer = setTimeout(function () { stop(); button.form.requestSubmit(); }, 1500);
  }
  function stop() { clearTimeout(timer); timer = null; button.classList.remove('holding'); }
  button.addEventListener('pointerdown', function (e) { if (e.button === 0) start(); });
  ['pointerup', 'pointerleave', 'pointercancel', 'blur'].forEach(function (type) { button.addEventListener(type, stop); });
  button.addEventListener('keydown', function (e) {
    if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); byKey = true; if (!e.repeat) start(); }
  });
  button.addEventListener('keyup', function (e) { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); stop(); } });
  button.addEventListener('contextmenu', function (e) { e.preventDefault(); });   // langes Tippen am Handy
  button.addEventListener('click', function (e) {
    e.preventDefault();
    // Screenreader lösen nur "click" aus, ohne zu drücken: dann nachfragen statt nichts tun
    if (e.detail === 0 && !byKey && window.confirm(button.textContent.trim() + '?')) button.form.requestSubmit();
    byKey = false;
  });
});
