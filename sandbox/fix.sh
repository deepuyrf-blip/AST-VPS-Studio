#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
cfg=/root/.config/ast-supervisord.conf
test -f "$cfg"
export DEBIAN_FRONTEND=noninteractive
apt-get install -y --no-install-recommends tigervnc-scraping-server tigervnc-tools
bash sandbox/options.sh
install -m600 payload/vpsops/monitor.py /root/vpsops/monitor.py
install -m700 ast /usr/local/bin/ast
install -m755 sandbox/chrome /usr/local/bin/ast-chrome
install -m700 sandbox/usage /usr/local/bin/ast-usage
install -m600 payload/tgadmin.py /root/tgadmin.py
install -m600 sandbox/supervisord.conf "$cfg"
supervisorctl -c "$cfg" reread
supervisorctl -c "$cfg" update
supervisorctl -c "$cfg" restart bot
supervisorctl -c "$cfg" start chrome || true
ast diagnose
