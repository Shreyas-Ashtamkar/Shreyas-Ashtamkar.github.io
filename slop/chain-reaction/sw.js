// Chain Reaction service worker: offline play + installable. Bump V to force a refresh of the shell.
const V = 'cr-v2';
const SHELL = ['./', 'index.html', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(V).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('cr-v') && k !== V).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  const u = new URL(r.url);
  const store = (req, res) => caches.open(V).then(c => c.put(req, res)).catch(() => {}); // e.g. 206 can't be cached
  if (u.origin === location.origin) {
    // Network first so new deploys show up immediately; fall back to cache when offline.
    e.respondWith(
      fetch(r).then(res => {
        if (res.ok && res.status === 200) e.waitUntil(store(r, res.clone()));
        return res;
      }).catch(() => caches.match(r).then(m =>
        m || (r.mode === 'navigate' ? caches.match('index.html') : null) || Response.error()))
    );
  } else if (u.hostname === 'unpkg.com') {
    // PeerJS from the CDN: serve the cached copy, refresh it in the background.
    e.respondWith(
      caches.open(V).then(c => c.match(r).then(m => {
        const f = fetch(r).then(res => {
          if (res.ok || res.type === 'opaque') e.waitUntil(store(r, res.clone()));
          return res;
        }).catch(() => m || Response.error());
        if (m) e.waitUntil(f.catch(() => {}));
        return m || f;
      }))
    );
  }
});
