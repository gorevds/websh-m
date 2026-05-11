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
