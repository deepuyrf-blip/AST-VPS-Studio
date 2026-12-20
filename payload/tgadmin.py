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
for optional in ('relay','web'):
    units.pop(optional,None)
if not os.path.isfile('/root/.antigem/agy_ide_bridge'):
    units.pop('hub');units.pop('bridge')
units.update(muse=('Muse updates','video-link'),actions=('Muse actions','muse-action'),proxy=('VPS proxy','vps-proxy'))
lock=threading.Lock()
config='/root/.config/ast-supervisord.conf'
sandbox=os.path.isfile(config)
if sandbox:
    units={k:(units[k][0],v) for k,v in dict(cdp='chrome',vnc='vnc',bot='bot',alerts='alerts',limits='usage',proxy='proxy').items()}
    units.update(display=('Display','display'),novnc=('noVNC','novnc'),panel=('Panel','panel'),tunnel=('Tunnel','tunnel'))
    units['vnc']=('VNC','vnc')
    units['limits']=('Usage report job','usage')
    units.update(monitor=('Render monitor','monitor'),desktop=('Desktop','desktop'),ram=('RAM',None),disk=('Disk',None))
    if os.path.isfile('/root/.config/ast-enabled/quota.ini'):units['switch']=('Quota monitor','quota')
    if os.path.isfile('/root/.config/ast-enabled/bridge.ini'):
        units.update(bridge=('Bridge','bridge'),hub=('AntiGem Hub',None))
def supervisor(*args):
    return run('supervisorctl','-c',config,*args,timeout=12)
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
        if sandbox and u:
            status=supervisor('status',u).stdout.split()
            if status[1:2]!=['RUNNING']:return False,' '.join(status[1:2]) or 'Supervisor unavailable'
            if k=='novnc':http(6080,'/vnc.html')
            if k=='panel':http(18940,'/live')
            if k=='tunnel':http(19941,'/ready')
            if k=='display' and run('xdpyinfo','-display',':1').returncode:return False,'X11 unavailable'
            if k=='limits' and not os.path.exists('/root/.cache/oc-limit.txt'):return False,'report missing'
            if k=='switch' and time.time()-os.stat('/root/.local/state/vpsops/quota-ok').st_mtime>180:return False,'job stale'
        if k in ('ssh','vnc'):
            port,head=(22,b'SSH-') if k=='ssh' else (5900,b'RFB ')
            with socket.create_connection(('127.0.0.1',port),timeout=7 if sandbox else 3) as s:
                if s.recv(12)[:4]!=head:return False,'invalid handshake'
            detail=str(port)
            if k=='vnc' and not sandbox:http(6080,'/vnc.html');detail+=' / 6080'
        if k=='cdp':
            if not http(9222,'/json/version').json().get('webSocketDebuggerUrl'):return False,'CDP missing'
        if k=='bridge':
            http(1236,'/api/health')
            detail='API 200'
        if k=='hub':http(1237,'/')
        if k=='proxy':
            for port in (8888,1080):
                with socket.create_connection(('127.0.0.1',port),timeout=2):pass
            detail='Local only'
        if k=='web':http(8090,'/')
        if k=='limits' and time.time()-os.stat('/root/.cache/oc-limit.txt').st_mtime>180:
            return False,'data stale'
        if sandbox and k=='ram':
            with open('/sys/fs/cgroup/memory.max') as f:limit=f.read().strip()
            if limit=='max':return True,'no cgroup limit'
            with open('/sys/fs/cgroup/memory.current') as f:used=int(f.read())
            return used<int(limit)*.95,f'{used/2**20:.0f} / {int(limit)/2**20:.0f} MiB'
        if sandbox and k=='disk':
            d=shutil.disk_usage('/')
            return d.free>2**30,f'{d.free/2**30:.1f} GiB free (filesystem, not Altare quota)'
        if sandbox:return True,detail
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
    if sandbox:
        if supervisor('status',u).stdout.split()[1:2] not in (['FATAL'],['STOPPED'],['EXITED']):
            return 'Process active ya starting hai. Restart nahi kiya.'
        supervisor('start',u)
        return '✅ Verified' if check(k)[0] else 'Start verify nahi hua. ast diagnose chalao.'
    if k=='ssh':
        if run('/usr/sbin/sshd','-t').returncode:return 'SSH config invalid. Restart roka.'
        action='reload' if ctl(u,'is-active').returncode==0 else 'start'
    elif k=='vnc' and ctl(u,'is-active').returncode==0:
        repair=ctl('vpsops-local-vnc','start')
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
        lines=['<b>Altare · Supervisor</b>' if sandbox else '<b>VPS · Local health checks</b>',html.escape(note)]
        if sandbox:
            lines.append('SSH: Altare managed · Muse connector unavailable')
            if 'switch' not in units:lines.append('Quota switch: disabled · ast configure')
            if 'bridge' not in units:lines.append('Bridge + Hub: import pending')
        buttons=[]
        for k,(ok,detail) in zip(units,results):
            name,u=units[k]
            lines.append(('🟢 OK' if ok else '🔴 ERROR')+' · '+name+' '+html.escape(detail))
            if not ok and u and (not sandbox or detail in ('FATAL','STOPPED','EXITED')):
                label='Stop duplicate retry' if k=='bridge' and 'API 200' in detail else 'Fix '+name
                buttons.append([dict(text='🔧 '+label,callback_data='admin|'+k)])
        buttons.append([dict(text='🔄 Refresh',callback_data='admin|refresh')])
        bot['send_text'](chat,'\n'.join(lines),{'inline_keyboard':buttons})
    except Exception as e:bot['send_text'](chat,'Admin check error: '+type(e).__name__)
    finally:lock.release()
