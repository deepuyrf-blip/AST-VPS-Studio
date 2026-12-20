import base64, contextlib, html, io, json, runpy, subprocess, sys, time
from pathlib import Path
from urllib.parse import urlsplit
import requests, websocket
import tgchoices

bot = runpy.run_path('/root/tgbot.py')
from vpsops.mobile import link

def captcha_alert(uid,photo):
    caption=messages['captcha']+'\nPrivate HTTPS · link 10 min. Naya link: /panel'
    try:vnc_kb={'inline_keyboard':[[{'text':'🖥️ Open VNC','url':link(uid,True)}]]}
    except Exception:vnc_kb=None
    if photo and vnc_kb:
        try:
            reply=requests.post(bot['API']+'/sendPhoto',data={'chat_id':uid,'caption':caption,'protect_content':'true','reply_markup':json.dumps(vnc_kb)},files={'photo':('verification.png',photo,'image/png')},timeout=12).json()
            if reply.get('ok'):return True
        except (requests.RequestException,ValueError):pass
    return bot['send_text'](uid,caption,vnc_kb).get('ok',False)
messages = {
    'captcha': '🧩 Colab CAPTCHA dikh raha hai. VNC mein verification complete karo.',
    'coding': '✅ Video ki poori coding complete hai. Credits bachane ke liye ab chhote model par switch kar sakte ho.',
    'approval': '👀 Approval chahiye. AntiGem chat mein review karke jawab do.',
    'permission': '🔐 OpenCode permission pending hai. AntiGem mein request check karo.',
    'test': '🔔 Test: Colab CAPTCHA, video coding complete aur approval ke alerts is chat par aayenge.'
}

def send(kind, detail='', users=None):
    text = messages[kind] + ('\n'+html.escape(detail[:300]) if detail else '')
    failed=set()
    for uid in (bot['BOT_USERS'] if users is None else users):
        if kind=='captcha':
            if not captcha_alert(uid,None):failed.add(uid)
            continue
        with contextlib.redirect_stdout(io.StringIO()):
            reply=bot['send_text'](uid,text)
        if not reply.get('ok'):
            failed.add(uid)
    return failed

# Read only visible dialogs and challenge frames. Never interact with them.
probe=r"""(() => {
 const visible=e=>e.getClientRects().length && e.getBoundingClientRect().width>10 &&
 e.getBoundingClientRect().height>10 && getComputedStyle(e).visibility==='visible' &&
 !e.closest('[hidden],[aria-hidden=true]');
 function box(e){
   const r=e.getBoundingClientRect(),x=Math.max(0,r.left),y=Math.max(0,r.top);
   const width=Math.min(innerWidth,r.right)-x,height=Math.min(innerHeight,r.bottom)-y;
   if(width<25||height<25)return false;
   if(width>760||height>680)return {noclip:true};
   return {x:x+scrollX,y:y+scrollY,width,height,scale:1};
 }
 function scan(root){
   for(const e of root.querySelectorAll('iframe,dialog,[role=dialog],colab-dialog,md-dialog,colab-captcha-dialog,colab-captcha,colab-recaptcha')){
     if(!visible(e))continue;
     if(e.tagName==='IFRAME'){
       if(/recaptcha\/(api2|enterprise)\/(anchor|bframe)|hcaptcha\.com/i.test(e.src) &&
          !/size=invisible/.test(e.src)&&box(e))return box(e);
     } else if(/captcha|not a robot|verify (that )?you('re| are) (a )?human|human verification/i.test(e.innerText)&&box(e))return box(e);
   }
   for(const e of root.querySelectorAll('colab-dialog,colab-captcha-dialog,colab-recaptcha,colab-captcha,md-dialog,md-filled-button,colab-connect-button')){
     if(e.shadowRoot){const match=scan(e.shadowRoot);if(match)return match;}
   }
   return false;
 }
 return scan(document);
})()"""

def cdp(ws,idx,method,**params):
    ws.send(json.dumps(dict(id=idx,method=method,params=params)))
    while True:
        msg=json.loads(ws.recv())
        if msg.get('id')==idx:return msg['result']

def challenges(seen):
    tabs=requests.get('http://127.0.0.1:9222/json/list',timeout=3).json()
    result={}
    for tab in tabs:
        if tab['type']!='page' or urlsplit(tab['url']).hostname!='colab.research.google.com':
            continue
        ws=websocket.create_connection(tab['webSocketDebuggerUrl'],timeout=4,suppress_origin=True)
        try:
            key=tab['id']
            clip=cdp(ws,1,'Runtime.evaluate',expression=probe,returnByValue=True)['result']['value']
            if not clip:
                result[key]=False
                continue
            result[key]=None
            if (key not in seen or seen[key]['pending']) and not clip.get('noclip'):
                try:
                    if cdp(ws,2,'Runtime.evaluate',expression=probe,returnByValue=True)['result']['value']==clip:
                        result[key]=base64.b64decode(cdp(ws,3,'Page.captureScreenshot',format='png',clip=clip)['data'])
                except Exception:pass
        except Exception:
            result[tab['id']]='unknown'
        finally:
            ws.close()
    return result

def update(current,seen):
    for key in set(seen)-current.keys():
        del seen[key]
    for key,photo in current.items():
        if photo=='unknown':
            if key in seen:seen[key]['clear']=0
            continue
        if photo is False:
            if key in seen:
                seen[key]['clear']+=1
                if seen[key]['clear']>=2:
                    state=seen.pop(key)
                    for uid in bot['BOT_USERS']-state['pending']:
                        bot['send_text'](uid,'Colab mein CAPTCHA ab nahi dikh raha. Runtime ka status alag se check hoga.')
            continue
        state=seen.setdefault(key,dict(pending=set(bot['BOT_USERS'])))
        state['clear']=0
        for uid in list(state['pending']):
            if captcha_alert(uid,photo):state['pending'].remove(uid)

def watch():
    seen={'captcha':{},'permission':{}}
    while True:
        for kind,check in [('captcha',challenges),('form',None),('permission',None)]:
            try:
                if check:
                    update(check(seen[kind]),seen[kind])
                else:
                    tgchoices.sync(bot,kind)
            except Exception as err:
                print(kind,type(err).__name__,flush=True)
        time.sleep(8)

def wait_clear():
    # Keep the caller alive until the same tab has two clean observations.
    first=challenges({})
    keys={k for k,value in first.items() if value is not False}
    clean=0
    while keys:
        time.sleep(4)
        current=challenges({k:{'pending':set()} for k in keys})
        if not keys.issubset(current):
            sys.exit('Colab tab closed; verification not confirmed.')
        clean=clean+1 if all(current[k] is False for k in keys) else 0
        if clean>=2:break
    print('No visible verification prompt. Check runtime before continuing.')

if __name__=='__main__':
    if sys.argv[1]=='watch':
        watch()
    elif sys.argv[1]=='wait':
        wait_clear()
    elif sys.argv[1]=='approval':
        tgchoices.sync(bot,'form')
        tgchoices.sync(bot,'permission')
    else:
        failed=send(sys.argv[1],' '.join(sys.argv[2:]))
        if sys.argv[1]=='coding':
            try:
                subprocess.run(['/usr/local/bin/ast-stage','coded'],timeout=26,
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            except (OSError,subprocess.SubprocessError):
                print("Local video handoff unavailable",flush=True)
        print('Telegram accepted:',len(bot['BOT_USERS'])-len(failed),'of',len(bot['BOT_USERS']))
        sys.exit(bool(failed))
