"""Owner-side broker. Only fixed, bounded project and navigation actions can run directly."""
import ast, base64, grp, hashlib, html, io, json, os, pwd, re, secrets
import socket, socketserver, stat, struct, sys, tempfile, threading, time
from pathlib import Path
sys.path.append("/root/.local/share/video-muse/desktop")
import muse_navigation as nav

BASE = Path("/root/.local/state/video-muse")
STATE = BASE / "actions"
SLOTS = BASE / "slots.json"
PROJECTS = Path("/root/roblox-shorts-blender")
HOST = Path("/run/muse-action-front/host")
SOCK = Path("/run/muse-broker/control")
LOCK = threading.RLock()
PAIR, JOBS, VIEWS, LAST = {}, {}, {}, {}
TRAFFIC = {}
KNOWN_PROJECTS = frozenset()
ROUTINE = {"projects","files","read","draft","overview","profile"}
KEYS = ("Return", "Escape", "Tab", "BackSpace", "Left", "Right", "Up", "Down", "Home", "End", "Page_Up", "Page_Down", "space")
PATTERN = re.compile(r"voice-[a-f0-9]{8}-v[0-9]{2}")
PRIVATE = re.compile(r"(?i)password|passwd|bearer|api[_ -]?key|auth[_ -]?token|secret|cookie|https?://|/root/|ses_[a-z0-9]+|[\w.-]+@[\w.-]+\.\w+|(?:\d{1,3}\.){3}\d{1,3}|[a-z0-9_-]{40,}")
PRIVATE_CODE = re.compile(r"(?i)\b(?:token|login|credential[s]?|session_id|otp|private_key|access_key|authorization|passwd|pwd|pin_code|chat_id|vnc)\b|[\w-]*_(?:token|password|secret|api_key)\b|(?:\d[\s-]?){10,}|/(?:etc|home|run|proc|var/lib)/|-----BEGIN .*KEY")
POLICY = ("Profile status, safe tab navigation, video code aur drafts seedhe milenge. "
          "Poora desktop, raw clicks, typing aur sensitive actions par approval lagega.")

def require(test):
    if not test:
        raise ValueError("Rejected")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def host():
    h = HOST.read_text().strip()
    require(re.fullmatch(r"[a-z0-9-]{6,63}\.trycloudflare\.com", h))
    return h

def owners():
    users = json.loads(SLOTS.read_text())
    return {s:int(i) for i,s in users.items() if s in ("one","two") and int(i) in BOT["BOT_USERS"]}

def owner(key):
    require(re.fullmatch(r"ma_[a-zA-Z0-9_-]{54}",key))
    for slot in owners():
        grant = STATE / slot
        if not grant.is_file():
            continue
        doc = json.loads(grant.read_text())
        if (doc["host"] == host() and doc["until"] > time.time() and
                secrets.compare_digest(doc["hash"],digest(key.encode()))):
            return slot
    raise ValueError("No access")

def off(slot):
    with LOCK:
        require(slot in ("one","two"))
        (STATE / slot).unlink(missing_ok=True)
        VIEWS.pop(slot,None)
        nav.VIEWS.pop(slot,None)
        LAST.pop(slot,None)
        TRAFFIC.pop(slot,None)
        for rid,j in list(JOBS.items()):
            if j["slot"] == slot:
                JOBS.pop(rid)

def info():
    url = "https://" + host()
    return ("<b>Muse mein alag connector jodo. Video Updates ko rehne do.</b>\n\n"
            "<code>Add a separate custom connector Video Control at " + url + "/mcp using Streamable HTTP and "
            "static Bearer token via Secure Credentials. Never request secrets in chat. List tools only, then wait for me. "
            "Use profile_check and vnc_screen for routine checks. Only wait for Telegram if pending=true.</code>\n\n"
            "Browser mein kholo: " + url + "/pair\n"
            "Apni request ka code yahin bhejo. Key sirf Muse ke secure Bearer token field mein daalo.\n\n"
            + POLICY + " Desktop par private tabs pehle chhupa lo. "
            "Code drafts alag save honge. Access 24 ghante tak. /muse off se turant band karo.")

def command(slot,text):
    with LOCK:
        require(slot in owners())
        if text == "control":
            return info()
        if text == "off":
            off(slot)
            return "Tumhara desktop aur code access band hai. Video Updates alag se chalta rahega."
        if text == "access":
            g = STATE / slot
            if g.exists():
                doc = json.loads(g.read_text())
                if doc["host"] == host() and doc["until"] > time.time():
                    return "Video Control enabled. "+POLICY+" /muse off se band karo."
            return "Video Control band hai. /muse control se connect karo."
        code = text.split()[-1].upper()
        pair = PAIR.pop(code,None)
        if not pair or pair["until"] < time.time() or pair["host"] != host():
            return "Code invalid ya expire ho gaya. /muse control se naya code lo."
        off(slot)
        pair["until"] = int(time.time())+86400
        with tempfile.NamedTemporaryFile(mode="w",dir=STATE,delete=False) as f:
            json.dump(pair,f)
        os.replace(f.name, STATE / slot)
        return "Video Control approved. Usi page par Key dikhao dabao. "+POLICY+" /muse off"

def linked_projects():
    """Only this conversation's existing films and its explicitly linked productions."""
    names=set(KNOWN_PROJECTS)
    if (BASE/"handoff.json").is_file():
        handoff=json.loads((BASE/"handoff.json").read_bytes())
        for event in reversed(handoff["events"]):
            if event.get("stage") in ("coding","coded","stopped"):break
            if PATTERN.fullmatch(event.get("project","")):
                names.add(event["project"])
                break
    return names

def project(name):
    require(PATTERN.fullmatch(name) and name in linked_projects())
    p = PROJECTS / name
    require(p.resolve() == p and p.is_dir())
    return p

def source(a):
    p = project(a["project"])
    require(re.fullmatch(r"(?:film|ast|muse_drafts)/[A-Za-z][A-Za-z0-9_]{0,60}\.py",a["file"]))
    f = p / a["file"]
    require(f.resolve() == f and not f.is_symlink() and not f.parent.is_symlink())
    if not f.exists():
        return f,b""
    meta = f.stat()
    require(stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1 and meta.st_size <= 160000)
    return f,f.read_bytes()

def code(a):
    op = a["op"]
    if op == "projects":
        allowed=linked_projects()
        return {"projects":sorted(x.name for x in PROJECTS.iterdir() if x.name in allowed
                                  and x.is_dir() and not x.is_symlink())[:50]}
    if op == "files":
        p = project(a["project"])
        return {"files":[str(x.relative_to(p)) for d in ("film","ast","muse_drafts")
                         if not (p/d).is_symlink() for x in sorted((p/d).glob("*.py"))
                         if not x.is_symlink() and x.is_file() and x.stat().st_nlink==1
                         and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,60}\.py",x.name)
                         and not PRIVATE.search(x.name) and not PRIVATE_CODE.search(x.stem)][:300]}
    require(not PRIVATE.search(a["file"]) and not PRIVATE_CODE.search(Path(a["file"]).stem))
    path,old = source(a)
    sha = digest(old) if path.exists() else "new"
    if op == "read":
        require(path.exists())
        lines = old.decode().splitlines(keepends=True)
        start = a["start"] - 1
        # Redact complete multi-line strings and assignments if any line looks private.
        private={i for i,line in enumerate(lines,1) if PRIVATE.search(line) or PRIVATE_CODE.search(line)}
        if private:
            for node in ast.walk(ast.parse(old.decode())):
                if isinstance(node,(ast.Assign,ast.AnnAssign,ast.Constant,ast.JoinedStr,ast.Call)):
                    block=range(node.lineno,node.end_lineno+1)
                    if not private.isdisjoint(block):
                        private.update(block)
        chunk = lines[start:start+160]
        text = "".join("# [private line removed]\n" if i in private else line
                       for i,line in enumerate(chunk,start+1))
        return {"text":text,"revision":sha,"lines":len(lines),"start":start+1}
    require(op=="draft" and path.parent.name=="muse_drafts" and sha == a["revision"])
    new = a["content"].encode()
    ast.parse(new.decode())
    require(not PRIVATE_CODE.search(new.decode()))
    path.parent.mkdir(mode=0o700,exist_ok=True)
    require(path.parent.resolve()==path.parent and not path.is_symlink())
    require(path.exists() or sum(1 for _ in path.parent.iterdir()) < 100)
    if old:
        with tempfile.NamedTemporaryFile(dir=BASE/"revisions",prefix="draft-",delete=False) as f:
            f.write(old)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(new)
    os.replace(f.name,path)
    return {"draft":a["file"],"revision":digest(new),"executed":False}

def desktop(slot,a):
    from Xlib import display,X,XK
    from Xlib.ext import xtest
    from PIL import Image
    x=display.Display(":1")
    try:
        root=x.screen().root
        geo=root.get_geometry()
        size=(geo.width,geo.height)
        focus=x.get_input_focus().focus
        fid=getattr(focus,"id",focus)
        op=a["op"]
        if op=="screen":
            raw=root.get_image(0,0,*size,X.ZPixmap,0xffffffff)
            im=Image.frombytes("RGB",size,raw.data,"raw","BGRX")
            buf=io.BytesIO()
            im.save(buf,"JPEG",quality=84)
            view=secrets.token_hex(8)
            nav.VIEWS.pop(slot,None)
            VIEWS[slot]=(view,time.monotonic(),fid,size)
            return {"view":view,"size":size,"jpeg":base64.b64encode(buf.getvalue()).decode()}
        view,at,last,oldsize=VIEWS.pop(slot)
        require(view==a["view"] and time.monotonic()-at<180 and last==fid and oldsize==size)
        if op=="click":
            require(0<=a["x"]<size[0] and 0<=a["y"]<size[1])
            xtest.fake_input(x,X.MotionNotify,x=a["x"],y=a["y"])
            for ev in (X.ButtonPress,X.ButtonRelease):
                xtest.fake_input(x,ev,1)
        else:
            require(op in ("type","key") and hasattr(focus,"get_wm_class"))
            node=focus
            labels=[]
            for _ in range(10):
                labels.extend(node.get_wm_class() or ())
                if node.id==root.id:break
                node=node.query_tree().parent
            require(labels and not re.search(r"term|console|xmessage|pinentry|password|keyring|keepass|run-dialog|launcher", " ".join(labels),re.I))
            syms=[ord(c) for c in a["text"]] if op=="type" else [XK.string_to_keysym(a["key"])]
            strokes=[next((k,i) for k,i in x.keysym_to_keycodes(s) if i in (0,1)) for s in syms]
            shift=x.keysym_to_keycode(XK.string_to_keysym("Shift_L"))
            require(not root.query_pointer().mask & (X.ControlMask|X.Mod1Mask|X.Mod4Mask|X.ShiftMask|X.LockMask))
            for k,upper in strokes:
                if upper:xtest.fake_input(x,X.KeyPress,shift)
                xtest.fake_input(x,X.KeyPress,k)
                xtest.fake_input(x,X.KeyRelease,k)
                if upper:xtest.fake_input(x,X.KeyRelease,shift)
        x.sync()
        VIEWS.clear()
        nav.VIEWS.clear()
        return {"done":True,"new_screenshot_required":True}
    finally:
        x.close()

def describe(slot,a):
    op=a["op"]
    fields={"screen":[],"click":["view","x","y"],"type":["view","text"],"key":["view","key"],
            "projects":[],"files":["project"],"read":["project","file","start"],
            "draft":["project","file","content","revision"]}
    require(set(a)=={"op",*fields[op]})
    if op=="screen":
        return "Poore existing VNC desktop ka screenshot Muse ko bhejna hai. Pehle private tabs aur passwords chhupa lo."
    if op in ("click","type","key"):
        view,at,_,size=VIEWS[slot]
        require(view==a["view"] and time.monotonic()-at<180)
        if op=="click":
            require(all(type(a[k]) is int and 0<=a[k]<s for k,s in zip(("x","y"),size)))
            return "VNC left click: x=%d, y=%d. Pehle target check karo."%(a["x"],a["y"])
        if op=="key":
            require(a["key"] in KEYS)
            return "VNC key: "+a["key"]
        require(re.fullmatch(r"[ -~]{1,200}",a["text"]) and not PRIVATE.search(a["text"]))
        return "VNC mein ye text type hoga: "+repr(a["text"])
    if op=="projects":return "Video project names Muse ko dene hain."
    name=a["project"]
    require(PATTERN.fullmatch(name))
    if op=="files":return "Python file names share karo: "+name
    require(re.fullmatch(r"(?:film|ast|muse_drafts)/[A-Za-z][A-Za-z0-9_]{0,60}\.py",a["file"]))
    label=name+"/"+a["file"]
    if op=="read":
        require(type(a["start"]) is int and 1<=a["start"]<=100000)
        return "Code share karo: %s, line %d se 160 lines tak."%(label,a["start"])
    require(a["file"].startswith("muse_drafts/") and 1<=len(a["content"].encode())<=32000 and
            re.fullmatch(r"new|[a-f0-9]{64}",a["revision"]))
    return ("Naya draft: " if a["revision"]=="new" else "Draft replace karo: ")+label+" (%d chars). Run nahi hoga."%len(a["content"])

def clean():
    for table in (PAIR,JOBS):
        for k,r in list(table.items()):
            if r["until"]<time.time():table.pop(k)

def direct(slot,a):
    """No generic click, key, shell, arbitrary URL or desktop capture in this branch."""
    op=a["op"]
    now=time.monotonic()
    window=[item for item in TRAFFIC.get(slot,[]) if now-item[0]<60]
    if len(window)>=80 or (op=="draft" and sum(k=="draft" for _,k in window)>=10):
        return {"error":"Routine request limit reached. Try again in one minute."}
    TRAFFIC[slot]=window+[(now,op)]
    try:
        if op in ("projects","files","read","draft"):
            describe(slot,a)
            return code(a)
        if op=="profile" and set(a)=={"op"}:
            return nav.summary(nav.tabs())
        if op=="overview" and set(a)=={"op"}:
            VIEWS.pop(slot,None)
            return nav.overview(slot)
        if ((op=="click" and set(a)=={"op","view","x","y"}) or
            (op=="key" and set(a)=={"op","view","key"})):
            result=nav.navigate(slot,a)
            if result.get("done") and result["action"]!="refresh":
                VIEWS.clear()
                nav.VIEWS.clear()
            return result
        return {"error":"Only listed browser controls are available in the safe view."}
    except (SyntaxError,UnicodeError):
        return {"error":"Python source could not be checked. No draft was saved."}
    except Exception:
        return {"error":"Request unavailable or outside the permitted scope. Refresh the file or safe view."}

def process(body):
    with LOCK:
        clean()
        key=body["key"]
        require(re.fullmatch("ma_[A-Za-z0-9_-]{54}",key))
        action=body["action"]
        if action=="pair":
            require(len(PAIR)<32)
            pin=secrets.token_hex(6).upper()
            PAIR[pin]={"hash":digest(key.encode()),"host":host(),"until":time.time()+300}
            return {"pin":pin}
        slot=owner(key)
        if action=="check":return {"ok":True}
        if action=="result":
            rid=body["id"]
            j=JOBS[rid]
            require(j["slot"]==slot)
            if "result" not in j:return {"pending":True,"id":rid}
            JOBS.pop(rid)
            return j["result"]
        require(action=="request")
        a=body["args"]
        if a["op"] in ROUTINE or str(a.get("view","")).startswith("safe_"):
            return direct(slot,a)
        desc=describe(slot,a)
        for rid,j in JOBS.items():
            if j["slot"]==slot and "result" not in j:
                if j["args"]==a:return {"pending":True,"id":rid,"message":"Already awaiting Telegram approval."}
                return {"error":"Another sensitive request is pending. Resolve it first."}
        require(time.time()-LAST.get(slot,0)>3 and len(JOBS)<12)
        LAST[slot]=time.time()
        rid=secrets.token_hex(12)
        JOBS[rid]={"slot":slot,"args":a,"until":time.time()+120,"hash":digest(key.encode())}
        uid=owners()[slot]
    kb={"inline_keyboard":[[{"text":"Approve once","callback_data":"mvc|yes|"+rid},
                             {"text":"Reject","callback_data":"mvc|no|"+rid}]]}
    reply=BOT["send_text"](uid,"<b>Muse · 1 request · 2 min</b>\n"+html.escape(desc)+
                 "\nSirf apni request approve karo. CAPTCHA, login ya sensitive action reject karo.",kb)
    if not reply.get("ok"):
        with LOCK:JOBS.pop(rid,None)
        return {"error":"Telegram unavailable"}
    return {"pending":True,"id":rid,"message":"Wait for Telegram approval. Use action_result with this id."}

def decide(cq):
    msg=cq["message"]
    uid=cq["from"]["id"]
    require(msg["chat"]["type"]=="private" and msg["chat"]["id"]==uid)
    _,answer,rid=cq["data"].split("|")
    with LOCK:
        clean()
        j=JOBS.get(rid)
        if not j or "result" in j:return "Already handled or expired."
        slot=j["slot"]
        require(owners()[slot]==uid)
        doc=json.loads((STATE/slot).read_text())
        require(doc["hash"]==j["hash"] and doc["until"]>time.time() and doc["host"]==host())
        j["result"]={"rejected":True}
        if answer!="yes":return "Rejected."
        try:
            a=j["args"]
            describe(slot,a)
            j["result"]=desktop(slot,a) if a["op"] in ("screen","click","type","key") else code(a)
            j["until"]=time.time()+120
            return "Approved once. Muse can fetch the result."
        except Exception:
            j["result"]={"error":"Request failed or changed. Recheck the view, file or draft."}
            return "Action failed. Refresh and retry."

class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(8)
        try:
            uid=struct.unpack("3i",self.request.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]
            require(uid==pwd.getpwnam("muse-action").pw_uid)
            result=process(json.loads(self.rfile.readline(200000)))
        except Exception:
            result={"error":"Not authorized, expired or invalid request."}
        self.wfile.write(json.dumps(result).encode()+b"\n")

def start(bot):
    global BOT
    BOT=bot
    gid=grp.getgrnam("muse-action").gr_gid
    SOCK.parent.mkdir(mode=0o750,exist_ok=True)
    os.chown(SOCK.parent,0,gid)
    SOCK.unlink(missing_ok=True)
    server=socketserver.ThreadingUnixStreamServer(str(SOCK),Handler)
    os.chown(SOCK,0,gid)
    os.chmod(SOCK,0o660)
    def serve():
        while True:
            server.handle_request()
            with LOCK:clean()
    server.timeout=10
    threading.Thread(target=serve,daemon=True).start()
