"""Private, no-model Telegram control for the linked video feed."""
import html
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time

SLOTS = Path("/root/.local/state/video-muse/slots.json")
GRANTS = Path("/var/lib/muse-link/grants")
PENDING = Path("/run/muse-link")
HOST = Path("/run/muse-front/host")
FEED = Path("/var/lib/muse-link/feed/view.json")
COMMAND = re.compile(r"^/muse(?:@antigemrobot)?(?:\s+(url|status|local|history|memory|help|check|revoke|approve\s+[a-f0-9]{12}))?$", re.I)
HELP = ("/muse — Muse app ke liye link\n"
        "/muse control — browser, video code aur drafts\n"
        "/muse access — control status\n"
        "/muse off — apna control band karo\n"
        "/muse key — secure Bearer token se connect karo\n"
        "/muse status — last video update\n"
        "/muse history — is chat ke video milestones\n"
        "/muse memory — saved video notes\n"
        "/muse check — Muse ka connection check karo\n"
        "/muse revoke — apne Muse connection ka access hatao\n"
        "In commands se GPT call nahi hota.")


def link():
    host = HOST.read_text().strip()
    if not re.fullmatch(r"[a-z0-9-]{6,63}\.trycloudflare\.com", host) or not PENDING.is_dir():
        raise ValueError("Service unavailable")
    url = "https://" + host + "/mcp"
    return ("<b>Muse app mein ye message paste karo:</b>\n\n"
            "<code>Create a custom connector named Video Updates for " + url +
            " using Streamable HTTP and OAuth with PKCE. If needed, use public client ID muse, "
            "no client secret. Open secure sign-in. After connecting, call video_status and reply in Roman Hinglish.</code>\n\n"
            "<b>MCP URL:</b> <code>" + url + "</code>\n\n"
            "1. Muse mein Connect dabao. Client ID maange to <code>muse</code> likho, secret khaali rakho.\n"
            "2. Address upar wale URL se milao. Khud khole page ki <code>/muse approve …</code> command "
            "5 minute ke andar yahin bhejo. Kisi aur ka code approve mat karo.\n"
            "3. Usi page par <b>Continue to Muse</b> dabao. Phir yahan /muse check bhejo.\n\n"
            "Muse sirf isi chat ke video updates, chuni hui history aur video memory padh sakta hai. "
            "Har account ka alag approval, 30 din tak. Tunnel restart par /muse se naya URL lo.\n\n"
            "/muse key — OAuth fail ho to secure token\n/muse status — bina GPT ke update\n/muse revoke — apna access hatao\n/muse help — sab commands")


def key_help():
    host = HOST.read_text().strip()
    if not re.fullmatch(r"[a-z0-9-]{6,63}\.trycloudflare\.com", host) or not PENDING.is_dir():
        raise ValueError("Service unavailable")
    base = "https://" + host
    return ("<b>Muse mein ye message paste karo:</b>\n\n"
            "<code>Create a new custom connector Video Updates Key for " + base + "/mcp "
            "using Streamable HTTP with a static Bearer token. Use the secure credentials form, "
            "not OAuth. Never ask for the token in chat. After setup call video_status.</code>\n\n"
            "1. Secure form khulne par apne browser mein ye page kholo:\n" + base + "/pair\n"
            "2. Telegram se verify karo dabao. Page ki approval command yahin bhejo. "
            "Sirf apna code approve karo. Purana connection replace hoga.\n"
            "3. Usi page par Key dikhao dabao. Key sirf Muse ke secure Bearer token field mein paste karo. "
            "Chat ya screenshot mein mat bhejna.\n"
            "4. Muse se video_status chalao, phir /muse check bhejo.\n\n"
            "Read-only, 30 din tak ya service restart tak. Hatane ke liye /muse revoke.")


def connection(slot):
    grant = GRANTS / slot
    if not grant.is_file() or time.time() - grant.stat().st_mtime >= 30 * 86400:
        return "Muse ka active approval nahi hai. Connect karne ke liye /muse bhejo."
    since = grant.stat().st_mtime_ns

    def marker(prefix):
        try:
            meta = (PENDING / (prefix + "-" + slot)).lstat()
        except OSError:
            return None
        if stat.S_ISREG(meta.st_mode) and meta.st_mtime_ns >= since:
            return meta.st_mtime
    if not marker("connected"):
        if marker("issued"):
            return "Key ban gayi. Muse ke secure form mein save karke video_status chalao. Abhi pehli request confirm nahi hui."
        return ("Connection abhi confirm nahi hua. Agar abhi approve kiya hai to usi page par "
                "Continue to Muse dabao. Warna /muse se dobara connect karo.")
    last = marker("read")
    if not last:
        return "Sign-in ho gaya. Muse mein bolo: Video Updates se video_status check karo."
    stamp = datetime.fromtimestamp(last, timezone(timedelta(hours=5, minutes=30)))
    return "Muse connected. Aakhri baar update padha: " + stamp.strftime("%d %b, %H:%M IST") + "."


def approve(slot, code):
    if slot not in ("one", "two") or not re.fullmatch(r"[A-F0-9]{12}", code):
        return "Invalid request."
    try:
        fd = os.open(PENDING / code, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return "Request nahi mili. Muse se Connect dobara kholo."
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(fd)
        if (not stat.S_ISREG(meta.st_mode) or meta.st_uid != PENDING.stat().st_uid or
                meta.st_size > 20 or not 0 < int(f.read(20))-time.time() <= 301):
            return "Request expire ho gayi. Muse se dobara Connect karo."
    for existing in (GRANTS / "one", GRANTS / "two"):
        if existing.is_file() and existing.read_text().strip() == code:
            return "Ye code pehle hi use hua hai. Apne Muse app mein naya sign-in shuru karo."
    with tempfile.NamedTemporaryFile(mode="w", dir=GRANTS, delete=False) as f:
        f.write(code)
        os.fchown(f.fileno(), -1, GRANTS.stat().st_gid)
        os.fchmod(f.fileno(), 0o640)
    os.replace(f.name, GRANTS / slot)
    return ("Read-only access approve hua. Usi browser page par <b>Key dikhao</b> ya <b>Continue to Muse</b> dabao. "
            "Apna access hatane ke liye /muse revoke.")


def reply(slot, text):
    if slot not in ("one", "two"):
        raise ValueError("Unknown chat")
    action_cmd = re.fullmatch(r"/muse(?:@antigemrobot)?\s+(control|off|access|enable\s+[a-f0-9]{12})",text,re.I)
    if action_cmd:
        import tgaction
        return tgaction.command(slot,action_cmd.group(1).lower())
    if re.fullmatch(r"/muse(?:@antigemrobot)?\s+key", text, re.I):
        return key_help()
    match = COMMAND.fullmatch(text)
    if not match:
        return HELP
    action = (match.group(1) or "url").lower()
    if action == "url":
        return link()
    if action.startswith("approve"):
        return approve(slot, action.split()[1].upper())
    if action == "revoke":
        (GRANTS / slot).unlink(missing_ok=True)
        import tgaction
        tgaction.off(slot)
        return "Tumhare Muse updates aur control dono ka access hata diya hai."
    if action == "help":
        return HELP
    if action == "check":
        return connection(slot)
    doc = json.loads(FEED.read_bytes())
    key = "status" if action == "local" else action
    lines = [s for items in doc[key].values() for s in items]
    if key == "status" and doc["active"] and time.time()-doc["published"] > 180:
        lines.append("Purana record hai. Live progress confirm nahi hai.")
    return "<b>Video · bina GPT</b>\n" + html.escape("\n".join(lines)[-3300:], quote=False)


def handle(bot, msg):
    chat = msg.get("chat") or {}
    uid = chat.get("id")
    if (chat.get("type") != "private" or uid not in bot["BOT_USERS"] or
            msg.get("from", {}).get("id") != uid or msg.get("from", {}).get("is_bot") or
            any(k in msg for k in ("forward_origin", "forward_date", "via_bot", "sender_chat"))):
        return
    try:
        slot = json.loads(SLOTS.read_bytes()).get(str(uid))
        if slot not in ("one", "two"):
            return
        response = reply(slot, (msg.get("text") or "").strip())
    except (OSError, ValueError, TypeError, KeyError):
        response = "Video link abhi available nahi hai. GPT ko koi request nahi bheji."
    bot["send_text"](uid, response)
