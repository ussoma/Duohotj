import re,sys
# Сохтани дарси Мадхал: python3 tools/madkhal_mk.py tools/madkhal_src/md15.txt (ҳар сатр: навъ ¦ дарӣ ¦ тоҷикӣ)
import os
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../duoho/')
FD={'md':'madkhal/','lh':'lahfan/'} # аз номи файл: md15 → madkhal, lh1 → lahfan
SADO='https://duohoi-sado.pages.dev/' # ҳамаи садоҳо дар Cloudflare (шохаи sado)
P=lambda s:re.sub(r'\d',lambda m:'۰۱۲۳۴۵۶۷۸۹'[int(m[0])],s)
HON=re.compile('(رَضِيَ اللهُ عَنْهُمَا|رَضِيَ اللهُ عَنْهُمْ|رَضِيَ اللهُ عَنْهَا|رَضِيَ اللهُ عَنْهُ|رَحِمَهُمُ اللهُ|رَحِمَهُ اللهُ|حَفِظَهُ اللهُ|عَلَيْهِمُ السَّلَامُ|عَلَيْهِ السَّلَامُ)')
hon=lambda s:HON.sub(r'<span class="hon">\1</span>',s)
def build(src):
    i=os.path.basename(src)[:-4];fd=FD[i[:2]];D=ROOT+fd
    out={0:[],1:[]}
    for ln,l in enumerate(open(src).read().splitlines(),1):
        if not l.strip():
            for k in out:out[k].append('')
            continue
        t,*r=[x.strip() for x in l.split('¦')]
        for k in(0,1):
            f=(lambda s:hon(P(s))) if k==0 else hon
            try:
                if t=='aud':s='<div class="aud"><div class="audt">'+('🎧 درس استاد (صدا)','🎧 Дарси устод (садо)')[k]+f'</div><audio controls preload="none" src="{SADO}{fd}{i}.m4a"></audio></div>'
                elif t in('h2','p','h3'):s=f'<{t}>{f(r[k])}</{t}>'
                elif t.startswith('t '):s=f'<h3 data-t="{t[2:]}">{f(r[k])}</h3>'
                elif t=='ar':s=f'<div class="ar">{r[0]}</div>'
                elif t=='qv':s=f'<div class="qv"><div class="qva">﴿{r[0]}﴾</div><div class="qvt">{f(r[1+k])}</div><div class="qvr">{f(r[3+k])}</div></div>'
                elif t=='hd':s=f'<div class="hd"><div class="hdt">«{r[0]}» — {f(r[1+k])}</div><div class="hdr">{f(r[3+k])}</div></div>'
                elif t=='note':s=f'<div class="note">{f(r[k])}</div>'
                elif t=='matn':s='<div class="matn">'
                elif t=='box':s='<div class="box"><div class="bt">'+('درجهٔ احادیث و منابع','Дараҷаи ҳадисҳо ва манбаъҳо')[k]+'</div>'
                elif t=='end':s='</div>'
                else:raise Exception('type')
            except Exception as e:print('ERR',i,ln,t,repr(e));raise
            out[k].append(s)
    open(D+i+'.fa.html','w').write('\n'.join(out[0])+'\n');open(D+i+'.html','w').write('\n'.join(out[1])+'\n')
    for k,n in((0,'fa'),(1,'tg')):
        z=re.sub('<[^>]+>','','\n'.join(out[k]))
        if k==0 and re.search('[\u0400-\u04ff]',z):print('cyr in fa',re.findall('.{20}[\u0400-\u04ff]+',z)[:3])
for i in sys.argv[1:]:build(i);print(i,'ok')
