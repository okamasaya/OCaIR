const key='digloq-spot-01-v1'
const local=path=>new URL(path,self.registration.scope).href
const assets=['index.html','manifest.webmanifest','spot.png','small.png'].map(local)
self.addEventListener('install',e=>e.waitUntil(caches.open(key).then(c=>c.addAll(assets))))
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()))
self.addEventListener('fetch',e=>{
 const url=e.request.url===local('./')?assets[0]:e.request.url
 if(e.request.method==='GET'&&assets.includes(url))
  e.respondWith(caches.open(key).then(c=>c.match(url)).then(r=>r||fetch(e.request)))
})
