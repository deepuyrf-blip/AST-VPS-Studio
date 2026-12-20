#!/bin/bash
set -euo pipefail
export PATH=/root/ops-env/bin:$PATH PYTHONDONTWRITEBYTECODE=1
bash test.sh
cd /root
python - <<'PY'
import tgbot,tgadmin,tgchat,tgchoices,vpsops.web,faster_whisper
PY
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
ast-stage rendering test aabbccddeeff 24
grep -q rendering /root/.local/state/ast-video/handoff.json
test -s /root/.antigem/memory/global/video-lessons.md
test -x /root/.local/bin/agy
test -x /root/.antigem/agy_ide_bridge
test "$(stat -c %a /root/.antigem_bridge/csrf_token.txt)" = 600
test "$(wc -c </root/.antigem_bridge/csrf_token.txt)" = 12
cp /root/.antigem_bridge/csrf_token.txt /tmp/pairing-test
/root/.antigem/agy_ide_bridge --bind 127.0.0.1 --port 1236 --hub-port 1237 --bin /root/.local/bin/agy --opencode-bin /root/.opencode/bin/opencode --no-dsh --tz Asia/Kolkata --force >/dev/null 2>&1 &
curl -fsS --retry 12 --retry-connrefused --retry-delay 2 --max-time 4 http://127.0.0.1:1236/api/health -o /dev/null
curl -fsS --retry 12 --retry-connrefused --retry-delay 2 --max-time 4 http://127.0.0.1:1237/ -o /dev/null
cmp -s /tmp/pairing-test /root/.antigem_bridge/csrf_token.txt
echo 'Bridge and Hub responded and pairing file was preserved'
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
import socket,tgbot
for port in (8888,1080):
    with socket.create_connection(('127.0.0.1',port),timeout=3):pass

assert not tgbot.safe('/etc/passwd')
assert tgbot.safe('/root/agent-outbox/clip.mp4')
PY
echo 'Package installation and component smoke tests passed.'
