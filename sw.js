// Guarda o guia no celular: abre na hora, mesmo sem internet, e busca a versão nova por trás.
const CACHE = 'mandarim';
const ARQUIVOS = ['./', 'manifest.webmanifest', 'icones/192.png', 'icones/512.png', 'icones/512-mascara.png'];

self.addEventListener('install', e => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ARQUIVOS.map(a => new Request(a, {cache: 'no-cache'})))));
});
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  const chave = e.request.mode === 'navigate' ? './' : e.request;
  const nova = caches.open(CACHE).then(async c => {
    const r = await fetch(new Request(e.request.mode === 'navigate' ? './' : e.request.url, {cache: 'no-cache'}));
    if (r.ok) {
      const velha = await c.match(chave);
      const marca = x => x.headers.get('etag') || x.headers.get('last-modified');
      await c.put(chave, r.clone());
      if (chave === './' && velha && marca(velha) !== marca(r))
        for (const j of await self.clients.matchAll({includeUncontrolled: true})) j.postMessage('versao-nova');
    }
    return r;
  });
  e.waitUntil(nova.catch(() => {}));
  e.respondWith(caches.match(chave).then(r => r || nova));
});
