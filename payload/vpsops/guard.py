"""Local health and security signals. Never executes commands from findings."""
import hashlib
import os
import re
import runpy
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

from .monitor import STATE, health, load, notify, save

GUARD = STATE / 'guard'
BOOT = Path('/proc/sys/kernel/random/boot_id')
WATCH = (
    '/etc/ssh/sshd_config', '/etc/ssh/sshd_config.d/*',
    '/root/.ssh/authorized_keys', '/home/*/.ssh/authorized_keys',
    '/etc/passwd', '/etc/group', '/etc/sudoers', '/etc/sudoers.d/*',
    '/etc/crontab', '/etc/cron.d/*', '/var/spool/cron/crontabs/*',
    '/etc/systemd/system/*.service', '/etc/systemd/system/*.timer',
    '/etc/systemd/system/*.d/*.conf', '/etc/systemd/system/*.wants/*',
    '/root/.config/systemd/user/*.service', '/root/.config/systemd/user/*.timer',
    '/root/.config/systemd/user/*.d/*.conf', '/root/.config/systemd/user/*.wants/*',
    '/etc/ld.so.preload', '/etc/rc.local', '/usr/local/bin/polkitd',
)
SERVICES = ('antigem-bot', 'vpsops-monitor', 'vpsops-panel',
            'vpsops-local-vnc', 'vpsops-tunnel')


def cpu_totals():
    fields = list(map(int, Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
    return sum(fields), sum(fields) - sum(fields[3:5]) - fields[7], fields[7]


def deliver(message, remaining=None):
    bot = runpy.run_path('/root/tgbot.py')
    users = set(bot['BOT_USERS'])
    return notify(bot, message, sorted(users if remaining is None else users.intersection(remaining)))


def cpu():
    past = load(GUARD / 'cpu-state.json', {})
    now = time.time()
    boot = BOOT.read_text().strip()
    current = cpu_totals()
    last = past.get('totals')
    if past.get('boot') != boot or not last or not 0 < now - past['time'] < 180:
        last = current
        time.sleep(3)
        current = cpu_totals()
        now = time.time()
    total, busy, steal = [new - old for new, old in zip(current, last)]
    if total <= 0:
        return
    pct, stolen = round(busy * 100 / total, 1), round(steal * 100 / total, 1)
    save(STATE / 'cpu.json', dict(percent=pct, steal=stolen, time=now))
    high = past.get('high', False)
    pending = past.get('pending')
    if pct >= 60 and not high:
        high = True
        pending = [f'🔴 VPS CPU {pct}% · threshold 60% · steal {stolen}%\n/panel', None]
    elif pct < 55 and high:
        high = False
        pending = [f'🟢 VPS CPU recovered: {pct}%\n/panel', None]
    if pending:
        remaining = deliver(*pending)
        pending = [pending[0], remaining] if remaining else None
    save(GUARD / 'cpu-state.json', dict(boot=boot, totals=current, time=now,
                                         high=high, pending=pending))
    security_alert()


def security_alert():
    findings = sorted(indicators())
    previous = load(GUARD / 'security-alert.json', {})
    if findings == previous.get('findings') and not previous.get('remaining'):
        return
    remaining = []
    if findings:
        recipients = previous.get('remaining') if findings == previous.get('findings') else None
        remaining = deliver('🔴 VPS Guard · known suspicious indicators\n'
                            + '\n'.join(findings[:16]), recipients)
    save(GUARD / 'security-alert.json', dict(findings=findings, remaining=remaining))


def run(*command, timeout=12):
    return subprocess.run(command, capture_output=True, text=True, timeout=timeout)


def inventory():
    result = {}
    for pattern in WATCH:
        for path in sorted(Path('/').glob(pattern.lstrip('/'))):
            try:
                st = path.lstat()
                if path.is_symlink():
                    value = os.readlink(path)
                elif stat.S_ISREG(st.st_mode) and st.st_size <= 2 * 1024 * 1024:
                    value = hashlib.sha256(path.read_bytes()).hexdigest()
                else:
                    continue
                result[str(path)] = [st.st_uid, stat.S_IMODE(st.st_mode), value]
            except FileNotFoundError:
                continue
    return result


def indicators():
    found = []
    known = ('/etc/systemd/system/systemd-objgc.service', '/usr/local/bin/polkitd',
             '/etc/cron.d/system-helper', '/root/.16', '/root/.X0-lock',
             '/var/tmp/snap', '/var/tmp/snapd', '/usr/local/bin/system-helper-run',
             '/usr/local/libexec/libbase.sh', '/usr/local/lib/libcommon.so',
             '/etc/profile.d/libbase.sh', '/etc/profile.d/libcommon.csh')
    for name in known:
        if os.path.lexists(name):
            found.append('Known suspicious path: ' + name)
    for name in ('system-helper.timer', 'system-helper.service'):
        unit = Path('/etc/systemd/system') / name
        if os.path.lexists(unit) and not (unit.is_symlink() and os.readlink(unit) == '/dev/null'):
            found.append('Known suspicious unit: ' + name)
    if Path('/etc/ld.so.preload').exists() and '/usr/local/lib/libcommon.so' in Path('/etc/ld.so.preload').read_text():
        found.append('Known suspicious library in global loader configuration')
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            target = os.readlink(proc / 'exe')
            if target.startswith('/memfd:kworker'):
                found.append('Suspicious kernel-like executable · PID ' + proc.name)
            elif target.split(' (deleted)', 1)[0] in known:
                found.append('Suspicious executable running · PID ' + proc.name)
        except OSError:
            pass
    return found


def access_summary():
    ssh = run('journalctl', '-u', 'ssh.service', '--since', '1 hour ago', '-q', '-o', 'cat')
    listeners = run('ss', '-H', '-lntu')
    if ssh.returncode or listeners.returncode:
        raise RuntimeError('Access telemetry unavailable')
    public = set()
    for line in listeners.stdout.splitlines():
        parts = line.split()
        host, _, port = parts[4].rpartition(':')
        if port.isdigit() and host.strip('[]') in ('0.0.0.0', '::', '*'):
            public.add(f'{parts[0]}/{port}')
    accepted = len(re.findall(r'\bAccepted (?:publickey|password|keyboard-interactive)', ssh.stdout))
    rejected = len(re.findall(r'\bFailed (?:publickey|password|keyboard-interactive)', ssh.stdout))
    return accepted, rejected, sorted(public)


def recover():
    for unit in SERVICES:
        status = run('systemctl', 'is-active', unit).stdout.strip()
        if status in ('inactive', 'failed'):
            result = run('systemctl', 'start', '--no-block', unit)
            print(unit, 'start queued' if result.returncode == 0 else 'start rejected', flush=True)


def audit():
    recover()
    previous = load(GUARD / 'audit-state.json', {})
    current = inventory()
    baseline = previous.get('inventory', current)
    changed = [key for key in sorted(set(baseline) | set(current))
               if current.get(key) != baseline.get(key)]
    flags = indicators()
    accepted, rejected, public = access_summary()
    result = run('systemctl', 'list-units', '--state=failed', '--no-legend', '--plain')
    if result.returncode:
        raise RuntimeError('Failed unit status unavailable')
    failed = [line.split()[0] for line in result.stdout.splitlines() if line.split()]
    checked = health()
    issues = [name for name, (ok, _) in checked.items() if not ok]
    usage = shutil.disk_usage('/')
    reading = load(STATE / 'cpu.json', {})
    cpu_text = f"{reading['percent']}%" if time.time() - reading.get('time', 0) < 150 else 'unavailable'
    lines = ['🔴 VPS Guard · review required' if flags or issues or failed or changed else '🟢 VPS Guard · hourly report',
             f'CPU {cpu_text} · disk free {usage.free / 2**30:.1f} GiB',
             f'SSH last hour: {accepted} successful, {rejected} rejected logins',
             'Wildcard listeners: ' + (', '.join(public) or 'none') + ' (host bind, not firewall reachability)',
             'Service checks: ' + (', '.join(issues) or 'OK'),
             'Failed units: ' + (', '.join(failed) or 'none')]
    lines.extend(flags[:8])
    if 'public' in previous and previous['public'] != public:
        lines.append('Wildcard listener list changed since last audit.')
    if changed:
        lines.append(f'Access/startup files changed: {len(changed)}')
        lines.extend(changed[:8])
    elif 'inventory' not in previous:
        lines.append('Access/startup baseline recorded.')
    message = '\n'.join(lines)[:3800]
    remaining = deliver(message)
    if not remaining:
        save(GUARD / 'audit-state.json', dict(inventory=current, public=public, time=time.time()))
    save(STATE / 'guard.json', dict(time=time.time(), issues=len(issues), findings=len(flags),
                                   failed=len(failed), changes=len(changed), notified=not remaining))
    if remaining:
        raise RuntimeError('Telegram delivery incomplete')
    print(f'Hourly audit sent: {len(issues)} service issues, {len(flags)} known indicators', flush=True)


def main():
    os.umask(0o077)
    GUARD.mkdir(mode=0o700, exist_ok=True)
    {'cpu': cpu, 'audit': audit}[sys.argv[1]]()


if __name__ == '__main__':
    main()
