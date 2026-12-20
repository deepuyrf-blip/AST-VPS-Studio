import json,os,re,subprocess,html,threading,secrets,time,hashlib
from pathlib import Path
from urllib.parse import quote
import requests

STATE=Path('/root/.local/state/vpsops')
ASR='/root/ops-env/bin/python'
voice_lock=threading.Lock()

def endpoint():
    url=(STATE/'url').read_text().strip()
    if not re.fullmatch(r'https://[a-z0-9-]+\.trycloudflare\.com',url):raise ValueError()
    return url

def link(uid,vnc=False):
    url=endpoint()
    code=secrets.token_urlsafe(32)
    file=STATE/('login-'+hashlib.sha256(code.encode()).hexdigest())
    with file.open('x') as f:
        json.dump([uid,time.time()+600,url],f)
    return url+'/login#'+('v' if vnc else 'p')+code

def panel(bot,uid):
    try:
        kb={'inline_keyboard':[[dict(text='📊 Control panel',url=link(uid))],[dict(text='🖥 Open noVNC',url=link(uid,True))]]}
        return bot['call']('sendMessage',chat_id=uid,text='Private HTTPS · dono links ek baar, 10 min tak valid. Naye link ke liye /panel. Forward mat karna.',protect_content='true',disable_web_page_preview='true',reply_markup=json.dumps(kb))
    except Exception:
        return bot['send_text'](uid,'HTTPS link abhi ready nahi hai. /admin check karo.')

def listen(bot,uid,voice):
    def say(t):bot['send_text'](uid,t)
    if voice.get('duration',0)>120 or voice.get('file_size',0)>5_000_000:
        return say('2 minute aur 5 MB tak ka voice note bhejo.')
    if not voice_lock.acquire(False):return say('Pehla voice note process ho raha hai. Thodi der baad dobara bhejo.')
    try:
        bot['call']('sendChatAction',chat_id=uid,action='typing')
        info=bot['call']('getFile',file_id=voice['file_id'])['result']
        with requests.get(bot['API'].replace('/bot','/file/bot',1)+'/'+quote(info['file_path']),stream=True,timeout=18,allow_redirects=False) as r:
            r.raise_for_status()
            buf=bytearray()
            for piece in r.iter_content(65536):
                buf.extend(piece)
                if len(buf)>5_000_000:raise ValueError()
        p=subprocess.run(['/usr/bin/nice','-n','15',ASR,'/root/vpsops/voice.py'],input=bytes(buf),capture_output=True,timeout=160,check=True)
        text=p.stdout.decode().strip()
        if not text:return say('Awaaz clear nahi mili. Dobara bolna.')
        if len(text)>3500:return say('Chhota voice note bhejo.')
        say('🎙 '+html.escape(text[:1500]))
        import tgchat
        tgchat.enqueue(bot,uid,'Voice message: '+text)
    except Exception as e:
        print('voice',type(e).__name__,flush=True)
        say('Voice process nahi hua. Text ya chhota voice note bhejo.')
    finally:voice_lock.release()
