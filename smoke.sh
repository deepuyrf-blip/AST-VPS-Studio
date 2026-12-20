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
echo 'Package installation and component smoke tests passed.'
