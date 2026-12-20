import html,json,os,re,subprocess,threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

ROOT=Path('/root/.local/state/tg-chat')
workers={}
guard=threading.Lock()

def ask(path,text):
    cmd=['/root/.opencode/bin/opencode','run','--agent','telegram-chat','--format','json']
    if path.exists():
        cmd+=['--session',path.read_text().strip()]
    else:
        cmd+=['--archived','--title','Telegram chat']
    result=subprocess.run(cmd,cwd=ROOT,input=text,text=True,capture_output=True,timeout=180,
                          env={k:v for k,v in os.environ.items() if k!='OPENCODE_SESSION_ID'})
    parts=[]
    for line in result.stdout.splitlines():
        event=json.loads(line)
        if event['type']=='text':
            parts.append(event['part']['text'])
            session=event['sessionID']
    if not parts or not re.fullmatch('ses_[a-zA-Z0-9]+',session):
        raise RuntimeError('No reply')
    path.write_text(session)
    return '\n'.join(parts).strip()

def respond(bot,chat,text):
    path=ROOT/str(chat)
    if text.lower() in ('/new','/new@antigemrobot'):
        path.unlink(missing_ok=True)
        bot['send_text'](chat,'Nayi chat shuru. Ab apna message likho.')
        return
    bot['call']('sendChatAction',chat_id=chat,action='typing')
    try:
        reply=ask(path,text)
        for i in range(0,len(reply),1900):
            bot['send_text'](chat,html.escape(reply[i:i+1900],quote=False))
    except Exception as e:
        print('Telegram chat:',type(e).__name__,flush=True)
        bot['send_text'](chat,'AI ka reply nahi mila. Dobara try karo ya /new se fresh chat shuru karo.')

def enqueue(bot,chat,text):
    with guard:
        if chat not in workers:
            workers[chat]=ThreadPoolExecutor(max_workers=1)
        workers[chat].submit(respond,bot,chat,text)
