import html, json, os, secrets, sqlite3, subprocess, time, re
from urllib.parse import quote

DB='/root/.local/state/tgchoices.db'
CLI='/root/.opencode/bin/opencode'

def db():
    os.close(os.open(DB,os.O_CREAT|os.O_RDWR,0o600))
    c=sqlite3.connect(DB,timeout=10)
    c.execute('CREATE TABLE IF NOT EXISTS choices(token TEXT PRIMARY KEY, rid TEXT UNIQUE, payload TEXT, state TEXT, done INTEGER, created INTEGER)')
    return c

def api(path,body=None):
    cmd=[CLI,'api','get' if body is None else 'post',path]
    if body is not None:
        cmd+=['--data',json.dumps(body)]
    out=subprocess.check_output(cmd,cwd='/root',timeout=10,stderr=subprocess.DEVNULL)
    return json.loads(out) if out.strip() else {}

def pending(kind):
    return api('/api/form' if kind=='form' else '/api/permission/request')['data']

def build(kind,r):
    if kind=='permission':
        opts=[('✅ Approve once','once'),('❌ Reject','reject')]
        if r.get('save'):
            opts.append(('♾ Always allow','always'))
        title='Permission: '+r['action']+'\n'+'\n'.join(r['resources'])
        if r.get('save'):
            title+='\nAlways scope: '+', '.join(r['save'])
        return title,[dict(key='decision',type='string',title='',options=[dict(label=l,value=v) for l,v in opts])]
    return r['title'],r['fields']

def render(token,kind,r,s):
    title,fields=build(kind,r)
    def button(text,action):
        return [dict(text=text[:60],callback_data=f'pick|{token}|{s["rev"]}|{action}')]
    i=s['i']
    f=fields[i]
    lines=[title]+[v for v in (f.get('title'),f.get('description')) if v and v!=title]
    rows=[]
    if s.get('confirm'):
        lines.append('Is scope ke liye future requests bhi allow hongi.')
        rows=[button('Confirm always allow','yes'),button('Back','back')]
    else:
        opts=f.get('options',[])
        if f['type']=='boolean':
            opts=[dict(label='✅ Approve',value=True),dict(label='❌ Reject',value=False)]
        if any(a.get('when') or a.get('hidden') or a['type']=='external' for a in fields) or len(opts)>90:
            opts=[]
        for j,o in enumerate(opts):
            label=o['label']
            if o.get('description') or len(label)>55:
                lines.append(f"{j+1}. {label} — {o.get('description','')}")
            prefix='✅ ' if j in s['selected'] else ''
            rows.append(button(prefix+str(j+1)+'. '+label,str(j)))
        if f['type']=='multiselect' and opts:
            rows.append(button('Submit selected','submit'))
        if not opts or f.get('custom'):
            can_type=f['type'] in ('string','multiselect') and (f.get('custom') or not f.get('options')) and not any(a.get('when') or a.get('hidden') for a in fields)
            rows.append(button('✍️ Telegram par jawab likho' if can_type else 'AntiGem mein jawab do','write' if can_type else 'custom'))
    text='\n'.join(lines)
    if len(text)>3200:
        text='Request bahut lambi hai. Poori details aur approval AntiGem mein dekho.'
        rows=[button('AntiGem mein jawab do','custom')]
    return '<b>Approval / choice</b>\n'+html.escape(text),{'inline_keyboard':rows}

def notify(bot,kind,r):
    token=secrets.token_hex(9)
    rid=kind+':'+r['sessionID']+':'+r['id']
    with db() as c:
        c.execute('INSERT OR IGNORE INTO choices VALUES(?,?,?,?,0,?)',(token,rid,json.dumps([kind,r]),'{}',int(time.time())))
        token,state,done=c.execute('SELECT token,state,done FROM choices WHERE rid=?',(rid,)).fetchone()
    if done:return
    for uid in bot['BOT_USERS']:
        if str(uid) in json.loads(state):continue
        s=dict(rev=0,i=0,selected=[],answer={})
        text,kb=render(token,kind,r,s)
        res=bot['send_text'](uid,text,kb)
        if res.get('ok'):
            s['mid']=res['result']['message_id']
            with db() as c:
                c.execute('BEGIN IMMEDIATE')
                old,done=c.execute('SELECT state,done FROM choices WHERE token=?',(token,)).fetchone()
                data=json.loads(old);data[str(uid)]=s
                c.execute('UPDATE choices SET state=? WHERE token=?',(json.dumps(data),token))
            if done:edit(bot,uid,s,'Request closed.')

def edit(bot,uid,s,text,kb=None):
    bot['call']('editMessageText',chat_id=uid,message_id=s['mid'],text=text,
                parse_mode='HTML',reply_markup=json.dumps(kb or {'inline_keyboard':[]}))

def sync(bot,kind):
    rows=pending(kind)
    active={kind+':'+r['sessionID']+':'+r['id'] for r in rows}
    for r in rows:notify(bot,kind,r)
    with db() as c:
        c.execute('DELETE FROM choices WHERE created<? AND (done=1 OR rid LIKE "test:%")',(int(time.time())-86400,))
        closed=[]
        for token,rid,state in c.execute('SELECT token,rid,state FROM choices WHERE done=0 AND rid LIKE ?',(kind+':%',)).fetchall():
            if rid not in active and c.execute('UPDATE choices SET done=1 WHERE token=? AND done=0',(token,)).rowcount:
                closed.append(json.loads(state))
    for data in closed:
        for uid,s in data.items():edit(bot,uid,s,'Request closed in OpenCode.')

def feedback(bot,chat,text,reply_id):
    if not text or text.startswith('/'):return 'Text bhejo ya /help dekho.'
    matches=[]
    with db() as c:
        for token,state in c.execute('SELECT token,state FROM choices WHERE done=0'):
            s=json.loads(state).get(str(chat),{})
            if s.get('writing',0)>time.time()-3600 and (not reply_id or reply_id in (s['mid'],s.get('prompt'))):
                matches.append((token,s))
    if not matches:
        return None
    if len(matches)!=1:
        return 'Approval ke “Changes chahiye” ya “Jawab likho” button ko dabao, phir us message par reply karo. VPS status: /admin'
    token,s=matches[0]
    return choose(bot,{'from':{'id':chat},'message':{'message_id':s['mid']},'data':f"pick|{token}|{s['rev']}|typed"},text)

def choose(bot,cq,typed=None):
    uid=str(cq['from']['id'])
    _,token,rev,action=cq['data'].split('|')
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        row=c.execute('SELECT payload,state,done FROM choices WHERE token=?',(token,)).fetchone()
        if not row or row[2]:return 'Ye request close ho chuki hai.'
        kind,r=json.loads(row[0]);data=json.loads(row[1]);s=data.get(uid)
        if not s or s['mid']!=cq['message']['message_id'] or str(s['rev'])!=rev:
            return 'Purana button hai.'
        _,kb=render(token,kind,r,s)
        if typed is None and not any(b['callback_data']==cq['data'] for line in kb['inline_keyboard'] for b in line):
            return 'Invalid choice'
        if action=='custom':return 'AntiGem chat mein apna jawab type karo.'
        title,fields=build(kind,r);f=fields[s['i']]
        opts=f.get('options',[])
        val=None
        change=action.isdigit() and opts and kind!='permission' and f['type']=='string' and re.search(r'changes? chahiye|request changes|needs? changes|changes required|changes$|sudhar|सुधार|बदलाव',opts[int(action)]['label'],re.I)
        if action=='write' or change:
            s['writing']=time.time()
            s['change']=opts[int(action)]['value'] if change else None
            res=bot['send_text'](int(uid),'✏️ Kya change ya jawab dena hai? Isi message par text mein reply karo. Dono chats ko jawab dikhega.',{'force_reply':True,'selective':True})
            if not res.get('ok'):return 'Prompt send nahi hua.'
            s['prompt']=res['result']['message_id']
            c.execute('UPDATE choices SET state=? WHERE token=?',(json.dumps(data),token))
            return 'Ab apna jawab likho.'
        if typed is not None:
            if not s.get('writing') or kind=='permission':return 'Pehle jawab wala button dabao.'
            if len(typed)>1500:return '1500 characters tak jawab bhejo.'
            val=('Changes chahiye: ' if s.get('change') else '')+typed
            if s.get('change') and not f.get('custom') and kind!='test':
                s.setdefault('notes',[]).append(val)
                val=s['change']
            if f['type']=='multiselect':val=[opts[j]['value'] for j in sorted(s['selected'])]+[val]
        elif action=='back':s['confirm']=False
        elif action=='yes':val='always'
        elif action=='submit':
            val=[opts[j]['value'] for j in sorted(s['selected'])]
            if not f.get('minItems',int(f.get('required',False)))<=len(val)<=f.get('maxItems',len(opts)):
                return 'Selection count check karo.'
        elif f['type']=='multiselect':
            j=int(action)
            if j in s['selected']:s['selected'].remove(j)
            else:s['selected'].append(j)
        else:
            val=(int(action)==0) if f['type']=='boolean' else opts[int(action)]['value']
            if kind=='permission' and val=='always':s['confirm']=True;val=None
        if val is not None:
            s.pop('writing',None)
            s['answer'][f['key']]=val;s['i']+=1;s['selected']=[]
        s['rev']+=1
        if s['i']<len(fields):
            c.execute('UPDATE choices SET state=? WHERE token=?',(json.dumps(data),token))
            c.commit()
            edit(bot,uid,s,*render(token,kind,r,s))
            return 'Updated'
        if kind!='test':
            if r not in pending(kind):return 'Request ab pending nahi hai.'
            path='/api/session/'+quote(r['sessionID'],safe='')+'/'+kind+'/'+quote(r['id'],safe='')+'/reply'
            result=api(path,s['answer'] if kind=='permission' else {'answer':s['answer']})
            if result is False or isinstance(result,dict) and ('error' in result or result.get('data') is False):
                return 'Reply confirm nahi hua. AntiGem check karo.'
        c.execute('UPDATE choices SET done=1 WHERE token=?',(token,))
    warning=''
    if kind=='form' and s.get('notes'):
        try:
            api('/api/session/'+quote(r['sessionID'],safe='')+'/prompt',{'text':'\n'.join(s['notes'])})
        except Exception:
            warning='\n⚠️ Option submit hua, details send confirm nahi hui. AntiGem check karo.'
    labels=[]
    for field in fields:
        v=s['answer'][field['key']]
        names={o['value']:o['label'] for o in field.get('options',[])}
        labels.extend(str(names.get(x,x)) for x in (v if isinstance(v,list) else [v]))
    summary=html.escape((title+'\n✔ '+', '.join(labels)+'\n'+'\n'.join(s.get('notes',[])))[:3000]+warning)
    for chat,entry in data.items():edit(bot,chat,entry,summary)
    return 'Jawab mil gaya.'
