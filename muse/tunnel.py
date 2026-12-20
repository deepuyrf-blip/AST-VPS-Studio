"""Run a Quick Tunnel. Export the current public hostname only, without credentials or request logs."""
import os
from pathlib import Path
import re
import socket
import subprocess
import sys

control = os.environ.get("VIDEO_ACTIONS") == "1"
folder = Path("/run/muse-action-front" if control else "/run/muse-front")
child = subprocess.Popen([
    "/usr/local/bin/cloudflared", "tunnel", "--no-autoupdate", "--protocol", "http2",
    "--edge-ip-version", "4", "--metrics", "127.0.0.1:19765" if control else "127.0.0.1:19764", "--management-diagnostics=false",
    "--url", "http://127.0.0.1:18765" if control else "http://127.0.0.1:18764",
], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
   env={"HOME":"/nonexistent","LANG":"C.UTF-8","PATH":"/usr/bin:/bin"})
host = None
ready = False
for row in child.stdout:
    match = re.search(r"https://([a-z0-9-]{6,63}\.trycloudflare\.com)\b", row)
    if match:
        host = match.group(1)
    if host and "Registered tunnel connection" in row and not ready:
        (folder / "host").write_text(host)
        address = os.environ["NOTIFY_SOCKET"]
        if address.startswith("@"):
            address = "\0" + address[1:]
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as msg:
            msg.sendto(b"READY=1", address)
        ready = True
        print("HTTPS tunnel registered", flush=True)
    if re.search(r" ERR |^ERR|^Incorrect Usage|flag provided but not defined|failed to request", row, re.I):
        flags = [k for k in ("timeout","refused","dns","permission","flag provided","certificate",
                              "not defined","quick tunnel","429","403","502","connect","http2","dial",
                              "tunnel server","edge","resolve","EOF","no such host") if k.lower() in row.lower()]
        print("Tunnel diagnostic:", ",".join(flags) or "provider returned an error", flush=True)
sys.exit(child.wait() or 1)
