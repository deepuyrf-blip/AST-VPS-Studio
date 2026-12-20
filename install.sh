#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$(realpath "$0")")"
if [[ ${1:-} == --check ]]; then
    exec bash test.sh
fi
[[ $EUID == 0 && $HOME == /root ]] || { echo "Use a root login on a fresh VPS."; exit 1; }
. /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 24.04 && $(uname -m) == x86_64 ]] || { echo 'Need Ubuntu 24.04 x86-64 with systemd'; exit 1; }
if [[ ${1:-} == --ci ]]; then
    [[ ${GITHUB_ACTIONS:-} == true && -f /.dockerenv ]] || exit 1
    unset GITHUB_ACTIONS
elif [[ ${1:-} != --sandbox ]]; then
    [[ -d /run/systemd/system ]] || { echo 'No systemd. On Altare use: bash install.sh --sandbox'; exit 1; }
fi
if [[ ! -f /root/.ast-managed ]]; then
    for p in /root/tgbot.py /root/vpsops /root/ops-env /root/.config/opencode /etc/systemd/system/antigem-vnc.service /root/.config/ast-studio.json; do
        [[ ! -e $p ]] || { echo "Existing installation at $p — refusing to overwrite"; exit 1; }
    done
    [[ $(df --output=avail -k /root | tail -1) -gt 8388608 ]] || { echo 'Need 8 GiB free'; exit 1; }
    printf '%s\n' "$PWD" >/root/.ast-managed
fi
[[ $(cat /root/.ast-managed) == "$PWD" ]] || { echo 'Use original checkout'; exit 1; }
export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l
apt-get update -qq
manager=systemd
if [[ ${1:-} == --sandbox ]]; then
    manager=supervisor
    apt-get install -y --no-install-recommends tigervnc-scraping-server tigervnc-tools
fi
apt-get install -y --no-install-recommends curl ca-certificates git rsync unzip python3-venv python3-pip ffmpeg fonts-noto-core fonts-liberation openbox x11vnc xvfb x11-utils x11-xserver-utils dbus-x11 websockify libasound2t64 "$manager" iproute2 procps openssh-client xauth
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if ! command -v google-chrome-stable >/dev/null; then
    curl -fsSL --retry 3 https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb -o "$tmp/chrome.deb"
    apt-get install -y "$tmp/chrome.deb"
fi
if [[ ! -x /usr/local/bin/cloudflared ]]; then
    curl -fsSL --retry 3 https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -o "$tmp/cloudflared"
    install -m755 "$tmp/cloudflared" /usr/local/bin/cloudflared
fi
if [[ ! -x /root/.opencode/bin/opencode ]]; then
    curl -fsSL --retry 3 https://opencode.ai/v2/install -o "$tmp/opencode"
    bash "$tmp/opencode" --no-modify-path
fi
ln -sf /root/.opencode/bin/opencode /usr/local/bin/opencode
id ast-browser &>/dev/null || useradd -m -s /usr/sbin/nologin ast-browser
mkdir -p /root/{.cache,.config,.local/bin,.local/state,agent-outbox,roblox-shorts-blender}
install -d -m700 /root/.local/state/vpsops
python3 -m venv /root/ops-env
py=/root/ops-env/bin/python
"$py" -m pip install -q -r requirements.txt
"$py" -m pip install -q uv
studio=/root/.local/share/ast-studio/6.1
python3 -m venv "$studio/.venv"
"$studio/.venv/bin/python" -m pip install -q pillow requests imageio-ffmpeg patool ffmpeg-binaries
uv=/root/ops-env/bin/uv
"$uv" python install 3.13
"$uv" venv --allow-existing --python 3.13 /root/colab-env
"$uv" pip install --python /root/colab-env/bin/python 'git+https://github.com/googlecolab/colab-mcp@b9ab3899e0f1fa493390b1fd6d54aa2e464ecdf1'
ln -sf /root/colab-env/bin/colab-mcp /usr/local/bin/colab-mcp
if [[ ${1:-} == --ci ]]; then
    echo '{"owner":1,"trusted":[],"telegram":"offline-test","labels":[]}' >/root/.config/ast-studio.json
else
    [[ -e /root/.config/ast-studio.json ]] || "$py" configure.py
fi
rsync -a --no-perms --no-owner --no-group --omit-dir-times --exclude='/.config/opencode/opencode.json' --exclude='__pycache__' --exclude='.git' --exclude='*.pyc' payload/ /root/
for helper in ast-python oc-saver muse-handoff colab-keepalive; do
    install -m700 "helpers/$helper" "/root/.local/bin/$helper"
    ln -sf "/root/.local/bin/$helper" "/usr/local/bin/$helper"
done
ln -sf /usr/local/bin/colab-keepalive /root/colab-keepalive
oc-saver init
rsync -a units/ /etc/systemd/system/
ln -sf /usr/bin/ffmpeg /root/.local/bin/ffmpeg
ln -sf /usr/bin/ffprobe /root/.local/bin/ffprobe
for name in colab colab-switch sendfile; do
    chmod 700 "/root/$name"
    ln -sf "/root/$name" "/usr/local/bin/$name"
done
install -m700 ast /usr/local/bin/ast
install -m700 ast-stage /usr/local/bin/ast-stage
printf '%s\n' "$PWD" > /root/.ast-repo
bash extras.sh provision
if [[ ${1:-} == --ci ]]; then
    exec bash smoke.sh
fi
if [[ ${1:-} == --sandbox ]]; then
    install -m600 sandbox/supervisord.conf /root/.config/ast-supervisord.conf
    bash sandbox/options.sh
    install -m755 sandbox/chrome /usr/local/bin/ast-chrome
    install -m700 sandbox/usage /usr/local/bin/ast-usage
    ast sandbox-start
    ast voice || echo 'Voice model unavailable; retry with ast voice.'
    exec ast doctor
fi
export XDG_RUNTIME_DIR=/run/user/0
loginctl enable-linger root
systemctl start user@0.service
systemctl daemon-reload
systemctl --user daemon-reload
systemctl enable --now vpsops-local-vnc.service antigem-vnc.service antigem-chrome.service antigem-bot.service vpsops-panel.service vpsops-tunnel.service vpsops-clean.timer
systemctl --user enable --now video-alert.service oc-board.timer oc-quota.timer
systemctl enable --now vpsops-monitor.service
bash extras.sh activate
if [[ ${1:-} != --update && -t 0 ]]; then
    read -rp 'Old VPS SSH host for projects, memory and AntiGem/Muse binaries (Enter to skip): ' old
    if [[ -n $old ]]; then bash migrate.sh "$old" || echo 'Import incomplete. Retry: ast import'; fi
fi
if [[ ${1:-} == --update ]]; then
    systemctl restart antigem-bot vpsops-panel vpsops-monitor
    systemctl --user restart video-alert
fi
if [[ ! -f /root/.cache/ast-asr/faster-whisper-small/model.bin ]]; then
    /usr/local/bin/ast voice || echo 'Voice model unavailable. Run ast voice to retry.'
fi
echo 'Next: opencode auth login, then Telegram /start and /panel. Sign in to Google via noVNC.'
/usr/local/bin/ast doctor
