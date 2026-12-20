#!/bin/bash
export DISPLAY=:1
set -e
test -s /root/.local/state/colab-vnc.pass
if ! xdpyinfo >/dev/null 2>&1; then
Xvfb :1 -screen 0 1280x900x24 -nolisten tcp &
sleep 3
xhost +SI:localuser:ast-browser
openbox &
sleep 1
fi
systemctl --no-block start vpsops-local-vnc.service
exec x11vnc -display :1 -localhost -rfbport 5900 -forever -shared -passwdfile /root/.local/state/colab-vnc.pass -noxdamage -o /var/log/x11vnc.log
