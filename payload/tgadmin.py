import html,json,os,re,shutil,socket,subprocess,threading,time
from concurrent.futures import ThreadPoolExecutor
import requests

units={
 'ssh':('SSH','ssh'), 'cdp':('Chrome / CDP','antigem-chrome'),
 'vnc':('VNC / noVNC','antigem-vnc'), 'bridge':('Bridge','antigem-bridge'),
 'hub':('AntiGem Hub',None), 'relay':('HF Relay','antigem-relay'),
 'web':('Status dashboard','antigem-status'), 'bot':('Telegram bot',None),
 'alerts':('Approval / CAPTCHA','video-alert.service'),
 'limits':('Usage dashboard','oc-board.timer'), 'switch':('Quota monitor','oc-quota.timer'),
 'disk':('Disk',None),'ram':('RAM',None)}
for optional in ('relay','bridge','hub','web'):
    units.pop(optional,None)
lock=threading.Lock()
def run(*args,timeout=6):
    return subprocess.run(args,capture_output=True,text=True,timeout=timeout)

def ctl(unit,*args,timeout=6):
    user=unit.startswith(('oc-','video-alert'))
    if user:os.environ.setdefault('XDG_RUNTIME_DIR','/run/user/'+str(os.getuid()))
    return run('systemctl',*(['--user'] if user else []),*args,unit,timeout=timeout)

def http(port,path):
    r=requests.get('http://127.0.0.1:'+str(port)+path,timeout=3,allow_redirects=False)
    if r.status_code!=200:raise ValueError('HTTP '+str(r.status_code))
    return r

def check(k):
    u=units[k][1]
    try:
        detail=''
        if k in ('ssh','vnc'):
            port,head=(22,b'SSH-') if k=='ssh' else (5900,b'RFB ')
            with socket.create_connection(('127.0.0.1',port),timeout=3) as s:
                if s.recv(12)[:4]!=head:return False,'invalid handshake'
            detail=str(port)
            if k=='vnc':http(6080,'/vnc.html');detail+=' / 6080'
        if k=='cdp':
            if not http(9222,'/json/version').json().get('webSocketDebuggerUrl'):return False,'CDP missing'
        if k=='bridge':
            http(1236,'/api/health')
            detail='API 200'
        if k=='hub':http(1237,'/')
        if k=='relay':
            pid=ctl(u,'show','-p','MainPID','--value').stdout.strip()
            children=run('pgrep','-P',pid).stdout.split() if pid.isdigit() and int(pid)>1 else []
            links=run('ss','-Htnp','state','established').stdout.splitlines()
            if not any('pid='+p+',' in line and ':443 ' in line for p in children+[pid] for line in links):
                return False,'no relay connection'
            detail='TCP 443'
        if k=='web':http(8090,'/')
        if k=='limits' and time.time()-os.stat('/root/.cache/oc-limit.txt').st_mtime>180:
            return False,'data stale'
        if k in ('switch','limits'):
            if ctl(u.replace('.timer','.service'),'is-failed').returncode==0:return False,'last job failed'
        if k in ('disk','ram'):
            if k=='disk':
                d=shutil.disk_usage('/');ratio=d.free/d.total
            else:
                mem={a.split(':')[0]:int(a.split()[1]) for a in open('/proc/meminfo') if a.startswith(('MemTotal:','MemAvailable:'))}
                ratio=mem['MemAvailable']/mem['MemTotal']
            return ratio>=.08,f'{ratio:.0%} free'
        if u:
            state=ctl(u,'is-active').stdout.strip()
            if k=='bridge' and state=='inactive':return True,'API 200 · external process'
            if state!='active':return False,detail+' · service '+(state or 'unknown')
        return True,detail
    except ValueError as e:return False,str(e)[:42]
    except Exception as e:return False,type(e).__name__

def fix(k):
    u=units[k][1]
    if not u or check(k)[0]:return 'Healthy ya manual check required. Koi restart nahi kiya.'
    if k=='ssh':
        if run('/usr/sbin/sshd','-t').returncode:return 'SSH config invalid. Restart roka.'
        action='reload' if ctl(u,'is-active').returncode==0 else 'start'
    elif k=='vnc' and ctl(u,'is-active').returncode==0:
        repair=run('/usr/local/sbin/antigem-vnc-recover',timeout=55)
        if repair.returncode==0 and check(k)[0]:
            return '✅ VNC verified. Desktop aur Chrome chalu hain.'
        return 'VNC repair confirm nahi hua. Desktop aur Chrome ko restart nahi kiya.'
    elif k in ('cdp','vnc'):
        if ctl(u,'is-active').returncode==0 or run('pgrep','-x','chrome').returncode==0:
            return 'Chrome/VNC session chal raha hai. Render safety ke liye restart roka.'
        action='start'
    elif k=='bridge' and 'API 200' in check(k)[1]:
        if ctl(u,'show','-p','SubState','--value').stdout.strip()!='auto-restart':
            return 'Bridge API live hai. Duplicate process manually check karo.'
        # Do not stop the independent bridge or disable startup at boot.
        if ctl(u,'show','-p','MainPID','--value').stdout.strip()!='0':
            return 'Bridge busy. Refresh karo.'
        if ctl(u,'stop',timeout=15).returncode:return 'Duplicate retry loop stop nahi hua.'
        http(1236,'/api/health')
        return 'Duplicate retry loop roka. Live Bridge alag process mein hai.'
    else:action='restart'
    ctl(u,'reset-failed')
    if ctl(u,action,timeout=30).returncode:return 'Service command failed.'
    if k in ('limits','switch'):ctl(u.replace('.timer','.service'),'start',timeout=40)
    for _ in range(4):
        time.sleep(1)
        if check(k)[0]:return '✅ Repair verified.'
    return 'Abhi bhi error hai. Refresh karke check karo.'

def panel(bot,chat,key='refresh'):
    if not lock.acquire(False):
        bot['send_text'](chat,'Check chal raha hai. Thodi der mein refresh karo.');return
    try:
        note=''
        if key in units and units[key][1]:
            note=units[key][0]+': '+fix(key)
        with ThreadPoolExecutor(6) as pool:results=list(pool.map(check,units))
        lines=['<b>VPS · Local health checks</b>',html.escape(note)]
        buttons=[]
        for k,(ok,detail) in zip(units,results):
            name,u=units[k]
            lines.append(('🟢 200 OK' if ok else '🔴 ERROR')+' · '+name+' '+html.escape(detail))
            if not ok and u:
                label='Stop duplicate retry' if k=='bridge' and 'API 200' in detail else 'Fix '+name
                buttons.append([dict(text='🔧 '+label,callback_data='admin|'+k)])
        buttons.append([dict(text='🔄 Refresh',callback_data='admin|refresh')])
        bot['send_text'](chat,'\n'.join(lines),{'inline_keyboard':buttons})
    except Exception as e:bot['send_text'](chat,'Admin check error: '+type(e).__name__)
    finally:lock.release()
