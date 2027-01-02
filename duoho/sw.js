/* Кор бе интернет: аввал интернет (ҳамеша нав), агар набошад ё суст бошад — нусхаи захирашуда. Садо захира намешавад. */
const C='duoho-v337';
const D='duoho-data';/* матни дарсҳо ва шрифтҳо: бо версияи нав пок намешавад */
const SHELL=['./','index.html','app.js','manifest.json','icon.png','icon-192.png','duas.json','fazl.json','dz.json','fa.js','duas.fa.json','fazl.fa.json'];
const SLOW=7000;
self.addEventListener('install',e=>{e.waitUntil(caches.open(D).then(c=>Promise.all(SHELL.map(u=>fetch(u,{cache:'no-cache'}).then(r=>{if(!r.ok||r.headers.get('X-Duoho-Bundle'))throw 0;return c.put(new URL(u,location.href).href,r)})))).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('duoho-')&&k!==D).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;const u=new URL(e.request.url);
  if(u.origin===location.origin){
    if(!u.href.startsWith(self.registration.scope)||/\.(m4a|mp3|ogg|apk)$/.test(u.pathname)||/\/(sw\.js|app\.json)$/.test(u.pathname)||u.searchParams.has('u'))return;
    const key=u.origin+u.pathname,old=()=>caches.open(D).then(c=>c.match(key));
    const net=fetch(e.request,{cache:'no-cache'}).then(async r=>{if(r.headers.get('X-Duoho-Bundle'))return(await old())||r;if(r.status===200){const cp=r.clone();await caches.open(D).then(c=>c.put(key,cp)).catch(()=>{})}return r});
    e.waitUntil(net.catch(()=>{}));
    e.respondWith(Promise.race([net,new Promise((_,x)=>setTimeout(()=>x(1),SLOW))]).catch(async()=>(await old())||net))}
  else if(/^fonts\.(googleapis|gstatic)\.com$/.test(u.host)){e.respondWith(caches.open(D).then(c=>c.match(e.request.url).then(m=>m||fetch(e.request).then(r=>{if(r.ok||r.type==='opaque')c.put(e.request.url,r.clone());return r}))))}});
