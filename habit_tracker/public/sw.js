// Service worker: precache the app shell so the installed PWA works offline.
// /api/* is never cached — api.js falls back to on-device storage when the
// local server isn't reachable (i.e. on the phone).
'use strict';

const CACHE = 'habits-v2';
const SHELL = [
  '/',
  '/index.html',
  '/get.html',
  '/manifest.webmanifest',
  '/css/themes.css',
  '/css/app.css',
  '/js/presets.js',
  '/js/api.js',
  '/js/charts.js',
  '/js/engage.js',
  '/js/views.js',
  '/js/app.js',
  '/icons/icon.svg',
  '/icons/icon-192.png',
  '/icons/icon-512.png',
];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  if (url.pathname.startsWith('/api/')) return; // network-only

  // Stale-while-revalidate: serve cache instantly, refresh in the background.
  e.respondWith(
    caches.match(e.request).then(cached => {
      const fresh = fetch(e.request)
        .then(res => {
          if (res.ok) caches.open(CACHE).then(c => c.put(e.request, res.clone()));
          return res;
        })
        .catch(() => cached);
      return cached || fresh;
    })
  );
});
