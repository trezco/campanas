// Trezco Campañas · service worker: la app abre sin red con la última versión vista; los datos se refrescan cuando hay conexión.
const V='trezco-v13';
const SHELL=['./','./index.html','./data.json','./live.json','./leads.json','./bitacora.json','./vigia.json','./manifest.webmanifest','./icons/icon-192.png','./icons/icon-512.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(u.origin!==location.origin)return;
  if(u.pathname.endsWith('.json')||u.pathname.endsWith('index.html')||u.pathname.endsWith('/')){
    const req=e.request.mode==='navigate'?e.request:new Request(e.request,{cache:'no-store'});e.respondWith(fetch(req).then(r=>{if(r.ok){const cp=r.clone();caches.open(V).then(c=>c.put(e.request,cp))}return r}).catch(()=>caches.match(e.request,{ignoreSearch:true}).then(c=>c||(e.request.mode==='navigate'?caches.match('./index.html'):Response.error()))));return}
  e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request).then(res=>{const cp=res.clone();caches.open(V).then(c=>c.put(e.request,cp));return res})))});
