#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
cfg=/root/.config/ast-supervisord.conf
test -f "$cfg"
install -m700 ast /usr/local/bin/ast
install -m755 sandbox/chrome /usr/local/bin/ast-chrome
install -m700 sandbox/usage /usr/local/bin/ast-usage
install -m600 payload/tgadmin.py /root/tgadmin.py
install -m600 sandbox/supervisord.conf "$cfg"
supervisorctl -c "$cfg" reread
supervisorctl -c "$cfg" update
supervisorctl -c "$cfg" restart bot
ast diagnose
