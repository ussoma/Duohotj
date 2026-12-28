"""Тарҷумаи дарс ба дарӣ (арабӣ ва тегҳо худкор мемонанд).
1) python3 tools/lesson_fa.py show dars/d3 > /tmp/d3.txt   — матн барои тарҷума (рақами сатр + матн)
2) ҳамон сатрҳоро бо рақамашон ба дарӣ навишта, дар файл бо сарлавҳаи «===== dars/d3» гузоред
   (аломатҳои @1; =2; ~3; {4} ** __ ^ (( )) бояд ҳамон хел монанд)
3) python3 tools/lesson_fa.py put /tmp/d3.fa.txt   — ID.fa.html месозад, "fa": true мегузорад ва хатоҳоро нишон медиҳад
"""
import re,sys,json
import pathlib
D=str(pathlib.Path(__file__).resolve().parent.parent/'duoho')+'/'
AR=re.compile(r'(?:[«﴿(\[]*[\u0600-\u06ff\ufdf0-\ufdff][\u0600-\u06ff\ufdf0-\ufdff\s«»﴿﴾:،؛.!؟\-–—()\[\]0-9…]*)')
def tok(s):
    A=[]
    def r(m):
        x=m[0];t=x.rstrip(' \n:.-–—(«[،؛!…');
        # balance: keep simple, trailing goes back
        y=x[len(t):]
        if not re.search('[\u0621-\u064a]',t) or t=='ﷺ':return x
        A.append(t);return f'⟦{len(A)}⟧'+y
    # tags protected
    out=[];
    for p in re.split(r'(<[^>]+>)',s):
        out.append(p if p.startswith('<') else AR.sub(r,p))
    s=''.join(out)
    T=[]
    return s,A

P=lambda s:re.sub(r'\d',lambda m:'۰۱۲۳۴۵۶۷۸۹'[int(m[0])],s)
def enc(s):
    s=re.sub(r'<span class="ia"><span class="qb">﴿</span>⟦(\d+)⟧<span class="qb">﴾</span></span>',r'=\1;',s)
    s=re.sub(r'<span class="ia">⟦(\d+)⟧</span>',r'~\1;',s)
    s=re.sub(r'<span class="hon">⟦(\d+)⟧</span>',r'{\1}',s)
    s=re.sub(r'⟦(\d+)⟧',r'@\1;',s)
    s=re.sub(r'<b>([^<]*)</b>',r'**\1**',s)
    s=re.sub(r'<span class="ref">\(([^<]*)\)</span>',r'((\1))',s)
    s=re.sub(r'<span class="g">([^<]*)</span>',r'^\1^',s)
    s=re.sub(r'<span class="k">((?:(?!<span|</span>).)*)</span>',r'__\1__',s)
    return s
def dec(s):
    s=re.sub(r'__(.*?)__',r'<span class="k">\1</span>',s)
    s=re.sub(r'\^(.*?)\^',r'<span class="g">\1</span>',s)
    s=re.sub(r'\(\((.*?)\)\)',r'<span class="ref">(\1)</span>',s)
    s=re.sub(r'\*\*(.*?)\*\*',r'<b>\1</b>',s)
    s=re.sub(r'@(\d+);',r'⟦\1⟧',s)
    s=re.sub(r'\{(\d+)\}',r'<span class="hon">⟦\1⟧</span>',s)
    s=re.sub(r'~(\d+);',r'<span class="ia">⟦\1⟧</span>',s)
    s=re.sub(r'=(\d+);',r'<span class="ia"><span class="qb">﴿</span>⟦\1⟧<span class="qb">﴾</span></span>',s)
    return s
OUT=re.compile(r'^(\s*(?:<(?!b>|span)[^>]+>)*)(.*?)((?:</(?!b>|span)[^>]+>)*\s*)$')
def load(f):
    s,A=tok(open(D+f+'.html').read());L=s.split('\n')
    return L,A
def show(f):
    L,A=load(f);print('=====',f)
    for i,l in enumerate(L):
        a,m,z=OUT.match(l).groups()
        if re.search('[\u0400-\u04ff]',re.sub('<[^>]+>','',m)):
            e=enc(m)
            if dec(e)!=m:
                e='!'+m   # raw
            t=re.findall(r'<(\w+)(?: class="(\w+)")?',a)
            print(f"{i} {'' if not t or t[-1][0]=='p' else '['+(t[-1][1] or t[-1][0])+'] '}{e}")
def put(f,txt):
    L,A=load(f);seen=set()
    for l in txt.strip('\n').split('\n'):
        if not l.strip():continue
        n,t=l.split(' ',1);n=int(n);t=re.sub(r'^\[\w+\] ','',t);a,m,z=OUT.match(L[n]).groups()
        t=t[1:] if t.startswith('!') else t
        w=enc(m) ;
        d=dec(t)
        L[n]=a+re.sub(r'(<[^>]*>)|(⟦\d+⟧)|(\d)',lambda x:x[1] or x[2] or P(x[3]),d)+z;seen.add(n)
        sm=sorted(re.findall(r'⟦\d+⟧',m));sd=sorted(re.findall(r'⟦\d+⟧',d))
        if sm!=sd:print(f,n,'placeholder',sm,sd)
        tm=sorted(re.findall('<[^>]+>',m));td=sorted(re.findall('<[^>]+>',d))
        if tm!=td:print(f,n,'tags',[x for x in tm if tm.count(x)!=td.count(x)],[x for x in td if tm.count(x)!=td.count(x)])
        dm=sorted(re.findall(r'\d+',re.sub(r'⟦\d+⟧|<[^>]+>','',m)));dd=sorted(re.findall(r'\d+',re.sub(r'⟦\d+⟧|<[^>]+>','',d)))
        if dm!=dd:print(f,n,'digits',dm,dd)
    s='\n'.join(L);s=re.sub(r'⟦(\d+)⟧',lambda x:A[int(x[1])-1],s)
    for i,l in enumerate(s.split('\n')):
        if re.search('[\u0400-\u04ff]',re.sub('<[^>]+>','',l)):print(f,i,'CYR',l[:80])
    open(D+f+'.fa.html','w').write(s)
    d,i=f.split('/');p=D+d+'/index.json';raw=open(p).read();j=json.loads(raw)
    x=[q for q in j['lessons'] if q['id']==i][0];x['fa']=True
    open(p,'w').write(json.dumps(j,ensure_ascii=False,indent=1)+('\n' if raw.endswith('\n') else ''))
if __name__=='__main__':
    if sys.argv[1]=='show':
        for f in sys.argv[2:]:show(f)
    else:
        for b in re.split(r'(?m)^=====\s*',open(sys.argv[2]).read())[1:]:
            f,t=b.split('\n',1);put(f.strip(),t);print(f.strip(),'done')
