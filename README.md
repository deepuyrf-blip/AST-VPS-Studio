# AST VPS Studio v2

Private deployment kit for **fresh Ubuntu 24.04 LTS x86-64** with systemd, SSH, 8 GB free disk minimum, 8 GB+ RAM and outbound HTTPS. Use a dedicated single-owner server. Never run this on your existing production VPS or while rendering. No backup is uploaded.

## Ek command se install

Naye Ubuntu 24.04 x86-64 VPS ki root terminal mein ye paste karo. GitHub ke browser login mein isi private repo ka access hona chahiye.

```bash
apt-get update && apt-get install -y git gh && gh auth login --hostname github.com --web --git-protocol https && gh auth setup-git && gh repo clone deepuyrf-blip/AST-VPS-Studio /root/AST-VPS-Studio && bash /root/AST-VPS-Studio/install.sh
```

1. Telegram mein BotFather se **naya** token lo agar pehla server bhi chal raha hai. Token terminal ke hidden prompt mein hi daalna. Owner ID ke baad kisi aur ko access nahi dena ho to Enter dabao.
2. Google/OpenAI accounts ka login transfer nahi hota. Account labels baad mein bhi `ast configure` se set ho sakte hain.
3. Installation poochega purane server ka address. SSH access hai to IP/SSH alias do. Purana server dead hai to apni saved files `/root/ast-restore/` mein rakho aur `local` likho. Enter se import skip hoga.
4. Naye VPS mein `opencode auth login` karo. Bot ko `/start`, `/panel` aur phir `/muse` bhejo. noVNC mein Google login karo. Naya AntiGem connection app se pair karo.
5. `ast doctor` se health check karo. `ast repair` helper services start karta hai. `ast update` repo ka latest version lagata hai. Render chalte waqt update mat karna.

## Install details

### Altare Sandbox (tini)

From the existing checkout run `git pull --ff-only && bash install.sh --sandbox`.
This mode uses Supervisor for the desktop, Telegram bot, dashboard/tunnel,
alerts, usage reporting and proxies. After an Altare restart, run
`ast sandbox-start`; use `ast doctor` to see process status. No need to expose
the local VNC/CDP ports in Altare Network. The systemd-specific health and
cleanup jobs and Muse public services are not available in this mode.
Render monitoring runs under Supervisor. Set account labels with `ast configure`
to enable quota switching. `ast import` enables the local bridge and hub after
importing the vendor binaries. Run updates outside renders.

Log in as root on the new VPS. Review `install.sh` before running it. This private repo needs GitHub login. With `gh` already authenticated:

```bash
gh auth setup-git && gh repo clone deepuyrf-blip/AST-VPS-Studio /root/AST-VPS-Studio && bash /root/AST-VPS-Studio/install.sh
```

1. Enter the Telegram bot token privately at the prompt. Use a different bot for simultaneous VPS instances; otherwise only start this after the old polling bot stops. Enter a numeric Telegram user ID. Other trusted IDs can approve requests and access the desktop. Use only IDs you control. Set an eight-character VNC password. Optional auto-switch uses only explicit OpenAI account labels; leave blank to disable it.
2. Run `opencode auth login` on the new server. Use `/start` then `/panel` in the bot. Sign in to Google manually in noVNC. Treat the ten-minute login links like passwords. They expire after one use. Cloudflare Quick Tunnel is temporary and changes URL on restart. Only SSH needs inbound exposure. No public CDP or raw VNC listener. For bVNC use an SSH tunnel to localhost:5900.
3. `ast doctor` checks services. `ast repair` starts inactive helpers without restarting Chrome. `ast configure` replaces local configuration. `ast update` fast-forwards this checkout and redeploys managed scripts, replacing local edits in managed paths. It restarts the bot, panel and monitor, so use during downtime. `ast voice` retries the local Whisper download. Do not remove the checkout.

## Scope

Includes Telegram chat and local voice transcription, outbox-only file actions, approvals, OpenAI usage reports and optional switching, noVNC touch interface, local Chrome, human CAPTCHA alerts, Colab helpers, studio skills and template assets, service health alerts, protected dashboard, guarded temporary cleanup, render log and checkpoint tracking. Run `ast-stage rendering PROJECT REVISION TOTAL_FRAMES` for a production using compatible AST receipt files. Missing ranges are reported; notebook execution is never automatically replayed. Project files and account sessions must be restored separately.

## Migration and access

`ast import` uses SSH and rsync. The **new server** needs owner-authorized SSH access to the old root account. Verify its SSH host fingerprint. Only use trusted sources: the imported binaries and project code can execute as root. It skips existing project files and excludes symlinks, `.env*`, keys, passwords and notebook connection metadata. Allow twice the import size in free space. Do not migrate a changing render.

If the old server is lost, `ast import local` needs this layout from your own backup:

```text
/root/ast-restore/
  .antigem/agy_ide_bridge
  .local/bin/agy
  .local/bin/muse
  .antigem/memory/
  roblox-shorts-blender/
```

Without these files the repo alone cannot recover previous projects, memories or the vendor binaries. The earlier local studio snapshot is not a complete copy of this tree. Keep an independent backup. No vendor binaries, chat databases, account sessions or personal projects are committed. The local AntiGem bridge listens on 1236 and launches the hub on 1237 after import. Use the AntiGem app's SSH connection for remote access. Muse CLI may need new authentication. Muse video status and Telegram-approved actions use their own connectors (`/muse` and `/muse control`); they share only the new stage feed and authorized actions. The first two configured Telegram IDs receive slots.

HTTP and SOCKS proxies are loopback-only on 8888 and 1080; reach them via SSH forwarding. No HF relay, uploads or automatic backup. Whisper downloads model files. Blender rendering still requires an authorized external Colab runtime.

`ast-python` runs the isolated Studio Python. OpenCode uses the pinned Google Colab MCP in Python 3.13. `oc-saver on|off|status` controls output and compaction defaults without changing model reasoning. `colab-keepalive` follows passive alerts; it cannot keep a runtime allocated or confirm prompts. `muse-handoff` accepts stage commands and rendering flags for the server-wide feed. It has no pinned conversation or automatic chat history export; `linked` returns false. Use `ast-stage` directly for server updates.

This installer runs privileged services and downloads upstream packages; restrict access to the server. The Telegram bot is an admin interface. Only add completely trusted users. Dependencies and third-party API compatibility can change. See included vendor licenses.

## Verification

`bash install.sh --check` runs offline checks without installing services. Requires Python 3.12, requests, websocket-client, Pillow and cryptography. The GitHub Actions Ubuntu job also installs packages and imports modules inside a disposable container. It does not activate services, log into external accounts, migrate data or reboot a full VPS. Never push credential files, live home directories, keys, Chrome profiles or project backups.
