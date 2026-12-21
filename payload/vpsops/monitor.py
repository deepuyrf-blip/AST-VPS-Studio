import time,json,os,sys,re,runpy,subprocess,hashlib,zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests,websocket
from .mobile import STATE,endpoint
import tgadmin

PROJECTS=Path('/root/roblox-shorts-blender')
HANDOFF=Path('/root/.local/state/ast-video/handoff.json')
from . import receipts
linked=vars(receipts)
def load(p,default=None):
    try:return json.loads(p.read_text())
    except (OSError,ValueError):return default
def save(p,obj):
    tmp=p.with_name(p.name+'.'+str(os.getpid())+'.new')
    tmp.write_text(json.dumps(obj,ensure_ascii=False))
    tmp.replace(p)

def gpu():
    tabs=requests.get('http://127.0.0.1:9222/json/list',timeout=3).json()
    # Only return fixed runtime indicators, never notebook code, URLs, cell text or logins.
    expr=r"""(()=>{const e=document.querySelector('colab-connect-button'),s=e?.shadowRoot?.innerHTML||'';
    let t=/backend\s*\(GPU\)/i.test(s)?'GPU':/backend\s*\(TPU\)/i.test(s)?'TPU':/backend\s*\(CPU\)/i.test(s)?'CPU':/Connect to a new runtime/i.test(s)?'Disconnected':'Unknown';
    const model=(s.match(/\b(T4|L4|A100|H100|V100|P100)\b/i)||[])[1];
    return {type:t,model:model||'',running:!!document.querySelector('.cell.code.running, .cell.execution-running'),ram:(s.match(/RAM:\s*([\d.]+ GB\/[\d.]+ GB)/)||[])[1]||''}})()"""
    out=[]
    for tab in tabs:
        if tab['type']!='page' or not tab['url'].startswith('https://colab.research.google.com/'):continue
        try:
            w=websocket.create_connection(tab['webSocketDebuggerUrl'],suppress_origin=True,timeout=3)
            try:
                w.send(json.dumps(dict(id=1,method='Runtime.evaluate',params={'expression':expr,'returnByValue':True})))
                out.append(json.loads(w.recv())['result']['result']['value'])
            finally:w.close()
        except Exception:out.append({'type':'Unknown'})
    return out

def eta(count,total,times):
    if len(times)<2 or count>=total:return None
    times=sorted(times)[-12:]
    duration=times[-1][0]-times[0][0]
    if duration<2 or time.time()-times[-1][0]>900:return None
    return round((total-count)*duration/sum(n for t,n in times[1:]))

def logprogress(p,row,files):
    slots=set()
    reported=set()
    rates=[]
    cards=[]
    for f in files:
        if not f.name.startswith('input-'+row['rev']+'-'):continue
        if row['mode']!='final' and f!=files[0]:continue
        with zipfile.ZipFile(f) as z:req=json.loads(z.read('request.json'))
        if req['mode']!=row['mode'] or req['part'] in slots:continue
        slots.add(req['part'])
        logs=list((p/'qa/inbound').glob('*-'+row['rev']+'-P'+str(req['part'])+'-'+req['mode']+'-'+req['tag']+'.log'))
        if not logs:continue
        log=logs[0]
        text=log.read_text(errors='replace')
        matches=re.findall(r'^AST_FRAME (\d+) (\d+) (\d+) [\d.]+ elapsed ([\d.]+)',text,re.M)
        dev=re.search(r'^AST_DEVICE \d+ ([A-Za-z0-9 ,.-]{1,70})',text,re.M)
        if not matches:continue
        last,n,total,elapsed=matches[-1];n=int(n)
        if not (0<n<=int(total)==len(req['frames']) and req['frames'][n-1]==int(last)):continue
        reported.update(req['frames'][:n])
        if float(elapsed)>0 and time.time()-log.stat().st_mtime<600 and n<int(total):rates.append(n/float(elapsed))
        cards.append({'slot':req['part'],'gpu':dev[1] if dev else 'Unknown','done':n,'total':int(total),'time':log.stat().st_mtime})
    if cards:
        row['slots']=cards
        row['reported']=len(reported)
        if rates and len(reported)<row['total']:row['eta']=round((row['total']-len(reported))/sum(rates))

def project(p,item):
    total=int(load(p/'film/timeline.json',{}).get('frames',0))
    current=item.get('project')==p.name
    files=sorted(p.glob('control/input-*.zip'),key=lambda f:f.stat().st_mtime,reverse=True)
    req={}
    if files:
        with zipfile.ZipFile(files[0]) as z:
            if z.getinfo('request.json').file_size<3000000:req=json.loads(z.read('request.json'))
    rev=item.get('revision') if current else req.get('revision')
    mode='final' if current else req.get('mode','planning')
    if current:total=item['total']
    row=dict(name=p.name,total=total,stage=item['stage'] if current else mode,mode=mode,rev=rev,done=None,eta=None)
    row['workflow']=current
    if not rev or not re.fullmatch('[a-f0-9]{12,64}',rev):return row
    base=p/'qa/renders'/rev
    times=[]
    if mode=='final':
        done,_,last=linked['progress'](dict(project=p.name,revision=rev,total=total))
        for f in base.glob('final/F*/verified.json'):
            times.append((f.stat().st_mtime,len(load(f)['frames'])))
        row.update(done=done,last=last,eta=eta(done,total,times))
    else:
        want=set(req.get('frames',[]))
        if not want:return row
        row['total']=len(want)
        got=set()
        for f in base.glob('*/**/verified.json'):
            info=load(f,{})
            if info.get('revision')!=rev or info.get('tag')!=req.get('tag') or not info.get('receipt'):continue
            clips=info.get('clips',{})
            if not clips or not all(Path(n).name==n and not (f.parent/n).is_symlink() and (f.parent/n).is_file() and (f.parent/n).stat().st_size==x['bytes']>0 for n,x in clips.items()):continue
            add=want.intersection(info.get('frames',[]))-got
            if add:times.append((f.stat().st_mtime,len(add)))
            got.update(add)
        row.update(done=len(got),eta=eta(len(got),len(want),times))
    logprogress(p,row,files)
    return row

def recovery(row):
    # Rebuild from the actual clips, not frame logs. No notebook navigation or execution.
    if row.get('mode')!='final' or not row.get('workflow') or row.get('stage')!='rendering':return
    rev=row['rev']
    folder=PROJECTS/row['name']/'qa/renders'/rev/'final'
    dest=STATE/('checkpoint-'+row['name']+'-'+rev+'.json')
    old=load(dest,{})
    spans=[];checked={}
    for f in folder.glob('F*/verified.json'):
        info=load(f)
        for name in ('master.mp4','telegram.mp4'):
            clip=f.parent/name
            sig=[clip.stat().st_mtime_ns,clip.stat().st_size,info['clips'][name]['sha256']]
            key=f.parent.name+'/'+name
            if old.get('checked',{}).get(key)!=sig:
                h=hashlib.sha256()
                with clip.open('rb') as stream:
                    for block in iter(lambda:stream.read(1048576),b''):h.update(block)
                if h.hexdigest()!=sig[2]:raise ValueError('Clip mismatch')
            checked[key]=sig
        spans.append(info['span'])
    todo=[];i=1
    for a,b in sorted(spans):
        if a<i or b>row['total']+1:raise ValueError()
        if a>i:todo.append([i,a-1])
        i=b
    if i<=row['total']:todo.append([i,row['total']])
    snapshot=dict(project=row['name'],revision=rev,missing_inclusive=todo,checked=checked,total=row['total'])
    if old!=snapshot:save(dest,snapshot)
    row['missing']=todo

def progress():
    item=(load(HANDOFF,{}).get('events') or [{}])[-1]
    result=[]
    for p in sorted(PROJECTS.glob('*/film/timeline.json'),key=lambda x:x.stat().st_mtime,reverse=True):
        d=p.parents[1]
        try:
            row=project(d,item)
            recovery(row)
            result.append(row)
        except Exception:result.append(dict(name=d.name,stage='Unverified files',done=None))
    return dict(stage=item.get('stage','unknown'),projects=result)

def ready():
    return requests.get('http://127.0.0.1:19941/ready',timeout=3).status_code==200

def health():
    with ThreadPoolExecutor(5) as pool:
        rows={tgadmin.units[k][0]:list(v) for k,v in zip(tgadmin.units,pool.map(tgadmin.check,tgadmin.units))}
    tests={
       'HTTPS tunnel':ready,
       'Control panel':lambda:requests.get('http://127.0.0.1:18940/live',timeout=3).status_code==200,
       'Telegram bot':lambda:tgadmin.ctl('antigem-bot','is-active').returncode==0,
       'OpenCode':lambda:subprocess.run(['/root/.opencode/bin/opencode','api','get','/api/info'],capture_output=True,timeout=7).returncode==0}
    for key,fn in tests.items():
        try:rows[key]=[bool(fn()),'']
        except Exception:rows[key]=[False,'No response']
    return rows

def notify(bot,msg,users):
    missing=[]
    for uid in users:
        try:
            r=requests.post(bot['API']+'/sendMessage',data=dict(chat_id=uid,text=msg),timeout=8)
            if not r.json().get('ok'):missing.append(uid)
        except Exception:missing.append(uid)
    return missing

def tick(bot):
    rows=health()
    try:tabs=gpu()
    except Exception:tabs=None
    renders=progress()
    state=load(STATE/'watch.json',{})
    faults=state.setdefault('faults',{})
    queue=state.setdefault('queue',[])
    if 'Backup' in faults and 'Backup' not in rows:rows['Backup']=[True,'']
    if renders['stage']=='rendering':
        row=next((x for x in renders['projects'] if x['name']==(load(HANDOFF,{}).get('events') or [{}])[-1].get('project')),None)
        if row and (row.get('done') is None or row.get('done')!=row.get('total')):
            rows['Render verification']=[row.get('done') is not None,'']
            last=max([row.get('last',0)]+[x['time'] for x in row.get('slots',[])])
            if last:
                rows['Segment updates']=[time.time()-last<1800,'30 min without progress · check /panel']
            if row.get('missing'):
                start=(load(HANDOFF,{}).get('events') or [{}])[-1].get('time',0)
                if time.time()-max(last,start)>300 and tabs is not None and not any(t.get('running') for t in tabs):
                    rows['Render interrupted']=[False,'No active cell detected. First unsaved frame: '+str(row['missing'][0][0])+'. Check Colab before resuming.']
    for key in ('Segment updates','Render verification','Render interrupted'):
        if key not in rows and key in faults:rows[key]=[True,'']
    for k,(ok,detail) in rows.items():
        prev=faults.get(k,0)
        if not ok and prev==1:queue.append(['🔴 '+k+' · '+(detail or 'Health check failed')+'\n/admin · /panel',list(bot['BOT_USERS'])])
        if ok and prev>=2:queue.append(['🟢 '+k+' recovered.',list(bot['BOT_USERS'])])
        faults[k]=0 if ok else prev+1
    save(STATE/'live.json',dict(ts=time.time(),checks=rows,gpu=tabs,render=renders,
                               cpu=load(STATE/'cpu.json',{}),guard=load(STATE/'guard.json',{})))
    # Only re-start known inactive support services. Never restart a live UI/browser or run notebook cells.
    for k,u in [('Telegram bot','antigem-bot'),('Bridge','antigem-bridge'),('Control panel','vpsops-panel'),('HTTPS tunnel','vpsops-tunnel'),('Approval / CAPTCHA','video-alert.service'),('Usage dashboard','oc-board.timer'),('Quota monitor','oc-quota.timer')]:
        if faults.get(k,0) not in (2,6,15):continue
        if k=='Bridge' and 'API 200' in rows[k][1]:continue
        if tgadmin.ctl(u,'is-active').stdout.strip() in ('inactive','failed'):
            tgadmin.ctl(u,'start','--no-block',timeout=15)
        if k in ('Usage dashboard','Quota monitor'):
            job=u.replace('.timer','.service')
            if tgadmin.ctl(job,'is-active').stdout.strip() in ('inactive','failed'):
                tgadmin.ctl(job,'start','--no-block',timeout=15)
    if queue:
        queue[0][1]=notify(bot,*queue[0])
        if not queue[0][1]:queue.pop(0)
    state['queue']=queue[-60:]
    save(STATE/'watch.json',state)
    for p in STATE.glob('login-*'):
        if time.time()-p.stat().st_mtime>650:p.unlink(missing_ok=True)

if __name__=='__main__':
    bot=runpy.run_path('/root/tgbot.py')
    while True:
        try:tick(bot)
        except Exception as e:print('health',type(e).__name__,flush=True)
        time.sleep(25)
