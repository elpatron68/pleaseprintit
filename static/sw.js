// Service-Worker für Push-Nachrichten: zeigt die Meldung an, ein Tipp öffnet den Auftrag.
self.addEventListener('push', (event) => {
  let d = {};
  try { d = event.data.json(); } catch { /* leere oder unlesbare Nachricht */ }
  event.waitUntil(self.registration.showNotification(d.title || 'PleasePrintit', {
    body: d.body || '',
    icon: '/static/icon-192.png',
    data: { url: d.url || '/' },
  }));
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const url = new URL(event.notification.data.url, self.location.origin);
  const target = url.origin === self.location.origin ? url.href : self.location.origin + '/';   // nie auf fremde Seiten
  event.waitUntil(clients.matchAll({ type: 'window', includeUncontrolled: true }).then((list) => {
    for (const c of list) if (c.url === target && 'focus' in c) return c.focus();
    return clients.openWindow(target);
  }));
});
