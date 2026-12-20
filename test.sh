#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for file in ast install.sh extras.sh bridge.sh smoke.sh payload/sendfile payload/vnc-stack.sh; do bash -n "$file"; done
export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY'
import pathlib,json,re
P=pathlib.Path
import tempfile
from pairing import pairing
with tempfile.TemporaryDirectory() as temp:
    a,b=P(temp)/'a',P(temp)/'b'
    a.mkdir();b.mkdir()
    key=pairing(a,True)
    assert len(key)==12 and key==pairing(a,True) and key!=pairing(b,True)
    assert (a/'.antigem_bridge/csrf_token.txt').stat().st_mode & 0o777 == 0o600
for f in [*P('payload').glob('*.py'),*P('payload/vpsops').glob('*.py'),*P('payload/.local/bin').glob('*.py'),P('configure.py'),P('pairing.py'),P('ast-stage'),P('payload/colab'),P('payload/colab-switch')]:
    compile(f.read_text(),str(f),'exec')
for p in ['payload/.config/opencode/opencode.json','payload/.local/state/tg-chat/opencode.json']:json.loads(P(p).read_text())
for f in P('payload').rglob('*'):
    if not f.is_file() or f.suffix not in ('.py','.sh','.md','.html','.js','.json','.service',''):continue
    if re.search(rb'\b\d{7,13}:[\w-]{25,}|(?:ghp_|hf_|sk-|gho_|github_pat_)[\w-]{24,}|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----|[\w.-]+@gmail\.com',f.read_bytes()):
        raise SystemExit('Suspected credential: '+str(f))
print('Syntax and credential pattern checks passed')
PY
PYTHONPATH=payload python3 -m vpsops.tests
python3 payload/.config/opencode/skills/ast-roblox-shorts/template/library.py --check
