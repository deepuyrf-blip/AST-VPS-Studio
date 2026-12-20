set -eu
dir=/root/.config/ast-enabled
install -d -m700 "$dir"
install -m700 sandbox/vnc /usr/local/bin/ast-vnc
install -m700 sandbox/quota /usr/local/bin/ast-quota
if python3 -c 'import json,sys;sys.exit(not json.load(open("/root/.config/ast-studio.json")).get("labels"))'; then
    cat >"$dir/quota.ini" <<'EOF'
[program:quota]
command=/bin/bash /usr/local/bin/ast-quota
autorestart=true
stopasgroup=true
EOF
else
    rm -f "$dir/quota.ini"
fi
if [[ -x /root/.antigem/agy_ide_bridge && -x /root/.local/bin/agy ]]; then
    cat >"$dir/bridge.ini" <<'EOF'
[program:bridge]
command=/root/.antigem/agy_ide_bridge --bind 127.0.0.1 --port 1236 --hub-port 1237 --bin /root/.local/bin/agy --opencode-bin /root/.opencode/bin/opencode --no-dsh --tz Asia/Kolkata --force
autorestart=unexpected
stopasgroup=true
EOF
fi
