// websh-m service worker.
const SW_VERSION = 'websh-m-v1';
const APP_SHELL = [
  '/',
  '/index.html',
  '/websh.js',
  '/assets/manifest.webmanifest',
  '/assets/websh-logo-green.svg',
  '/assets/mobile.css',
  '/assets/mobile-quickreply.js',
  '/assets/push-subscription.js',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(SW_VERSION).then((c) => c.addAll(APP_SHELL))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => k !== SW_VERSION).map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
  );
});

// App-shell caching: serve known static assets from cache when offline.
// For /api/* and /sse/* requests, always pass through (no caching).
self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);
  if (url.pathname.startsWith('/api/')) return;  // pass through
  if (url.pathname.startsWith('/sse/')) return;  // sse stream too
  event.respondWith(
    caches.match(event.request).then((hit) => hit || fetch(event.request))
  );
});

self.addEventListener('push', (event) => {
  let payload = {};
  try { if (event.data) payload = event.data.json(); } catch (_) {}

  const title = payload.type === 'stop' ? 'Agent finished' : 'websh-m';
  const body = payload.type === 'stop'
    ? `Session ${payload.session_id || ''} just finished.`
    : (payload.message || '');

  event.waitUntil(
    self.registration.showNotification(title, {
      body,
      icon: '/assets/websh-logo-green.svg',
      badge: '/assets/websh-logo-green.svg',
      tag: 'websh-m-' + (payload.session_id || 'unknown'),
      renotify: true,
      data: payload,
      actions: [
        { action: 'open', title: 'Open' },
        { action: 'acknowledge', title: 'Acknowledge' },
      ],
    })
  );
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const action = event.action;
  const data = event.notification.data || {};
  const sessionId = data.session_id;

  if (action === 'acknowledge') {
    // Dismiss only. No window opens.
    return;
  }

  const targetUrl = sessionId ? `/?session=${encodeURIComponent(sessionId)}` : '/';
  event.waitUntil((async () => {
    const wins = await self.clients.matchAll({
      type: 'window', includeUncontrolled: true,
    });
    for (const w of wins) {
      if (sessionId) {
        w.postMessage({ type: 'focus-session', session_id: sessionId });
      }
      return w.focus();
    }
    return self.clients.openWindow(targetUrl);
  })());
});
