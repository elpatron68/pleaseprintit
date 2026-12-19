// Schalter „Push auf diesem Gerät“ (Profil und Einstellungen): meldet das Gerät beim Server an oder ab.
(() => {
  const box = document.querySelector('[data-webpush]');
  if (!box) return;
  const T = JSON.parse(document.getElementById('i18n')?.textContent || '{}');
  const t = (k) => T[k] || k;
  const btn = box.querySelector('button');
  const note = box.querySelector('[data-note]');
  const csrf = document.querySelector('meta[name=csrf]')?.content || '';
  const post = (url, body) => fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf },
    body: JSON.stringify(body || {}) }).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); });
  const say = (text) => { note.textContent = text; };
  const show = (on) => { btn.textContent = t(on ? 'Push auf diesem Gerät ausschalten' : 'Push auf diesem Gerät einschalten'); btn.dataset.on = on ? '1' : ''; };

  if (!(window.isSecureContext && 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window)) {
    btn.hidden = true;
    say(t('Push geht nur über HTTPS und in einem Browser mit Push-Unterstützung. Auf dem iPhone: die App zuerst zum Home-Bildschirm hinzufügen (ab iOS 16.4).'));
    return;
  }

  const reg = navigator.serviceWorker.register('/sw.js');
  const current = async () => (await reg, await navigator.serviceWorker.ready).pushManager.getSubscription();
  const key = (b64) => Uint8Array.from(atob(b64.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0));

  current().then(async (sub) => {
    show(sub ? (await post('/push/check', { endpoint: sub.endpoint })).on : false);
    btn.hidden = false;
  }).catch(() => say(t('Das hat nicht geklappt. Bitte noch einmal versuchen.')));

  btn.addEventListener('click', async () => {
    btn.disabled = true;
    say('');
    try {
      const sub = await current();
      if (btn.dataset.on) {
        if (sub) { await post('/push/unsubscribe', { endpoint: sub.endpoint }); await sub.unsubscribe(); }
        show(false);
      } else {
        if (await Notification.requestPermission() !== 'granted') {
          say(t('Meldungen sind im Browser blockiert. Erlaube sie in den Einstellungen für diese Seite.'));
          return;
        }
        const { key: k } = await (await fetch('/push/key')).json();
        const fresh = sub || await (await navigator.serviceWorker.ready).pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: key(k) });
        await post('/push/subscribe', fresh.toJSON());
        show(true);
      }
    } catch {
      say(t('Das hat nicht geklappt. Bitte noch einmal versuchen.'));
    } finally {
      btn.disabled = false;
    }
  });
})();
