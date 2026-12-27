/* LAKSHYA Service Worker — handles background Web Push notifications (100% free VAPID). */

self.addEventListener('push', (event) => {
  let payload = {
    title: 'LAKSHYA Focus Reminder',
    body: 'Open LAKSHYA to check your top-priority task.',
    url: '/tasks',
  };

  if (event.data) {
    try {
      const parsed = event.data.json();
      payload = { ...payload, ...parsed };
    } catch {
      payload.body = event.data.text();
    }
  }

  event.waitUntil(
    self.registration.showNotification(payload.title, {
      body: payload.body,
      icon: '/lakshya-logo.jpg',
      badge: '/lakshya-logo.jpg',
      data: { url: payload.url || '/tasks' },
    }),
  );
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const targetUrl = event.notification.data?.url || '/tasks';

  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((clientList) => {
      for (const client of clientList) {
        if ('focus' in client) {
          client.navigate(targetUrl);
          return client.focus();
        }
      }
      if (self.clients.openWindow) {
        return self.clients.openWindow(targetUrl);
      }
      return undefined;
    }),
  );
});
