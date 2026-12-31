#!/usr/bin/env python3
"""Санҷиши тарҷумаи дарӣ. Истифода:  python3 tools/check_fa.py [--stamp]
Ҷойҳои тарҷуманашуда ва хатоҳои техникиро нишон медиҳад.
--stamp: матни тоҷикии ҳозираро чун «тарҷумашуда» қайд мекунад (танҳо пас аз тарҷума)."""
import json,re,sys,hashlib,pathlib
R=pathlib.Path(__file__).resolve().parent.parent/'duoho'
J=lambda p:json.load(open(R/p,encoding='utf-8'))
CY=re.compile('[\u0400-\u04ff]'); H=lambda s:hashlib.sha1(s.encode()).hexdigest()[:10]
LOCK=pathlib.Path(__file__).with_name('fa_lock.json')
lock=json.load(open(LOCK)) if LOCK.exists() else {}
OK={'duas/d_zabad/title'} # сарлавҳаи тоҷикӣ ба матни зикр мувофиқ нест; дарӣ аз рӯи худи зикр
err=[];todo={};new={}
FA=str.maketrans('۰۱۲۳۴۵۶۷۸۹','0123456789')
nums=lambda s:sorted(re.findall(r'\d+',s.translate(FA)))
def cmp(key,tg,fa,part):
    if not tg:return
    if not fa:todo.setdefault(part,[]).append(key);return
    if CY.search(fa):err.append(f'{key}: ҳарфи кириллӣ мондааст')
    if re.search('[يك]',re.sub(r'\S*[\u064b-\u0652\u0670]\S*','',fa)):err.append(f'{key}: ي/ك-и арабӣ дар матни дарӣ')
    if key not in OK and nums(tg)!=nums(fa):err.append(f'{key}: рақамҳо фарқ мекунанд {nums(tg)} / {nums(fa)}')
    for a,b in('«»','“”','()','﴿﴾'):
        if fa.count(a)-fa.count(b)!=tg.count(a)-tg.count(b):err.append(f'{key}: {a}{b} баробар нестанд')
    if tg.count('\n')!=fa.count('\n'):err.append(f'{key}: шумораи сатрҳо фарқ мекунад')
    if tg.count('ﷺ')!=fa.count('ﷺ'):err.append(f'{key}: шумораи ﷺ фарқ мекунад')
    if key in lock and lock[key]!=H(tg):err.append(f'{key}: матни тоҷикӣ пас аз тарҷума тағйир ёфтааст')
    new[key]=H(tg)
d=J('duas.json');f=J('duas.fa.json')
for x in d['items']:
    y=f.get(x['id'],{})
    if CY.search(x['ar']) and not y.get('ar'):err.append(f"duas/{x['id']}/ar: дар матни арабӣ эзоҳи кириллӣ ҳаст")
    for k in('title','tg','tgM','fadl','src','grade','sh','ayatH'):cmp(f"duas/{x['id']}/{k}",x.get(k,''),y.get(k,''),'duas.'+k)
    for i,a in enumerate(x.get('ayat',[])):
        for k in('tg','ref'):cmp(f"duas/{x['id']}/ayat{i}/{k}",a[k],(y.get('ayat')or[{}]*9)[i].get(k,''),'duas.ayat')
z=J('fazl.json');g=J('fazl.fa.json')
for s in z['secs']:
    t=g[s['id']]
    for k in('title','sub'):cmp(f"fazl/{s['id']}/{k}",s[k],t[k],'fazl.'+k)
    if len(s['items'])!=len(t['items']):err.append(f"fazl/{s['id']}: шумораи бандҳо фарқ мекунад");continue
    for i,(a,b) in enumerate(zip(s['items'],t['items'])):
        for k in('t','tg','src','sh'):cmp(f"fazl/{s['id']}/{i}/{k}",a.get(k,''),b.get(k,''),'fazl.'+k)
js=(R/'fa.js').read_text(encoding='utf-8')
for fd in('dars','dawa','fiqh','madkhal','lahfan'):
    for l in J(fd+'/index.json')['lessons']:
        if "'"+l['title']+"'" not in js:err.append(f"{fd}/{l['id']}: сарлавҳа дар fa.js нест")
        p=R/fd/(l['id']+'.fa.html')
        if p.exists()!=bool(l.get('fa')):err.append(f"{fd}/{l['id']}: қайди «fa» ва файл мувофиқ нестанд")
        if not p.exists():todo.setdefault(fd,[]).append(l['id']);continue
        a=(R/fd/(l['id']+'.html')).read_text(encoding='utf-8');b=p.read_text(encoding='utf-8')
        if CY.search(b):err.append(f"{fd}/{l['id']}.fa: ҳарфи кириллӣ мондааст")
        T=lambda h:re.findall(r'<(/?\w+)',h)
        if T(a)!=T(b):err.append(f"{fd}/{l['id']}.fa: сохти HTML фарқ мекунад")
        if re.findall('﴿[^﴾]*﴾',a)!=re.findall('﴿[^﴾]*﴾',b):err.append(f"{fd}/{l['id']}.fa: оятҳо айнан нестанд")
print('ХАТОҲО:',len(err));print('\n'.join('  '+e for e in err))
print('ТАРҶУМА НАШУДААСТ:')
for k,v in todo.items():print(f'  {k}: {len(v)}  ({v[0]} … {v[-1]})')
if not todo:print('  ҳеҷ чиз — ҳама тайёр')
if '--stamp' in sys.argv and not err:json.dump(new,open(LOCK,'w'),indent=0,sort_keys=True)
sys.exit(bool(err))
