// Guarda o guia no celular: abre na hora, mesmo sem internet. Quem procura a versão nova é a página, por versao.json.
const CACHE = 'mandarim-2';
const ARQUIVOS = ['./', 'manifest.webmanifest', 'icones/192.png', 'icones/512.png', 'icones/512-mascara.png'];

self.addEventListener('install', e => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ARQUIVOS.map(a => new Request(a, {cache: 'no-cache'})))));
});
self.addEventListener('activate', e => e.waitUntil((async () => {
  await self.clients.claim();
  // Até a versão 2.6 a página não sabia se atualizar: quem ainda está nela é recarregado uma vez.
  if (!await caches.delete('mandarim')) return;
  for (const j of await self.clients.matchAll({type: 'window'})) j.navigate(j.url).catch(() => {});
})()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  const navega = e.request.mode === 'navigate';
  if (!navega && (u.searchParams.has('v') || u.pathname.endsWith('/versao.json'))) return; // sempre da internet
  const chave = navega ? './' : e.request;
  e.respondWith(caches.open(CACHE).then(async c => {
    const guardada = await c.match(chave);
    if (guardada) return guardada;
    const r = await fetch(navega ? './' : e.request);
    if (r.ok) e.waitUntil(c.put(chave, r.clone()));
    return r;
  }));
});
