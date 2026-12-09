// Web Push: Service Worker registrieren, Abo ein-/ausschalten und am Server aktuell halten (siehe webpush.py).
// Die Karte #webpush (templates/_webpush.html) gibt es nur angemeldet und mit https-Adresse.
const box = document.querySelector('[data-webpush]');
const csrf = document.querySelector('meta[name=csrf]')?.content || '';
const supported = 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window;
const ios = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.userAgent.includes('Macintosh') && navigator.maxTouchPoints > 1);
const standalone = window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;

const post = (url, body) => fetch(url, {
  method: 'POST', credentials: 'same-origin', body: JSON.stringify(body),
  headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf },
});

// VAPID-Schlüssel (base64url) als Bytes für applicationServerKey
const keyBytes = (s) => {
  const b = atob(s.replace(/-/g, '+').replace(/_/g, '/') + '='.repeat((4 - (s.length % 4)) % 4));
  return Uint8Array.from(b, (c) => c.charCodeAt(0));
};

const sameKey = (sub, key) => {
  const k = sub.options?.applicationServerKey;
  if (!k) return true;   // ältere Browser verraten ihn nicht
  const a = new Uint8Array(k), b = keyBytes(key);
  return a.length === b.length && a.every((v, i) => v === b[i]);
};

async function subscribe(reg, key) {
  const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(key) });
  const r = await post('/me/webpush', sub.toJSON());
  if (!r.ok) throw new Error('save');
  return sub;
}

async function setup() {
  if (!supported) {
    if (box) show(ios && !standalone ? 'ios' : 'unsupported');
    return;
  }
  const reg = await navigator.serviceWorker.register('/sw.js', { scope: '/' });
  if (!box) return;
  const key = box.dataset.key;
  let sub = await reg.pushManager.getSubscription();

  // Stiller Abgleich: Abo da, aber Schlüssel gewechselt oder dem Server unbekannt → neu anmelden
  if (sub && Notification.permission === 'granted') {
    try {
      if (!sameKey(sub, key)) { await sub.unsubscribe(); sub = await subscribe(reg, key); }
      else await post('/me/webpush', sub.toJSON());
    } catch { sub = null; }
  }

  const render = () => {
    const denied = Notification.permission === 'denied';
    show(denied ? 'denied' : sub ? 'on' : null);
    button('on').hidden = denied || !!sub;
    button('test').hidden = !sub;
    button('off').hidden = !sub;
  };

  button('on').addEventListener('click', async () => {
    try {
      if (await Notification.requestPermission() !== 'granted') return render();
      sub = await subscribe(reg, key);
      location.reload();   // Geräteliste neu laden
    } catch { show('error'); }
  });
  button('test').addEventListener('click', async () => {
    const r = await post('/me/webpush/test', {}).catch(() => null);
    if (!r || !r.ok) show('error');
  });
  button('off').addEventListener('click', async () => {
    try {
      await post('/me/webpush/delete', { endpoint: sub.endpoint });
      await sub.unsubscribe();
      sub = null;
      location.reload();
    } catch { show('error'); }
  });
  render();
}

function button(name) { return box.querySelector(`[data-push="${name}"]`); }

function show(state) {
  box.querySelectorAll('[data-state]').forEach((el) => { el.hidden = el.dataset.state !== state; });
}

setup().catch(() => box && show('error'));
