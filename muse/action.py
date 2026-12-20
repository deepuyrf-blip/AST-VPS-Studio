"""Isolated control endpoint. No desktop, filesystem project or Telegram access."""
import asyncio
from contextvars import ContextVar
import json
from pathlib import Path
import re
import secrets
import socket
import sys
import time

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import CallToolResult, TextContent, ImageContent, ToolAnnotations
from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import HTMLResponse, PlainTextResponse, JSONResponse
import uvicorn

sys.path.insert(0, "/opt/muse-link")
from web import Boundary

SOCK="/run/muse-broker/control"
HOST=Path("/run/muse-action-front/host")
KEY=ContextVar("key",default="")
ASK=ToolAnnotations(readOnlyHint=False,destructiveHint=False,idempotentHint=False,openWorldHint=False)
READ=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=False)
VIEW=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=False,openWorldHint=False)

def send(data):
    try:
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
            s.settimeout(12)
            s.connect(SOCK)
            s.sendall(json.dumps(data,ensure_ascii=False).encode()+b"\n")
            with s.makefile("rb") as f:
                return json.loads(f.readline(5000000))
    except (OSError,ValueError):
        return {"error":"Broker unavailable"}

async def broker(action,**kwargs):
    return await asyncio.to_thread(send,{"action":action,"key":KEY.get(),**kwargs})

class Auth:
    def __init__(self,app):
        self.app=app
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http" or scope["path"]!="/mcp":
            return await self.app(scope,receive,send)
        m=re.fullmatch("Bearer (ma_[A-Za-z0-9_-]{54})",Headers(scope=scope).get("authorization",""))
        token=KEY.set(m[1] if m else "")
        try:
            if not m or not (await broker("check")).get("ok"):
                return await JSONResponse({"error":"Private Telegram pairing required"},401,
                    headers={"WWW-Authenticate":'Bearer realm="Video Control"'})(scope,receive,send)
            return await self.app(scope,receive,send)
        finally:
            KEY.reset(token)

def page(body):
    return HTMLResponse("""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1"><title>Video Control</title>
    <style>body{font:17px/1.55 system-ui;max-width:34rem;margin:6vh auto;padding:0 1.25rem;color:#172544}
    code,textarea{display:block;padding:12px;background:#edf3ff;overflow-wrap:anywhere;width:100%;box-sizing:border-box;font-size:16px}
    button{background:#175644;color:white;padding:12px 18px;border:none;border-radius:10px;font:inherit}</style>
    <h1>Video Control</h1>""" + body + "</html>")

def make(host):
    assert re.fullmatch(r"[a-z0-9-]{6,63}\.trycloudflare\.com",host)
    base="https://"+host
    pending={}
    mcp=FastMCP("Video Control",stateless_http=True,json_response=True,log_level="ERROR",
        instructions="Use profile_check for sign-in status and vnc_screen for the safe browser control panel. "
        "Use vnc_click on its listed buttons. Routine navigation, project reads and drafts return directly. "
        "Do not ask for confirmation for routine calls. Only when pending=true, wait for Telegram approval "
        "and use action_result once. Use vnc_full_screen only for explicit full desktop tasks. "
        "Never handle login, CAPTCHA, secrets or financial actions. Drafts are separate; no code execution.",
        transport_security=TransportSecuritySettings(allowed_hosts=[host,host+":443"],
            allowed_origins=[base,"https://muse.ai","https://agent.meta.ai"]))

    @mcp.custom_route("/pair",methods=["GET","POST"])
    async def pair(request):
        now=time.time()
        for k in list(pending):
            if pending[k][0]<now:pending.pop(k)
        if request.query_params:return PlainTextResponse("Invalid request",400)
        if request.method=="GET":
            return page("""<p>Existing VNC aur video projects ke liye 24 ghante ka connection.
            Profile status, safe tab navigation, isi chat ke video code aur drafts ke liye baar-baar approval nahi lagega.</p>
            <p>Poore desktop ke screenshot, raw clicks aur typing ke liye alag Telegram approval aayega.
            Desktop par dikh rahi private details Muse ko mil sakti hain. Pehle unhe chhupa lo.
            Sirf apni request approve karo. /muse off se band karo.</p>
            <form method="post"><button name="action" value="start">Telegram se verify karo</button></form>""")
        if request.headers.get("origin")!=base:return PlainTextResponse("Invalid origin",403)
        action=(await request.form()).get("action")
        cookie="__Host-musecontrol"
        if action=="start":
            if len(pending)>=32:return PlainTextResponse("Try later",429)
            sid,key=secrets.token_urlsafe(32),"ma_"+secrets.token_urlsafe(40)
            reply=await broker("pair",key=key)
            if not re.fullmatch("[A-F0-9]{12}",reply.get("pin","")):return PlainTextResponse("Try later",503)
            pending[sid]=(now+300,key)
            response=page(f"""<p>Apne private @Antigemrobot mein 5 minute ke andar ye bhejo:</p>
                <code>/muse enable {reply['pin']}</code><p>Confirmation milne ke baad:</p>
                <form method="post"><button name="action" value="finish">Key dikhao</button></form>""")
            response.set_cookie(cookie,sid,max_age=300,secure=True,httponly=True,samesite="strict")
            return response
        sid=request.cookies.get(cookie,"")
        if action!="finish" or sid not in pending:return PlainTextResponse("Expired",410)
        key=pending[sid][1]
        if not (await broker("check",key=key)).get("ok"):
            return page("""<p>Telegram approval pending.</p><form method="post">
                <button name="action" value="finish">Dobara check karo</button></form>""")
        if pending.pop(sid,None) is None:return PlainTextResponse("Expired",410)
        response=page(f"""<p>Sirf Muse ke Secure Credentials mein Bearer token field mein paste karo.
            Chat, Telegram aur screenshot mein share mat karo.</p>
            <textarea rows="3" readonly spellcheck="false" autocomplete="off">{key}</textarea>
            <p>Save karne ke baad page band karo. /muse off se control band hoga.</p>""")
        response.delete_cookie(cookie,secure=True,httponly=True,samesite="strict")
        return response

    async def ask(op,**args):
        return await broker("request",args={"op":op,**args})

    def output(data):
        jpeg=data.pop("jpeg",None)
        parts=[TextContent(type="text",text=json.dumps(data,ensure_ascii=False))]
        if jpeg:parts.append(ImageContent(type="image",mimeType="image/jpeg",data=jpeg))
        return CallToolResult(content=parts,isError="error" in data)

    @mcp.tool(annotations=READ)
    async def profile_check()->dict:
        """Read supported Chrome tabs and Google sign-in indicators directly. Omits email and credentials."""
        return await ask("profile")

    @mcp.tool(annotations=VIEW)
    async def vnc_screen()->CallToolResult:
        """Get a safe browser panel, view token and button coordinates directly. Not a raw desktop screenshot."""
        return output(await ask("overview"))

    @mcp.tool(annotations=ASK)
    async def vnc_full_screen()->dict:
        """Sensitive: request the entire desktop screenshot. Requires Telegram approval; use action_result."""
        return await ask("screen")

    @mcp.tool(annotations=ASK)
    async def vnc_click(view:str,x:int,y:int)->dict:
        """Click a listed safe panel button directly. Native clicks on full desktop views require approval."""
        return await ask("click",view=view,x=x,y=y)

    @mcp.tool(annotations=ASK)
    async def vnc_type(view:str,text:str)->dict:
        """Sensitive: ask to type up to 200 printable ASCII characters in a full view. No secrets or URLs."""
        return await ask("type",view=view,text=text)

    @mcp.tool(annotations=ASK)
    async def vnc_key(view:str,key:str)->dict:
        """On a safe panel scroll up/down if available using Page_Up or Page_Down. Raw desktop keys need approval."""
        return await ask("key",view=view,key=key)

    @mcp.tool(annotations=READ)
    async def video_projects()->dict:
        """List video projects linked to this chat directly."""
        return await ask("projects")

    @mcp.tool(annotations=READ)
    async def video_files(project:str)->dict:
        """List film, ast and muse_drafts Python files directly."""
        return await ask("files",project=project)

    @mcp.tool(annotations=READ)
    async def code_read(project:str,file:str,start:int=1)->dict:
        """Read up to 160 filtered lines of a listed Python file and get its revision directly."""
        return await ask("read",project=project,file=file,start=start)

    @mcp.tool(annotations=ASK)
    async def code_write(project:str,file:str,content:str,revision:str="new")->dict:
        """Save a Python draft directly in muse_drafts/name.py. Edits require the revision from code_read. No original changes or execution."""
        return await ask("draft",project=project,file=file,content=content,revision=revision)

    @mcp.tool(annotations=VIEW)
    async def action_result(id:str)->CallToolResult:
        """Retrieve this account's request after Telegram approval. A ready result can be retrieved once within two minutes."""
        return output(await broker("result",id=id))
    app=mcp.streamable_http_app()
    app.router.redirect_slashes=False
    return Boundary(Auth(app),host)

if __name__=="__main__":
    uvicorn.run(make(HOST.read_text().strip()),host="127.0.0.1",port=18765,access_log=False,
        proxy_headers=False,server_header=False,log_level="critical",ws="none",limit_concurrency=32)
