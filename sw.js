// Offline support: network-first for the page, cache-first for audio. Everything seen once is available offline.
const CACHE = 'hekayet-kora-v7';
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', 'index.html', 'manifest.webmanifest', 'icon.svg'])).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('message', async e => {
  if (e.data !== 'cache-audio') return;
  try {
    const c = await caches.open(CACHE);
    const m = await (await fetch('audio/manifest.json', { cache: 'no-store' })).json();
    for (const f of new Set(Object.values(m))) { try { if (!(await c.match('audio/' + f))) await c.add('audio/' + f); } catch (_) {} }
  } catch (_) {}
});

// Media players ask for byte ranges ("Range: bytes=…"). Answer with exactly that slice (206),
// otherwise the player gets the whole file again near the end and you hear a glitch.
async function audioResponse(req) {
  let res = await caches.match(req.url);
  if (!res) {
    res = await fetch(req.url, { cache: 'no-store' });  // whole file, no Range
    if (res.ok) { const c = await caches.open(CACHE); await c.put(req.url, res.clone()); }
  }
  const range = req.headers.get('range');
  if (!range || !res.ok) return res;
  const buf = await res.arrayBuffer();
  const size = buf.byteLength;
  const m = /bytes=(\d*)-(\d*)/.exec(range) || [];
  let start, end;
  if (!m[1] && m[2]) { start = Math.max(0, size - parseInt(m[2], 10)); end = size - 1; }   // "bytes=-500"
  else { start = m[1] ? parseInt(m[1], 10) : 0; end = m[2] ? Math.min(parseInt(m[2], 10), size - 1) : size - 1; }
  if (start >= size) return new Response(null, { status: 416, headers: { 'Content-Range': `bytes */${size}` } });
  const body = buf.slice(start, end + 1);
  return new Response(body, { status: 206, headers: {
    'Content-Type': res.headers.get('Content-Type') || 'audio/mpeg',
    'Content-Range': `bytes ${start}-${end}/${size}`,
    'Content-Length': String(body.byteLength),
    'Accept-Ranges': 'bytes'
  } });
}

self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET' || new URL(r.url).origin !== location.origin) return;
  // audio clips: cache-first with proper byte ranges; the manifest must stay fresh
  if (/\/audio\//.test(r.url) && !/manifest\.json/.test(r.url)) {
    e.respondWith(audioResponse(r).catch(() => fetch(r)));
    return;
  }
  e.respondWith(fetch(r, { cache: 'no-store' }).then(res => {
    if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(r, copy)); }
    return res;
  }).catch(() => caches.match(r)));
});
