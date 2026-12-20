import asyncio,time,runpy,re,secrets,hashlib,subprocess
from aiohttp import web,WSMsgType
from pathlib import Path
from .mobile import STATE,endpoint
from .monitor import load

bot=runpy.run_path('/root/tgbot.py')
root=Path(__file__).parent
sessions={}
cookie='__Host-studio'
headers={'Cache-Control':'private, no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','X-Robots-Tag':'noindex, nofollow','Content-Security-Policy':"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self' wss:; img-src 'self' data: blob:; worker-src 'self' blob:; media-src 'self' data:"}
login="""<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><body style="font:18px system-ui;background:#101727;color:#ddd;padding:32px">Opening secure session…<script>
let s=location.hash.slice(1);history.replaceState(null,'','/login');
async function openSession(){
if(s.length===44){let r=await fetch('/session',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:s.slice(1)})});
if(r.ok){location.replace(s[0]==='v'?'/vnc.html?autoconnect=true&resize=scale':'/');return}}
document.body.textContent='Link expired or already used. Telegram par /panel bhejo.'}
openSession().catch(()=>document.body.textContent='Connection failed. Telegram: /panel')</script>"""

async def bridge(req):
    if req.headers.get('Origin')!=endpoint():raise web.HTTPForbidden()
    ws=web.WebSocketResponse(protocols=('binary',),max_msg_size=1024*1024,compress=False)
    reader,writer=await asyncio.open_connection('127.0.0.1',5900)
    async def rx():
        while data:=await reader.read(65536):await ws.send_bytes(data)
    async def tx():
        async for msg in ws:
            if msg.type!=WSMsgType.BINARY:break
            writer.write(msg.data);await writer.drain()
    tasks=[]
    try:
        await ws.prepare(req)
        tasks=[asyncio.create_task(rx()),asyncio.create_task(tx())]
        await asyncio.wait(tasks,timeout=7200,return_when=asyncio.FIRST_COMPLETED)
    finally:
        for t in tasks:t.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
        writer.close()
        await ws.close()
    return ws

async def serve(req):
    p=req.path
    if p=='/live':return web.Response(text='OK',headers=headers)
    if 'https://'+req.host!=endpoint():raise web.HTTPForbidden()
    if req.method=='POST':
        if req.headers.get('Origin')!=endpoint() or req.content_type!='application/json':raise web.HTTPForbidden()
    elif req.method!='GET':raise web.HTTPForbidden()
    for key in list(sessions):
        if sessions[key][1]<time.time():sessions.pop(key)
    if p=='/login':return web.Response(text=login,content_type='text/html',headers=headers)
    if req.method=='POST' and p=='/session':
        code=(await req.json()).get('code','')
        if not re.fullmatch('[a-zA-Z0-9_-]{43}',code):raise web.HTTPForbidden()
        path=STATE/('login-'+hashlib.sha256(code.encode()).hexdigest())
        uid,expires,url=load(path,[None,0,None])
        if uid not in bot['BOT_USERS'] or expires<time.time() or url!=endpoint():raise web.HTTPForbidden()
        path.unlink()
        token=secrets.token_urlsafe(40)
        sessions[token]=(uid,time.time()+7200)
        res=web.Response(text='OK',headers=headers)
        res.set_cookie(cookie,token,secure=True,httponly=True,samesite='Strict',max_age=7200,path='/')
        return res
    token=req.cookies.get(cookie)
    if token not in sessions:raise web.HTTPUnauthorized(text='Private panel. Telegram: /panel')
    uid=sessions[token][0]
    if p=='/websockify':return await bridge(req)
    if p=='/data':
        usage=Path('/root/.cache/oc-limit.txt')
        text=usage.read_text() if usage.exists() and time.time()-usage.stat().st_mtime<180 else 'Usage unavailable'
        live=load(STATE/'live.json',{})
        return web.json_response(dict(live=live,backup=load(STATE/'backup.json',{}),clean=load(STATE/'clean.json',{}),usage=re.sub('</?b>','',text),owner=uid==bot['OWNER']),headers=headers)
    if p=='/':return web.Response(text=(root/'panel.html').read_text(),content_type='text/html',headers=headers)
    if req.method=='POST':
        if p=='/logout':
            sessions.pop(token,None)
            return web.Response(text='Logged out',headers=headers)
        if p=='/admin':
            import tgadmin,threading
            threading.Thread(target=tgadmin.panel,args=(bot,uid),daemon=True).start()
            return web.Response(text='Telegram par repair options bhej raha hoon.',headers=headers)
        if uid!=bot['OWNER']:raise web.HTTPForbidden()
        if p=='/clean':
            unit='clean'
            subprocess.run(['systemctl','start','--no-block','vpsops-'+unit+'.service'],check=True,timeout=5)
            return web.Response(text='Job queued. Status automatically refresh hoga.',headers=headers)
        raise web.HTTPForbidden()
    if p=='/vnc.html' or p.startswith(('/app/','/core/','/vendor/')):
        base=Path('/root/novnc-web')
        asset=(base/p.lstrip('/')).resolve()
        if asset.is_relative_to(base) and asset.is_file() and asset.suffix in ('.js','.html','.css','.svg','.png','.ico','.woff','.woff2','.ttf','.json','.mp3','.oga','.ogg','.webmanifest'):
            return web.FileResponse(asset,headers=headers)
    raise web.HTTPNotFound()

app=web.Application(client_max_size=4096)
app.router.add_route('*','/{tail:.*}',serve)
if __name__=='__main__':web.run_app(app,host='127.0.0.1',port=18940,access_log=None)
