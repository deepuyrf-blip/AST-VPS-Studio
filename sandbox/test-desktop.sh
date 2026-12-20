#!/bin/bash
set -eu
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y --no-install-recommends tigervnc-scraping-server tigervnc-tools xvfb python3
mkdir -p /root/.local/state
echo testonly >/root/.local/state/colab-vnc.pass
echo '127.0.0.1 localhost' >/etc/hosts
Xvfb :1 -screen 0 1280x900x24 -nolisten tcp &
sleep 1
bash sandbox/vnc &
sleep 1
python3 - <<'PY'
import socket
with open('/proc/net/tcp') as f:
    assert '00000000:170C' not in f.read()
with socket.create_connection(('127.0.0.1',5900),timeout=5) as s:
    assert s.recv(4)==b'RFB '
PY
