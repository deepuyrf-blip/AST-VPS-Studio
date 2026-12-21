# AST VPS Studio · Oracle Cloud and AWS

Fresh **Ubuntu 24.04 LTS x86-64 VM with systemd**. Choose AMD/Intel, not Ampere or Graviton. Recommended: 4 vCPU, 16 GB RAM, 100 GB disk. Allow outbound HTTPS and restrict incoming SSH to your own IP. Use a dedicated VM.

## One command from the Ubuntu SSH terminal

```bash
sudo -H bash -ec 'cd /root; apt-get update; apt-get install -y git gh ca-certificates; gh auth status -h github.com >/dev/null 2>&1 || gh auth login -h github.com -p https --web; gh auth setup-git; git clone https://github.com/deepuyrf-blip/AST-VPS-Studio.git; bash AST-VPS-Studio/install.sh'
```

1. Authorize the private repo at https://github.com/login/device using the temporary GitHub code. Use a private terminal. GitHub CLI may store credentials in root's home.
2. Enter a BotFather token, your numeric Telegram ID, optional fully trusted admin IDs, optional account labels for 95% switching, and eight printable ASCII characters for local VNC. Use a separate Telegram bot if another machine is polling.
3. The installer checks SHA-256 for both binaries from the private `runtime-amd64-v1` release and provisions a random 12-character code locally. In AntiGem use the new VM's SSH connection and the pairing code. Bridge 1236 and hub 1237 stay on localhost. Never expose VNC, CDP, proxy or bridge ports to the internet.
4. Run `sudo -H opencode auth login` for your provider. Open Telegram `/start` then `/panel` to sign into Google via noVNC. Keep the one-time panel URL private. It changes on tunnel restart.

Interrupted install: `sudo -H bash /root/AST-VPS-Studio/install.sh`. Run `sudo -H ast code` to display the code again. Keep the checkout. Use `sudo -H ast doctor` for status, `ast repair` for stopped support services, `ast configure` for local settings, `ast voice` for a model download retry and `ast update` during downtime, all as root. Updates preserve existing global notes and the pairing code. Original reasoning preferences are retained.

Includes the Telegram chat, transcription, approvals, alerts, outbox, local HTTP/SOCKS proxies, Chrome/CDP, VNC, noVNC, temporary HTTPS panel, usage reports, Colab MCP, AST skills, render progress and temporary cleanup. GPU rendering requires authorized external runtimes. The nine global notes are a sanitized snapshot; no continuous sync, project history, old logins, personal IDs, automatic backups or HF uploads. Keep this repository private. Vendor software is for the owner's authorized machines only.

### VPS Guard

Installation enables both timers at boot. The minute job samples CPU, sends a Telegram alert when usage reaches 60%, and sends recovery below 55%. It also checks for known suspicious artifacts. `/panel` shows the latest CPU and audit results. The hourly report covers SSH login counts, listening ports, access and startup file changes, known indicators and service health. Run `sudo -H ast guard` for an immediate report. Wildcard binds are reported separately from firewall reachability. These checks are targeted monitoring; they do not certify that a host is malware-free.

Recovery starts known inactive support services and retries failed or stale usage jobs. It does not restart active IDE/bridge or Chrome sessions, replay Colab jobs, or automatically kill processes or quarantine files. For a host with a confirmed root compromise, rebuild on a fresh VM and rotate credentials from a clean device. Never migrate old binaries, cron files, loader settings, or quarantined payloads from that host.

Target fresh installs only. Existing machines are not uninstalled by changing this repository. `bash install.sh --check` runs offline checks with Python 3.12 and the test dependencies. The Ubuntu container CI tests the runtime and components; it does not boot an Oracle or AWS VM or pair a phone.
