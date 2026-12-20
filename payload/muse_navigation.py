"""Small, read-only browser overview and fixed navigation controls for Video Control.

No remote URLs, selector strings, script, key presses or native pixel clicks are
accepted here. The drawing is a control panel, never a capture of the desktop.
"""
import base64
import io
import json
import re
import secrets
import time
from urllib.parse import parse_qs, urlsplit

INDEX = "http://127.0.0.1:9222/json/list"
SITES = {
    "myaccount.google.com": ("Google profile", r"/(?:u/\d{1,2}/)?(?:personal-info|intro)?/?"),
    "colab.research.google.com": ("Colab", r"/(?:drive/[a-zA-Z0-9_-]+|notebooks/[a-zA-Z0-9_./-]+)?"),
    "studio.youtube.com": ("YouTube Studio", r"/(?:channel/[a-zA-Z0-9_-]+(?:/analytics(?:/[a-zA-Z0-9_-]+)*)?)?/?"),
    "www.youtube.com": ("YouTube channel", r"/(?:@[a-zA-Z0-9_.-]+|channel/[a-zA-Z0-9_-]+)(?:/videos|/shorts|/about)?/?"),
}
SCROLL = {"Page_Up": -1, "Page_Down": 1, "Up": -1, "Down": 1}
VIEWS = {}
TTL = 180

# Isolated world: do not read input values, page text, account identifiers, links
# from the DOM, notebook cells, page titles, or cookies. Only booleans leave it.
PROBE = """(() => {
    const shown = s => Array.from(document.querySelectorAll(s)).some(e=>e.getClientRects().length);
    return {
        focused:document.hasFocus() && document.visibilityState==='visible',
        visible:document.visibilityState==='visible',
        ready:document.readyState==='complete',
        blocked:shown('input[type=password],input[autocomplete=one-time-code],dialog[open],[role=dialog],[role=alertdialog],iframe[src*="recaptcha"]'),
        profile:!!document.querySelector('a[href*="SignOutOptions"],a[aria-label^="Google Account:"],a[href*="accounts.google.com/SignOut"]'),
        login:shown('a[href*="ServiceLogin"]'),
        basic:!!document.querySelector('a[href*="personal-info"]'),
        up:window.scrollY > 0,
        down:document.documentElement.scrollHeight > innerHeight + window.scrollY + 2
    };
})()"""


def site(url):
    u = urlsplit(url)
    entry = SITES.get(u.netloc)
    if u.scheme != "https" or not entry or not re.fullmatch(entry[1], u.path):
        return None
    if re.search(r"(?i)password|oauth|token|signin|challenge|verification|recovery|captcha|consent|redirect|continue=", u.query + u.fragment):
        return None
    return entry[0]


def profile_destination(url, state):
    """Only two Google profile landing pages. Never follow a link supplied by the page."""
    if site(url)!="Google profile" or not state["profile"] or state["login"] or not state["ready"]:
        return None
    u=urlsplit(url)
    account=re.fullmatch(r"/(u/\d{1,2}/)?(personal-info|intro)?/?",u.path)
    if not account:
        return None
    base="https://myaccount.google.com/"+(account.group(1) or "")
    query=parse_qs(u.query,keep_blank_values=True).get("authuser",[])
    if query and (len(query)!=1 or not re.fullmatch(r"\d{1,2}",query[0])):
        return None
    suffix="?authuser="+query[0] if query else ""
    if account.group(2)=="personal-info":
        return "Profile overview",base+suffix
    if state["basic"]:
        return "Basic profile",base+"personal-info"+suffix
    return None


class Page:
    def __init__(self, target):
        import websocket
        if not re.fullmatch(r"[A-F0-9]{32}", target):
            raise ValueError("Invalid browser target")
        self.ws = websocket.create_connection(
            "ws://127.0.0.1:9222/devtools/page/" + target, suppress_origin=True, timeout=1.2)
        self.seq = 0

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.ws.close(timeout=0.15)

    def call(self, method, **params):
        self.seq += 1
        self.ws.send(json.dumps({"id":self.seq, "method":method, "params":params}))
        for _ in range(12):
            data = json.loads(self.ws.recv())
            if data.get("id") == self.seq:
                if "error" in data:
                    break
                return data["result"]
        raise ValueError("Browser changed")

    def probe(self):
        frame = self.call("Page.getFrameTree")["frameTree"]["frame"]
        label = site(frame["url"])
        if not label:
            raise ValueError("Unsupported page")
        self.context = self.call("Page.createIsolatedWorld", frameId=frame["id"],
                                 worldName="video-control-overview")["executionContextId"]
        state = self.evaluate(PROBE)
        if not all(type(state[k]) is bool for k in ("focused","visible","ready","blocked","login","profile","up","down","basic")):
            raise ValueError("Unknown browser state")
        self.destination = profile_destination(frame["url"],state)
        state["profile_link"] = self.destination[0] if self.destination else None
        state["basic_page"] = label=="Google profile" and "personal-info" in urlsplit(frame["url"]).path
        return label, frame["loaderId"], state

    def evaluate(self, script):
        return self.call("Runtime.evaluate", expression=script, contextId=self.context, returnByValue=True,
                         timeout=700, silent=True)["result"]["value"]


def tabs():
    import requests
    import websocket
    with requests.Session() as client:
        client.trust_env = False
        res = client.get(INDEX, timeout=1, allow_redirects=False)
        if res.status_code != 200:
            raise ValueError("Browser unavailable")
        targets = res.json()
    rows = []
    for entry in targets:
        if len(rows) >= 6:
            break
        if entry.get("type") != "page" or not site(entry.get("url","")):
            continue
        try:
            with Page(entry["id"]) as page:
                label, loader, state = page.probe()
            if not state["blocked"]:
                rows.append((entry["id"], label, loader, state))
        except (OSError, KeyError, TypeError, ValueError, websocket.WebSocketException):
            continue
    return rows


def summary(rows):
    items = []
    for i, (_, label, _, state) in enumerate(rows):
        sign = "unknown"
        if state["ready"] and state["profile"] and not state["login"]:
            sign = "signed in"
        elif state["ready"] and state["login"] and not state["profile"]:
            sign = "sign-in prompt"
        items.append({"tab":i+1, "page":"Basic profile" if state.get("basic_page") else label,
                      "active":state["focused"], "account":sign})
    return {"tabs":items, "privacy":"Only supported tabs and sign-in indicators. No names, email, account settings or notebook contents."}


def canvas(tabs_info, buttons):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB",(960,640),"#eef3f8")
    draw = ImageDraw.Draw(im)
    def font(size,bold=False):
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf",size)
    draw.rectangle((0,0,960,93),fill="#142a43")
    draw.text((30,16),"Video Control  /  Safe browser view",fill="white",font=font(28,True))
    draw.text((30,57),"Live tab status and navigation only. Private desktop content is hidden.",fill="#c9dceb",font=font(16))
    for i, item in enumerate(tabs_info):
        y = 112+65*i
        draw.rectangle((25,y,935,y+56),fill="white")
        draw.text((40,y+16),f'{i+1}.  {item["page"]}',fill="#142a43",font=font(18,True))
        draw.text((325,y+16),item["account"],fill="#156859",font=font(18))
        if item["active"]:
            draw.text((570,y+17),"Active",fill="#146354",font=font(16,True))
    if not tabs_info:
        draw.text((35,135),"No supported tab is available.",fill="#142a43",font=font(22))
    for b in buttons:
        x,y=b["x"],b["y"]
        draw.rectangle((x-100,y-21,x+100,y+21),fill="#145e59")
        draw.text((x-86,y-12),b["label"],font=font(17,True),fill="white")
    draw.text((30,601),"Click a labelled control only. Coordinates refer to this panel, not the raw desktop.",font=font(16),fill="#35506d")
    buf=io.BytesIO()
    im.save(buf,"JPEG",quality=88)
    return base64.b64encode(buf.getvalue()).decode()


def overview(slot):
    rows=tabs()
    data=summary(rows)
    buttons=[]
    targets={}
    def add(x,y,label,op,row=None):
        buttons.append({"x":x,"y":y,"label":label})
        targets[(x,y)]=(op,row)
    for i,row in enumerate(rows):
        add(813,140+65*i,"Focus tab "+str(i+1),"focus",row[:3])
        state=row[3]
        if state["focused"]:
            if state["up"]:add(380,546,"Scroll up","up",row[:3])
            if state["down"]:add(620,546,"Scroll down","down",row[:3])
            if state.get("profile_link"):add(850,546,state["profile_link"],"profile",row[:3])
    add(135,546,"Refresh status","refresh")
    view="safe_"+secrets.token_hex(10)
    VIEWS[slot]=(view,time.monotonic(),targets)
    return {**data, "view":view,"kind":"safe browser panel","size":[960,640],
            "buttons":buttons,"jpeg":canvas(data["tabs"],buttons)}


def navigate(slot,args):
    view,created,targets=VIEWS[slot]
    if view!=args["view"] or not 0<=time.monotonic()-created<TTL:
        raise ValueError("Expired view")
    if args["op"]=="click":
        x,y=args["x"],args["y"]
        if type(x) is not int or type(y) is not int:
            raise ValueError("Invalid coordinates")
        matched=[v for (bx,by),v in targets.items() if abs(x-bx)<=100 and abs(y-by)<=21]
    elif args["op"]=="key" and args["key"] in SCROLL:
        op="up" if SCROLL[args["key"]]<0 else "down"
        matched=[v for v in targets.values() if v[0]==op]
    else:
        matched=[]
    if len(matched)!=1:
        return {"error":"This is a protected view. Use only listed buttons. For other desktop actions request vnc_full_screen."}
    op,row=matched[0]
    VIEWS.pop(slot,None)
    if op!="refresh":
        target,label,loader=row
        with Page(target) as page:
            current,doc,state=page.probe()
            if current!=label or doc!=loader or state["blocked"]:
                raise ValueError("Page changed")
            if op=="focus":
                page.call("Page.bringToFront")
            elif op=="profile" and state["focused"] and page.destination:
                result=page.call("Page.navigate",url=page.destination[1])
                if "errorText" in result:
                    raise ValueError("Page unavailable")
            elif state["focused"] and op in ("up","down") and state[op]:
                page.evaluate("window.scrollBy(0,-500); true" if op=="up" else "window.scrollBy(0,500); true")
            else:
                raise ValueError("Target changed")
    return {"done":True,"action":op,"new_view_required":True}
