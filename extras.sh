#!/bin/bash
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
if [[ $1 == provision ]]; then
    for user in ast-proxy; do
        id "$user" >/dev/null 2>&1 || useradd -r -U -M -s /usr/sbin/nologin "$user"
    done
    if [[ ! -x /usr/local/bin/gost ]]; then
        tmp=$(mktemp -d)
        trap 'rm -rf "$tmp"' EXIT
        curl -fsSL --retry 3 https://github.com/go-gost/gost/releases/download/v3.3.3/gost_3.3.3_linux_amd64.tar.gz -o "$tmp/gost.tgz"
        echo "f4c1255dc892a7014c0ad6e5f1c3573108f7bea4403f04f21873406ab58aa666  $tmp/gost.tgz" | sha256sum -c -
        tar -xzf "$tmp/gost.tgz" -C "$tmp" gost
        install -m755 "$tmp/gost" /usr/local/bin/gost
    fi
    install -m644 gost.yaml /etc/ast-proxy.yaml
elif [[ $1 == activate ]]; then
    systemctl enable --now vps-proxy.service
    systemctl enable --now antigem-bridge.service
fi
