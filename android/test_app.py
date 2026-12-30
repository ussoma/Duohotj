"""Санҷиши барнома дар эмулятор (GitHub Actions): ba CDP-и WebView пайваст мешавад."""
import subprocess as sp,time,json,sys,os,re,urllib.request,websocket
PKG='io.github.ussoma.duoho';OUT=sys.argv[1];API=int(sys.argv[2]);os.makedirs(OUT,exist_ok=True);log=[]
def sh(c,t=60):
    try:return sp.run(['adb','shell',c],capture_output=True,text=True,timeout=t).stdout.strip()
    except sp.TimeoutExpired:return 'TIMEOUT'
def say(*a):
    s=' '.join(str(x) for x in a);print(s,flush=True);log.append(s);open(OUT+('/log-release.txt' if len(sys.argv)>3 else '/log.txt'),'w').write('\n'.join(log))
def shot(n):
    open(f'{OUT}/{n}.png','wb').write(sp.run(['adb','exec-out','screencap','-p'],capture_output=True).stdout)
def start():sh(f'am start -W -n {PKG}/.MainActivity')
def kill():sh(f'am force-stop {PKG}')
def net(on):
    w='enable' if on else 'disable';sh(f'svc wifi {w}');sh(f'svc data {w}');time.sleep(12 if on else 5)
class Page:
    def __init__(s):
        for _ in range(30):
            pid=sh(f'pidof {PKG}').split()
            if pid:
                sp.run(['adb','forward','tcp:9222',f'localabstract:webview_devtools_remote_{pid[0]}'],capture_output=True)
                try:
                    L=json.load(urllib.request.urlopen('http://127.0.0.1:9222/json',timeout=5));L=[x for x in L if x['type']=='page']
                    if L:s.ws=websocket.create_connection(L[0]['webSocketDebuggerUrl'],timeout=60,suppress_origin=True);s.i=0;return
                except Exception as e:err=e
            time.sleep(2)
        raise SystemExit('CDP nest')
    def ev(s,x):
        s.i+=1;s.ws.send(json.dumps(dict(id=s.i,method='Runtime.evaluate',params=dict(expression=x,awaitPromise=True,returnByValue=True,userGesture=True))))
        while True:
            m=json.loads(s.ws.recv())
            if m.get('id')==s.i:
                r=m['result'];return r['result'].get('value') if 'exceptionDetails' not in r else 'ERR '+json.dumps(r['exceptionDetails'])[:300]
def ok(n,c,extra=''):say('OK ' if c else 'BAD',n,extra)
sh('settings put global window_animation_scale 0');sh('settings put secure immersive_mode_confirmations confirmed')
if API>=33:sh(f'pm grant {PKG} android.permission.POST_NOTIFICATIONS')
say('API',API,'WebView',re.findall(r'versionName=(\S+)',sh('dumpsys package com.google.android.webview')+sh('dumpsys package com.android.webview')+sh('dumpsys package com.android.chrome'))[:3])
sh('logcat -c')
if len(sys.argv)>3: # версияи ниҳоӣ (minify): бе CDP, аз рӯи матни экран
    say('--- release')
    def ui():
        for _ in range(4):
            if 'dumped' in sh('uiautomator dump /sdcard/u.xml'):return sh('cat /sdcard/u.xml')
            time.sleep(2)
        return ''
    def tap(t,exact=False):
        w='' if exact else r'[^"]*'
        m=re.search(r'(?:text|content-desc)="'+w+re.escape(t)+w+r'"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',ui())
        if not m:return False
        a=list(map(int,m.groups()));sh(f'input tap {(a[0]+a[2])//2} {(a[1]+a[3])//2}');time.sleep(3);return True
    start();time.sleep(25);tap('Баъд');shot('r1-home');ok('home','Навсозӣ' in ui());ok('tab',tap('Ман'));shot('r2-me')
    for _ in range(6):sh('input swipe 500 1600 500 500 200')
    time.sleep(2);shot('r3-ver');ok('bridge (версия)','Версияи барнома' in ui())
    tap('Асосӣ',True);ok('lib',tap('Дарсҳо',True));ok('book',tap('Мадхал'));ok('lesson',tap('Дарси 1'));time.sleep(2);shot('r4-lesson');ok('play',tap('play') or tap('Play'));time.sleep(8)
    ok('service','isForeground=true' in sh(f'dumpsys activity services {PKG}'));sh('input keyevent 3');sh('cmd statusbar expand-settings');time.sleep(4);shot('r5-qs')
    say('crash:',sh('logcat -d -b crash | grep -A8 duoho | head -20') or 'nest');raise SystemExit
# 1. бори аввал бе интернет
net(False);start();time.sleep(3);shot('0-splash');time.sleep(7);shot('1-offline-first');p=Page()
if API<=30:sh('input keyevent 4');time.sleep(1)
say('UA',p.ev('navigator.userAgent'));ok('bundle',p.ev('document.querySelectorAll("#homeCats button").length')>3,p.ev('navigator.onLine'))
p.ev("openDars('lib','md')");time.sleep(1);p.ev("document.querySelector('[data-ds=\"29\"]').click()");time.sleep(2);ok('bundle lesson',p.ev("(document.querySelector('.lsn')||{innerText:''}).innerText.length")>5000);shot('2-offline-lesson')
sh('input keyevent 4');time.sleep(1);ok('back',p.ev("document.querySelector('.view:not(.hide)').id")=='v-dars')
# 2. бо интернет
kill();net(True);start();time.sleep(6);p=Page();t=time.time()
while time.time()-t<150 and not str(p.ev('localStorage.dq_ver||""')).isdigit():time.sleep(3)
ok('auto download',str(p.ev('localStorage.dq_ver||""')).isdigit(),[p.ev('localStorage.dq_ver'),p.ev('Object.keys(JSON.parse(localStorage.dq_sha||"{}")).length'),round(time.time()-t),'s']);shot('3-online')
ok('sw',p.ev('!!(navigator.serviceWorker&&navigator.serviceWorker.controller)'))
p.ev("localStorage.dq_ver=100;location.reload()");time.sleep(9);p=Page();ok('update bar',p.ev("!document.querySelector('#updBar').classList.contains('hide')"));shot('4-update')
p.ev("go('me')");time.sleep(1);shot('5-me');p.ev("document.querySelector('#updMe').click()");time.sleep(1);
for _ in range(40):
    time.sleep(1.5)
    try:
        p=Page()
        if int(p.ev('localStorage.dq_ver')or 0)>100:break
    except Exception:pass
ok('update button',int(p.ev('localStorage.dq_ver') or 0)>100);shot('6-updated')
# 3. садо
p.ev("openDars('lib','md')");time.sleep(2);p.ev("document.querySelector('[data-ds=\"26\"]').click()");time.sleep(3)
p.ev("document.querySelector('.lsn audio').scrollIntoView();document.querySelector('.lsn audio').play()");time.sleep(10)
a=p.ev("document.querySelector('.lsn audio').currentTime");ok('audio',(a or 0)>1,a);shot('7-lesson')
say(re.findall(r'.*(?:isForeground|foregroundServiceType).*',sh(f'dumpsys activity services {PKG}'))[:3])
sh('input keyevent 3');time.sleep(12);b=p.ev("document.querySelector('.lsn audio').currentTime");ok('audio in background',b-a>8,b)
sh('input keyevent 223');time.sleep(20);c=p.ev("document.querySelector('.lsn audio').currentTime");ok('audio screen off',c-b>12,c);sh('input keyevent 224');sh('wm dismiss-keyguard')
sh('cmd statusbar expand-settings');time.sleep(3);shot('8-notification');sh('cmd statusbar collapse')
sh('input keyevent 127');time.sleep(4);ok('pause',p.ev("document.querySelector('.lsn audio').paused"));sh('input keyevent 126');time.sleep(5);ok('play from notification',not p.ev("document.querySelector('.lsn audio').paused"))
p.ev("duohoMedia('seek',600000)");time.sleep(5);ok('seek',p.ev("document.querySelector('.lsn audio').currentTime")>600)
p.ev("duohoMedia('pause')");start();time.sleep(2)
# 4. торик, дарӣ
p.ev("go('home')");sh('cmd uimode night yes');time.sleep(4);shot('9-dark');ok('dark',p.ev("matchMedia('(prefers-color-scheme:dark)').matches"));sh('cmd uimode night no');time.sleep(2)
p.ev("setLang('fa')");time.sleep(6);shot('10-dari');p=Page();p.ev("setLang('tg')");time.sleep(5)
# 5. бе интернет пас аз захира
kill();net(False);start();time.sleep(8);p=Page();ok('offline cached',p.ev("fetch('dawa/index.json').then(r=>r.json()).then(async j=>{let n=0;for(const x of j.lessons){const r=await fetch('dawa/'+x.id+'.html').catch(()=>0);if(r&&r.ok&&!r.headers.get('X-Duoho-Bundle'))n++}return n===j.lessons.length})"));shot('11-offline')
for _ in range(2):sh('input keyevent 4');time.sleep(.8)
time.sleep(2);ok('exit','io.github.ussoma.duoho' not in sh('dumpsys activity activities | grep -i resumedactivity | head -1'));net(True)
l=sh('logcat -d -b crash,main,system | grep -E "FATAL|AndroidRuntime|ANR in|Uncaught|duoho.*Exception" | tail -20');say('logcat:',l or 'pok')
