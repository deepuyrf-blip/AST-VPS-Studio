# AST VPS Studio

Private deployment kit for **fresh Ubuntu 24.04 LTS x86-64** with systemd, SSH, 8 GB free disk minimum, 8 GB+ RAM and outbound HTTPS. Use a dedicated single-owner server. Never run this on your existing production VPS or while rendering. No backup is uploaded.

## Install

Log in as root on the new VPS. Review `install.sh` before running it. This private repo needs GitHub login. With `gh` already authenticated:

```bash
gh auth setup-git && gh repo clone deepuyrf-blip/AST-VPS-Studio /root/AST-VPS-Studio && bash /root/AST-VPS-Studio/install.sh
```

On a fresh host without GitHub CLI:

```bash
apt-get update && apt-get install -y git gh && gh auth login --hostname github.com --web --git-protocol https && gh auth setup-git && gh repo clone deepuyrf-blip/AST-VPS-Studio /root/AST-VPS-Studio && bash /root/AST-VPS-Studio/install.sh
```

1. Enter the Telegram bot token privately at the prompt. Use a different bot for simultaneous VPS instances; otherwise only start this after the old polling bot stops. Enter a numeric Telegram user ID. Other trusted IDs can approve requests and access the desktop. Use only IDs you control. Set an eight-character VNC password. Optional auto-switch uses only explicit OpenAI account labels; leave blank to disable it.
2. Run `opencode auth login` on the new server. Use `/start` then `/panel` in the bot. Sign in to Google manually in noVNC. Treat the ten-minute login links like passwords. They expire after one use. Cloudflare Quick Tunnel is temporary and changes URL on restart. Only SSH needs inbound exposure. No public CDP or raw VNC listener. For bVNC use an SSH tunnel to localhost:5900.
3. `ast doctor` checks services. `ast repair` starts inactive helpers without restarting Chrome. `ast configure` replaces local configuration. `ast update` fast-forwards this checkout and redeploys managed scripts, replacing local edits in managed paths. It restarts the bot, panel and monitor, so use during downtime. `ast voice` retries the local Whisper download. Do not remove the checkout.

## Scope

Includes Telegram chat and local voice transcription, outbox-only file actions, approvals, OpenAI usage reports and optional switching, noVNC touch interface, local Chrome, human CAPTCHA alerts, Colab helpers, studio skills and template assets, service health alerts, protected dashboard, guarded temporary cleanup, render log and checkpoint tracking. Run `ast-stage rendering PROJECT REVISION TOTAL_FRAMES` for a production using compatible AST receipt files. Missing ranges are reported; notebook execution is never automatically replayed. Project files and account sessions must be restored separately.

The AntiGem app bridge/hub, external HF relay, proxy, Muse OAuth/connector, historical memories and chats, private credentials, Google sessions, finished projects and the Blender runtime are not bundled. Provision external services separately. This installer runs privileged services and downloads upstream packages; restrict access to the server. The Telegram bot is an admin interface. Only add completely trusted users. Dependencies and third-party API compatibility can change. See included vendor licenses.

## Verification

`bash install.sh --check` runs offline checks without installing services. Requires Python 3.12, requests, websocket-client, Pillow and cryptography. This is not a fresh-server boot test. Never push credential files, live home directories, keys, Chrome profiles or project backups.
