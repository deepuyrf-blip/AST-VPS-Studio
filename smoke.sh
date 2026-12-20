#!/bin/bash
set -euo pipefail
export PATH=/root/ops-env/bin:$PATH PYTHONDONTWRITEBYTECODE=1
bash test.sh
cd /root
python - <<'PY'
import tgbot,tgadmin,tgaction,tgmuse,tgchat,tgchoices,vpsops.web,faster_whisper
PY
cd /opt/muse-link
venv/bin/python -c 'import web,action,auth'
/root/.opencode/bin/opencode --version
/usr/local/bin/cloudflared --version
/usr/local/bin/gost -V
google-chrome-stable --version
test -f /root/.config/opencode/skills/ast-roblox-shorts/SKILL.md
test -x /usr/local/bin/ast
test -x /usr/local/bin/colab
ast-python -c 'import PIL,requests,patoolib,imageio_ffmpeg'
/root/colab-env/bin/python -c 'import colab_mcp'
test -x /usr/local/bin/colab-mcp
oc-saver off
oc-saver on
muse-handoff rendering --project test --revision aabbccddeeff --total 24
grep -q rendering /var/lib/muse-link/feed/view.json
python -c 'import json; assert json.load(open("/root/.config/opencode/opencode.json"))["mcp"]["colab-mcp"]["enabled"]'
cd /root
python -m vpsops.web &
panel=$!
gost -C /etc/ast-proxy.yaml &
proxy=$!
Xvfb :1 -screen 0 1280x900x24 -nolisten tcp &
display=$!
trap 'kill "$panel" "$proxy" "$display" 2>/dev/null || true' EXIT
curl -fsS --retry 6 --retry-connrefused --retry-delay 1 http://127.0.0.1:18940/live
DISPLAY=:1 xhost +SI:localuser:ast-browser
runuser -u ast-browser -- env DISPLAY=:1 xdpyinfo >/dev/null
python - <<'PY'
import socket,tgbot,tgaction
for port in (8888,1080):
    with socket.create_connection(('127.0.0.1',port),timeout=3):pass
tgaction.start(vars(tgbot))
assert not tgbot.safe('/etc/passwd')
assert tgbot.safe('/root/agent-outbox/clip.mp4')
PY
echo 'Package installation and component smoke tests passed.'
