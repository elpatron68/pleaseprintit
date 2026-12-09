// Service Worker: zeigt Push-Nachrichten an (siehe webpush.py) und öffnet beim Tippen den Auftrag.
// Kein fetch-Handler und kein Offline-Cache – die Seiten laden wie ohne Service Worker.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (event) => event.waitUntil(self.clients.claim()));

self.addEventListener('push', (event) => {
  let data = {};
  try { data = event.data ? event.data.json() : {}; } catch { /* unlesbar: neutrale Meldung */ }
  const options = { body: data.body || '', icon: '/static/icon-192.png', badge: '/static/icon-192.png',
                    data: { url: data.url || '/' } };
  if (data.tag) { options.tag = data.tag; options.renotify = true; }   // neue Meldung zum selben Auftrag ersetzt die alte
  event.waitUntil(self.registration.showNotification(data.title || 'PleasePrintit', options));
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  let url = new URL(event.notification.data?.url || '/', self.location.origin);
  if (url.origin !== self.location.origin) url = new URL('/', self.location.origin);   // nur eigene Seiten öffnen
  event.waitUntil((async () => {
    const tabs = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    const tab = tabs.find((c) => c.url === url.href) || tabs.find((c) => new URL(c.url).origin === url.origin);
    if (tab) {
      await tab.focus();
      if (tab.url !== url.href && 'navigate' in tab) return tab.navigate(url.href);
      return tab;
    }
    return self.clients.openWindow(url.href);
  })());
});
