/* Навсозӣ, кор бе интернет ва пайвастагӣ бо барномаи Android (window.DuohoApp). Матнҳо дар Cache «duoho-data» меистанд. */
(()=>{
const APP=window.DuohoApp||null,FA=LANG==='fa';
const T=(tg,fa)=>FA?fa:tg,N=n=>FA?String(n).replace(/\d/g,d=>'۰۱۲۳۴۵۶۷۸۹'[d]):String(n);
const $=s=>document.querySelector(s);
const get=(k,d)=>{try{const v=localStorage.getItem(k);return v==null?d:JSON.parse(v)}catch(e){return d}};
const put=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}};
const BASE=new URL('./',location.href).href.split('#')[0].split('?')[0];
const INST=!!APP||matchMedia('(display-mode: standalone)').matches||navigator.standalone===true;
const HASC='caches' in window;
const TREE='https://api.github.com/repos/ussoma/Duohotj/git/trees/main:duoho?recursive=1';
const DIRS=['dars','dawa','fiqh','madkhal','lahfan'];
const toast=t=>{const d=document.createElement('div');d.className='toast';d.textContent=t;document.body.appendChild(d);setTimeout(()=>d.remove(),3200)};
let busy=false,latest=null;

/* ---- санҷиши версия ---- */
async function siteVer(){const r=await fetch('sw.js?t='+Date.now(),{cache:'no-store'});if(!r.ok)throw 0;const m=(await r.text()).match(/duoho-v(\d+)/);if(!m)throw 0;return+m[1]}
function paint(){const have=get('dq_ver',0),isNew=INST&&latest&&have&&latest>have;
  $('#updBtn')?.classList.toggle('new',!!isNew);
  const s=$('#updSub');if(s&&!busy){const at=get('dq_verAt',0);s.textContent=isNew?T('Маълумоти нав ҳаст — пахш кунед','معلومات نو هست — فشار دهید'):at?T('Навсозии охирин: ','آخرین به‌روزرسانی: ')+N(new Date(at).toLocaleDateString(FA?'en-GB':'ru-RU')):T('Маълумоти навро гиред','معلومات نو را بگیرید')}
  const b=$('#updBar');if(b)b.classList.toggle('hide',!isNew||busy)}
async function check(){if(navigator.onLine===false)return;try{latest=await siteVer();paint()}catch(e){}}

/* ---- рӯйхати файлҳо ---- */
const isText=p=>(/\.(html|json|js)$/.test(p)||/^(icon|icon-192|apple-touch-icon)\.png$/.test(p))&&p!=='sw.js'&&p!=='suggestions.json'&&p!=='app.json'&&!/^(app|namuna)\//.test(p);
async function listFiles(){
  try{const r=await fetch(TREE,{cache:'no-store'});if(r.ok){const j=await r.json();if(!j.truncated)return j.tree.filter(x=>x.type==='blob'&&isText(x.path)).map(x=>({p:x.path,h:x.sha}))}}catch(e){}
  const L=['index.html','app.js','fa.js','manifest.json','icon.png','icon-192.png','duas.json','duas.fa.json','fazl.json','fazl.fa.json','dz.json'].map(p=>({p}));
  for(const d of DIRS){const r=await fetch(d+'/index.json',{cache:'no-cache'});if(!r.ok)throw 0;const j=await r.json();L.push({p:d+'/index.json'});j.lessons.forEach(x=>{L.push({p:d+'/'+x.id+'.html'});if(x.fa)L.push({p:d+'/'+x.id+'.fa.html'})})}
  return L}
/* ҳамон ҳисоби git: «blob ДАРОЗӢ\0…» — то файли нимкора ё кӯҳна «нав» ҳисоб нашавад */
async function gitSha(buf){const h=new TextEncoder().encode('blob '+buf.byteLength+'\0'),a=new Uint8Array(h.length+buf.byteLength);a.set(h);a.set(new Uint8Array(buf),h.length);
  return[...new Uint8Array(await crypto.subtle.digest('SHA-1',a))].map(b=>b.toString(16).padStart(2,'0')).join('')}
const lessonsOf=l=>new Set(l.filter(f=>/^(dars|dawa|fiqh|madkhal|lahfan)\/[^/]+\.html$/.test(f)&&!f.endsWith('.fa.html')));

async function download(onP){
  const files=await listFiles(),c=await caches.open('duoho-data'),had=new Set((await c.keys()).map(r=>r.url)),sha=get('dq_sha',{}),first=!Object.keys(sha).length;
  const need=files.filter(f=>!f.h||sha[f.p]!==f.h||!had.has(BASE+f.p));let done=0,fail=0;const Q=need.slice();
  const one=async f=>{for(let k=0;k<3;k++){try{const r=await fetch(f.p+'?u='+Date.now(),{cache:'no-store'});if(!r.ok||r.headers.get('X-Duoho-Bundle'))throw 0;
      const buf=await r.arrayBuffer();await c.put(BASE+f.p,new Response(buf,{headers:{'Content-Type':r.headers.get('Content-Type')||'application/octet-stream'}}));
      if(f.p==='index.html')await c.put(BASE,new Response(buf,{headers:{'Content-Type':'text/html; charset=utf-8'}}));
      if(f.h&&await gitSha(buf)===f.h)sha[f.p]=f.h;else delete sha[f.p];return true}catch(e){await new Promise(z=>setTimeout(z,700*(k+1)))}}return false};
  await Promise.all(Array.from({length:6},async()=>{while(Q.length){const f=Q.shift();if(!await one(f))fail++;done++;onP&&onP(done,need.length)}}));
  put('dq_sha',sha);
  if(files[0]&&files[0].h){const keep=new Set(files.map(f=>BASE+f.p));keep.add(BASE);for(const u of had)if(/\/(dars|dawa|fiqh|madkhal|lahfan)\//.test(u)&&!keep.has(u))c.delete(u)}
  fonts();
  const old=new Set(get('dq_les',[])),now=lessonsOf(files.map(f=>f.p));put('dq_les',[...now]);
  return{n:need.length,fail,fresh:first||!old.size?0:[...now].filter(x=>!old.has(x)).length}}
/* шрифтҳои истифодашуда низ барои кор бе интернет */
async function fonts(){try{const c=await caches.open('duoho-data');const L=new Set(performance.getEntriesByType('resource').map(e=>e.name).filter(u=>/^https:\/\/fonts\.(googleapis|gstatic)\.com\//.test(u)));
  for(const u of L)if(!await c.match(u)){const r=await fetch(u);if(r.ok)await c.put(u,r)}}catch(e){}}

/* ---- тугмаи «Навсозӣ» ---- */
async function update(){
  if(busy)return;
  if(navigator.onLine===false)return toast(T('Интернет нест. Пайваст шуда, аз нав пахш кунед','انترنت نیست. وصل شوید و دوباره فشار دهید'));
  if(!HASC){location.reload();return}
  busy=true;document.documentElement.classList.add('upd-on');const s=$('#updSub'),bar=$('#updP'),say=t=>{if(s)s.textContent=t};bar&&(bar.style.width='0');$('#updBar')?.classList.add('hide');
  say(T('Санҷида мешавад…','بررسی می‌شود…'));toast(T('Навсозӣ оғоз шуд…','به‌روزرسانی آغاز شد…'));
  try{const v=await siteVer(),r=await download((a,b)=>{say(T('Гирифта мешавад: ','گرفته می‌شود: ')+N(a)+' / '+N(b));if(bar)bar.style.width=Math.round(a/b*100)+'%'});
    if(r.fail)throw 1;
    const was=get('dq_ver',0);put('dq_ver',v);put('dq_verAt',Date.now());latest=v;
    try{const g=await navigator.serviceWorker?.getRegistration();g&&await g.update()}catch(e){}
    const msg=r.fresh?T('Навсозӣ шуд ✓ Дарсҳои нав: ','به‌روز شد ✓ درس‌های نو: ')+N(r.fresh):r.n||v>was?T('Навсозӣ шуд ✓','به‌روز شد ✓'):T('Ҳамааш нав аст ✓','همه چیز تازه است ✓');
    const re=v>was||r.n>0;
    if(re){try{sessionStorage.setItem('dq_msg',msg)}catch(e){}location.reload()}else{done();toast(msg);await appVer(true)}
  }catch(e){done();toast(T('Навсозӣ нашуд. Интернетро санҷида, аз нав кӯшиш кунед','به‌روز نشد. انترنت را بررسی کنید و دوباره بکوشید'))}}
function done(){busy=false;document.documentElement.classList.remove('upd-on');paint()}

/* ---- версияи нави худи APK ---- */
async function appVer(show){if(!APP)return;try{const r=await fetch('app.json?t='+Date.now(),{cache:'no-store'});if(!r.ok)return;const j=await r.json();if(j.code<=APP.code())return;
  if(!show&&get('dq_apkSeen',0)===j.code)return;put('dq_apkSeen',j.code);
  openSheet(`<h2 style="margin-top:0">${T('Версияи нави барнома','نسخهٔ نو برنامه')} ${N(j.name)}</h2><p>${T('Файли навро гирифта, аз болои ҳамин барнома насб кунед. Дӯстдоштаҳо нигоҳ дошта мешаванд.','فایل نو را بگیرید و روی همین برنامه نصب کنید. دلخواه‌ها نگه داشته می‌شوند.')}</p><button class="btn" id="apkGet" style="width:100%">${T('Гирифтан','گرفتن')}</button>`);
  $('#apkGet').onclick=()=>APP.open(new URL(j.url,BASE).href)}catch(e){}}

/* ---- Android: баромад, садо, ранг, чоп, фиристодан ---- */
window.duohoBack=()=>{if(!$('#sheet').classList.contains('hide')){$('#shClose').click();return true}
  const v=document.querySelector('.view:not(.hide)');if(!v||v.id==='v-home')return false;
  const b=[...v.querySelectorAll('.bar .back')].find(x=>x.offsetParent);if(b){b.click();return true}
  if(v.id==='v-admin'){$('#admExit').click();return true}
  go('home');return true};
if(APP){
  document.documentElement.classList.add('in-app');
  if(!navigator.share)navigator.share=async d=>{APP.share(d.title||'',[d.text,d.url].filter(Boolean).join('\n'))};
  window.print=()=>APP.print();
  let cur=null,lastT=0;
  const info=()=>{const v=document.querySelector('.view:not(.hide)');const les=cur&&cur.closest('.lsn');
    return les?[les.querySelector('.lhead .n')?.textContent||'',les.querySelector('.lhead .c')?.firstChild?.textContent||'']:[($('#duaTitle')?.textContent&&v&&v.id==='v-dua')?$('#duaTitle').textContent:document.title,document.title]};
  let meta=['',''];
  const send=(st)=>{if(!cur)return;const d=isFinite(cur.duration)?cur.duration:0;APP.media(st,meta[0],meta[1],Math.round(cur.currentTime*1000),Math.round(d*1000))};
  document.addEventListener('play',e=>{const a=e.target;if(!(a instanceof HTMLMediaElement))return;if(cur&&cur!==a)cur.pause();cur=a;meta=info();send('play');
    if(a.dataset.app)return;a.dataset.app=1;
    a.addEventListener('pause',()=>{if(cur===a)send(a.isConnected&&!a.ended?'pause':'stop')});
    a.addEventListener('ended',()=>{if(cur===a)send('stop')});
    a.addEventListener('seeked',()=>{if(cur===a&&a.isConnected)send(a.paused?'pause':'play')});
    a.addEventListener('durationchange',()=>{if(cur===a&&!a.paused)send('play')});
    a.addEventListener('timeupdate',()=>{const n=Date.now();if(cur===a&&!a.paused&&n-lastT>10000){lastT=n;send('play')}})},true);
  window.duohoMedia=(cmd,ms)=>{if(!cur||!cur.isConnected)return;if(cmd==='play')cur.play().catch(()=>{});else if(cmd==='pause')cur.pause();else if(cmd==='seek')cur.currentTime=ms/1000;else if(cmd==='skip')cur.currentTime=Math.max(0,cur.currentTime+ms/1000)};
  const bg=()=>{const m=getComputedStyle(document.body).backgroundColor.match(/[\d.]+/g);if(m)APP.bars(+m[0],+m[1],+m[2])};
  bg();new MutationObserver(()=>requestAnimationFrame(bg)).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
  matchMedia('(prefers-color-scheme:dark)').addEventListener?.('change',()=>requestAnimationFrame(bg));
}

/* ---- оғоз ---- */
const u=$('#updBtn');if(u)u.onclick=update;const m=$('#updMe');if(m)m.onclick=update;const g=$('#updGo');if(g)g.onclick=update;
const av=$('#appVer');if(av&&APP){av.textContent=T('Версияи барнома: ','نسخهٔ برنامه: ')+N(APP.name());av.classList.remove('hide')}
try{const t=sessionStorage.getItem('dq_msg');if(t){sessionStorage.removeItem('dq_msg');toast(t)}}catch(e){}
window.duohoUpdate=update;paint();
addEventListener('load',()=>setTimeout(async()=>{await check();appVer(false);
  /* бори аввал дар барнома: ҳамаи матнҳо хомӯшона гирифта мешаванд, то бе интернет кор кунад */
  if(INST&&HASC&&latest&&!get('dq_ver',0)&&!busy){busy=true;try{const v=latest,r=await download();if(!r.fail){put('dq_ver',v);put('dq_verAt',Date.now())}}catch(e){}busy=false;paint()}},1500));
let lastC=Date.now();const again=()=>{if(document.visibilityState==='visible'&&Date.now()-lastC>6e5){lastC=Date.now();check()}};
document.addEventListener('visibilitychange',again);addEventListener('online',()=>{lastC=Date.now();check()});
})();
