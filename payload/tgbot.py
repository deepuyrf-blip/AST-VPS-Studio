#!/usr/bin/env python3
import os, json, time, threading
import requests

with open('/root/.config/ast-studio.json') as f: CONFIG=json.load(f)
TOKEN = CONFIG['telegram']
OWNER = CONFIG['owner']
API = "https://api.telegram.org/bot" + TOKEN
OUTBOX = "/root/agent-outbox"
ROOTS = [OUTBOX]
def safe(path):
    return os.path.realpath(path).startswith(OUTBOX+'/') and not os.path.islink(path)
SENT_DB = "/root/.tgbot-sent.json"

def call(method, **params):
    try:
        return requests.post(f"{API}/{method}", data=params, timeout=60).json()
    except Exception as e:
        print("call err", method, type(e).__name__, flush=True); return {}

def send_text(chat, text, kb=None):
    p = dict(chat_id=chat, text=text, parse_mode="HTML", disable_web_page_preview=True)
    if kb: p["reply_markup"] = json.dumps(kb)
    return call("sendMessage", **p)

def unlink_safe(path):
    if not safe(path):raise ValueError("Only outbox files allowed")
    os.remove(path)

def human(n):
    for u in ["B","KB","MB","GB","TB"]:
        if n < 1024: return f"{n:.1f}{u}"
        n /= 1024
    return f"{n:.1f}PB"

def listing(path):
    path = os.path.realpath(path) if safe(path) else OUTBOX
    try:
        entries = sorted(os.scandir(path), key=lambda e: (not e.is_dir(), e.name.lower()))
    except Exception as e:
        return f"<b>{path}</b>\n\nError: {e}", None
    rows, buttons = [], []
    for e in entries[:40]:
        try:
            if e.is_dir():
                rows.append(f"DIR {e.name}/")
                buttons.append([{"text": f"DIR {e.name}", "callback_data": f"cd|{e.path}"}])
            else:
                sz = e.stat().st_size
                rows.append(f"{e.name} ({human(sz)})")
                if sz <= 48*1024*1024:
                    buttons.append([{"text": f"GET {e.name}", "callback_data": f"get|{e.path}"},
                                    {"text": "DEL", "callback_data": f"del|{e.path}"}])
                else:
                    buttons.append([{"text": f"DEL {e.name}", "callback_data": f"del|{e.path}"}])
        except Exception: continue
    nav = []
    if path != "/": nav.append({"text": "UP", "callback_data": f"cd|{os.path.dirname(path)}"})
    nav.append({"text": "HOME", "callback_data": "cd|/root"})
    nav.append({"text": "OUTBOX", "callback_data": f"cd|{OUTBOX}"})
    buttons.insert(0, nav)
    body = "\n".join(rows[:40]) if rows else "(khali)"
    return f"<b>{path}</b>\n{len(entries)} items\n\n{body}", {"inline_keyboard": buttons[:45]}

def send_file(chat, path):
    if not safe(path):return send_text(chat,"Only outbox files allowed")
    if not os.path.isfile(path): return send_text(chat, "File nahi mili: " + path)
    size = os.path.getsize(path)
    if size > 48*1024*1024:
        return send_text(chat, f"{human(size)} - Telegram bot limit 50MB. Path: <code>{path}</code>")
    try:
        with open(path, "rb") as f:
            r = requests.post(f"{API}/sendDocument",
                              data={"chat_id": chat, "caption": os.path.basename(path)[:200]},
                              files={"document": (os.path.basename(path), f)}, timeout=600)
        j = r.json()
        if not j.get("ok"): return send_text(chat, "Send fail: " + str(j.get("description","?")))
        return j
    except Exception as e:
        return send_text(chat, "File transfer failed: " + type(e).__name__)

BOT_USERS = {OWNER, *CONFIG.get('trusted',[])}

def handle(upd):
    if "callback_query" in upd:
        cq = upd["callback_query"]; chat = cq["message"]["chat"]["id"]; data = cq.get("data","")
        if chat not in BOT_USERS or cq.get("from", {}).get("id") != chat: return
        if data.startswith("mvc|"):
            import tgaction
            try:result=tgaction.decide(cq)
            except Exception:result="Denied or expired."
            call("answerCallbackQuery",callback_query_id=cq["id"],text=result)
            return
        if data.startswith("pick|"):
            import tgchoices
            try:
                result=tgchoices.choose(globals(),cq)
            except Exception as exc:
                print("choice error",type(exc).__name__,flush=True)
                result="Reply confirm nahi hua. AntiGem check karo."
            call("answerCallbackQuery",callback_query_id=cq["id"],text=result)
            return
        call("answerCallbackQuery", callback_query_id=cq["id"])
        act, _, val = data.partition("|")
        if act == "admin":
            import tgadmin
            threading.Thread(target=tgadmin.panel,args=(globals(),chat,val),daemon=True).start()
        elif act == "cd":
            t, kb = listing(val); send_text(chat, t, kb)
        elif act == "get":
            send_file(chat, val)
        elif act == "del":
            try:
                unlink_safe(val); send_text(chat, "Deleted: <code>" + val + "</code>")
            except Exception as e:
                send_text(chat, "Error: " + str(e))
        return
    msg = upd.get("message") or {}
    chat = (msg.get("chat") or {}).get("id")
    if not chat: return
    if chat not in BOT_USERS or msg.get("from", {}).get("id") != chat:
        send_text(chat, "Ye bot private hai."); return
    text = (msg.get("text") or "").strip()
    if text.startswith('/'):
        cmd,sep,rest=text.partition(' ')
        text=cmd.split('@',1)[0]+sep+rest
        msg=dict(msg,text=text)
    if text.lower().startswith('/muse'):
        import tgmuse
        tgmuse.handle(globals(),msg)
        return
    if msg.get('voice'):
        from vpsops.mobile import listen
        threading.Thread(target=listen,args=(globals(),chat,msg['voice']),daemon=True).start()
        return
    if text.lower().split('@')[0] in ('/panel','/vnc','/gpu','/render','/backup'):
        from vpsops.mobile import panel
        panel(globals(),chat)
        return
    if text.lower()=='/new' or text.lower().startswith('/chat '):
        import tgchat
        tgchat.enqueue(globals(),chat,text[6:].strip() if text.lower().startswith('/chat ') else text)
    elif text.lower()=="/chat":
        send_text(chat,"AI chat ON hai. Seedha message likho. Nayi chat ke liye /new.")
    elif text.lower()=="/admin":
        import tgadmin
        threading.Thread(target=tgadmin.panel,args=(globals(),chat),daemon=True).start()
    elif text.lower()=="/limit":
        try:
            with open("/root/.cache/oc-limit.txt") as report:
                if time.time()-os.fstat(report.fileno()).st_mtime > 180:
                    raise OSError()
                reply = report.read()
        except OSError:
            reply = "Fresh usage abhi available nahi hai. Ek minute baad /limit try karo."
        send_text(chat, reply)
    elif text in ("/start", "/help"):
        send_text(chat, "<b>AntiGem AI chat</b>\nText ya voice note (2 min tak) bhejo, AI text mein jawab dega.\n"
                        "/panel - HTTPS, noVNC, GPU, render aur backup\n"
                        "/new - nayi chat\n/chat - AI chat\n"
                        "/admin - VPS health aur repair\n/muse - Muse connector\n"
                        "/limit - OpenAI usage aur reset time\n"
                        "/file - browse + download + delete\n"
                        "/send &lt;path&gt; - send a file\n"
                        "/del &lt;path&gt; - delete a file\n"
                        "/outbox - files the agent sent\n\n"
                        "Agent jab <code>/root/agent-outbox</code> me file daale, "
                        "wo khud yahan aa jayegi.")
        if text == "/start":
            commands = [dict(command=c, description=d) for c,d in (
                ("panel","Private dashboard, noVNC, GPU aur render"),
                ("chat","AI chat"), ("new","Nayi chat"),
                ("admin","VPS health aur repair"),("muse","Muse connector"),
                ("limit","OpenAI usage aur reset time"), ("help","Bot commands"),
                ("file","Browse files"), ("outbox","Outbox files"),
                ("send","Send file by path"), ("del","Delete file by path"))]
            call("setMyCommands", scope=json.dumps({"type":"chat","chat_id":chat}),
                 commands=json.dumps(commands))
    elif text.startswith("/file"):
        arg = text[5:].strip() or OUTBOX
        t, kb = listing(arg); send_text(chat, t, kb)
    elif text.startswith("/outbox"):
        t, kb = listing(OUTBOX); send_text(chat, t, kb)
    elif text.startswith("/send"):
        p = text[5:].strip()
        if p: send_file(chat, p)
        else: send_text(chat, "Usage: /send /root/agent-outbox/video.mp4")
    elif text.startswith("/del"):
        p = text[4:].strip()
        try:
            unlink_safe(p); send_text(chat, "Deleted: <code>" + p + "</code>")
        except Exception as e:
            send_text(chat, "Error: " + str(e))
    else:
        import tgchoices
        try:
            reply=tgchoices.feedback(globals(),chat,text,msg.get('reply_to_message',{}).get('message_id'))
        except Exception as e:
            print('feedback',type(e).__name__,flush=True)
            reply='Jawab confirm nahi hua. AntiGem check karo.'
        if reply is None:
            import tgchat
            tgchat.enqueue(globals(),chat,text)
        else:
            send_text(chat,reply)

def outbox_watcher():
    sent = {}
    try: sent = json.load(open(SENT_DB))
    except Exception: pass
    while True:
        try:
            for name in os.listdir(OUTBOX):
                p = os.path.join(OUTBOX, name)
                if not os.path.isfile(p): continue
                key = p + ":" + str(os.path.getsize(p))
                if key in sent: continue
                send_file(OWNER, p)
                sent[key] = time.time()
                json.dump(sent, open(SENT_DB, "w"))
        except Exception as e:
            print("watch err", e, flush=True)
        time.sleep(15)

def main():
    print("bot up", flush=True)
    import tgaction
    tgaction.start(globals())
    threading.Thread(target=outbox_watcher, daemon=True).start()
    offset = 0
    while True:
        try:
            r = requests.get(f"{API}/getUpdates", params={"offset": offset, "timeout": 30}, timeout=60).json()
            for upd in r.get("result", []):
                offset = upd["update_id"] + 1
                try: handle(upd)
                except Exception as e: print("handle err", type(e).__name__, flush=True)
        except Exception as e:
            print("poll err", type(e).__name__, flush=True); time.sleep(5)

if __name__ == "__main__":
    main()
