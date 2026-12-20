#!/bin/bash
set -eu
cfg=/root/.config/ast-supervisord.conf
[[ $EUID == 0 && -f $cfg ]] || exit 1
ctl() { supervisorctl -c "$cfg" "$@"; }
helper=/opt/google/chrome/chrome-sandbox
manifest=/var/lib/dpkg/info/google-chrome-stable.md5sums
if [[ -f $helper && ! -L $helper ]]; then
    stat -c 'Chrome helper: %U:%G %a' "$helper"
    findmnt -no OPTIONS -T "$helper" | tr ',' '\n' | grep -x nosuid || true
    grep '^NoNewPrivs:' /proc/self/status || true
    if [[ $(stat -c '%u:%g:%a' "$helper") != 0:0:4755 ]]; then
        if [[ -f $manifest ]] && (cd / && awk '$2=="opt/google/chrome/chrome-sandbox"' "$manifest" | md5sum -c -); then
            chown root:root "$helper"
            chmod 4755 "$helper" || echo 'Provider blocked Chrome helper mode'
        else
            echo 'Cannot verify installed Chrome helper; permissions unchanged.'
        fi
    fi
fi
for app in chrome vnc; do
    state=$(ctl status "$app" | awk '{print $2}')
    case "$state" in
        FATAL|STOPPED|EXITED|BACKOFF) ctl start "$app" || true;;
    esac
done
/root/ops-env/bin/python - <<'PY'
import socket, time, requests
for port in (5900,9222):
    for i in range(5):
        try:
            if port==5900:
                with socket.create_connection(('127.0.0.1',port),timeout=3) as s:
                    if s.recv(4)!=b'RFB ':raise ValueError()
            elif not requests.get('http://127.0.0.1:9222/json/version',timeout=2).json()['webSocketDebuggerUrl']:
                raise ValueError()
            print(port,'OK')
            break
        except Exception as e:
            if i==4:print(port,type(e).__name__)
            else:time.sleep(1)
PY
for app in chrome vnc; do
    ctl status "$app" || true
    ctl tail "$app" stderr | grep -viE 'https?://|password|token|cookie|@|bearer' | tail -8 || true
done
