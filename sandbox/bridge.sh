#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
cfg=/root/.config/ast-supervisord.conf
[[ $EUID == 0 && -f $cfg && -f /root/.ast-managed ]] || exit 1
umask 077
tmp=$(mktemp -d /root/.bridge.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
if [[ ! -x /root/.antigem/agy_ide_bridge || ! -x /root/.local/bin/agy ]]; then
    read -rp 'Old VPS SSH host/IP: ' host
    read -rp 'Old VPS SSH port [22]: ' port
    port=${port:-22}
    [[ $host =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]*$ && $port =~ ^[1-9][0-9]{0,4}$ && $port -le 65535 ]] || exit 2
    scp -P "$port" -o ConnectTimeout=15 -o HostKeyAlgorithms=ssh-ed25519 \
        "root@$host:/root/.antigem/agy_ide_bridge" "root@$host:/root/.local/bin/agy" "$tmp/"
    (cd "$tmp" && sha256sum -c - <<'HASH'
b415925a40029aff5f27d49ac3cddc0f1f9a88992bd3ff1ea68517cc41a15c92  agy_ide_bridge
e2e00e3ba879e3f4ab435ee2d6f23987cd06082215f29a0826f7e51f516a6435  agy
HASH
    )
    mkdir -p /root/.antigem /root/.local/bin
    for path in .antigem/agy_ide_bridge .local/bin/agy; do
        if [[ -e /root/$path ]]; then
            cmp "$tmp/${path##*/}" "/root/$path" || exit 1
        else
            install -m700 "$tmp/${path##*/}" "/root/$path"
        fi
    done
fi
bash sandbox/options.sh
ctl=(supervisorctl -c "$cfg")
"${ctl[@]}" reread
"${ctl[@]}" update bridge
"${ctl[@]}" restart bot monitor
for url in 1236/api/health 1237/; do
    curl -fsS --retry 6 --retry-delay 2 --retry-connrefused --max-time 5 "http://127.0.0.1:$url" -o /dev/null || { "${ctl[@]}" status bridge; exit 1; }
    echo "Local port ${url%%/*} verified"
done
