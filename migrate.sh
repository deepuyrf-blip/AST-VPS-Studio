#!/usr/bin/env bash
# Pull selected data using the owner's existing SSH access. No uploads to the repository.
set -euo pipefail
umask 077
[[ $EUID == 0 && -f /root/.ast-managed ]] || { echo 'Run on the new AST VPS only.'; exit 1; }
src=${1:-}
if [[ -z $src ]]; then read -rp 'Old VPS IP or SSH config alias (root login): ' src; fi
[[ $src =~ ^[[:alnum:]][[:alnum:]._-]{0,252}$ ]] || exit 2
dir=$(mktemp -d /root/.ast-import.XXXXXXXX)
trap 'rm -rf "$dir"' EXIT
mkdir -p /root/.antigem /root/.local/bin /root/roblox-shorts-blender
cat >"$dir/list" <<'LIST'
.antigem/agy_ide_bridge
.local/bin/agy
.local/bin/muse
.antigem/memory/
roblox-shorts-blender/
LIST
opts=(-ar --no-links --no-devices --no-specials --no-owner --no-group --safe-links --exclude='*.part' --exclude='*.tmp' --exclude='*.pass' --exclude='*.key' --exclude='.env*' --exclude='.git' --exclude='__pycache__' --exclude='notebook-*.json' --files-from="$dir/list")
echo 'Verify the old host SSH fingerprint before accepting it. Copy after render completion for consistent projects.'
if [[ $src == local ]];then
    source=/root/ast-restore/
    [[ -d $source ]] || { echo 'Put your saved /root tree under /root/ast-restore/'; exit 1; }
else
    ssh -o ConnectTimeout=12 "root@$src" 'cat /etc/machine-id' >"$dir/id"
    if cmp -s "$dir/id" /etc/machine-id; then echo 'Same machine: refusing migration'; exit 1; fi
    source="root@$src:/root/"
fi
rsync "${opts[@]}" --info=progress2 --partial-dir=.ast-partial "$source" "$dir/data/"
for f in .antigem/agy_ide_bridge .local/bin/agy .local/bin/muse; do
    [[ -s "$dir/data/$f" ]] || exit 1
    if [[ ! -e "/root/$f" ]]; then install -m700 "$dir/data/$f" "/root/$f"; fi
done
for d in .antigem/memory roblox-shorts-blender; do
    mkdir -p "/root/$d"
    rsync -a --ignore-existing --no-links --no-devices --no-specials "$dir/data/$d/" "/root/$d/"
done
ln -sf /root/.local/bin/muse /usr/local/bin/muse
if [[ -f /root/.config/ast-supervisord.conf ]]; then
    bash sandbox/options.sh
    supervisorctl -c /root/.config/ast-supervisord.conf reread
    supervisorctl -c /root/.config/ast-supervisord.conf update
    supervisorctl -c /root/.config/ast-supervisord.conf restart bot monitor
else
    systemctl enable --now antigem-bridge.service
    systemctl restart antigem-bot vpsops-monitor vpsops-panel
fi
echo 'Copied without deleting or replacing project files. Pair the new VPS in AntiGem and log in to Muse. Existing sessions were not transferred.'
