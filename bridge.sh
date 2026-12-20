#!/bin/bash
set -euo pipefail
umask 077
if [[ ! -x /root/.local/bin/agy || ! -x /root/.antigem/agy_ide_bridge ]]; then
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    if [[ ${1:-} == --ci ]]; then
        cp /runtime/{agy,agy_ide_bridge} "$work/"
    else
        gh release download runtime-amd64-v1 -R deepuyrf-blip/AST-VPS-Studio --dir "$work" -p agy -p agy_ide_bridge
    fi
    (cd "$work" && sha256sum -c - <<'HASH'
b415925a40029aff5f27d49ac3cddc0f1f9a88992bd3ff1ea68517cc41a15c92  agy_ide_bridge
e2e00e3ba879e3f4ab435ee2d6f23987cd06082215f29a0826f7e51f516a6435  agy
HASH
    )
    install -m700 "$work/agy" /root/.local/bin/agy
    install -m700 "$work/agy_ide_bridge" /root/.antigem/agy_ide_bridge
fi
python3 pairing.py init
