"""Provision the bridge's native token file without putting it in argv or logs."""
import os, secrets, string, sys
from pathlib import Path

def pairing(home, create):
    folder = home / '.antigem_bridge'
    path = folder / 'csrf_token.txt'
    if folder.is_symlink() or path.is_symlink():
        raise SystemExit('Unexpected link in pairing path')
    if create:
        folder.mkdir(mode=0o700, exist_ok=True)
        folder.chmod(0o700)
        if not path.exists():
            code = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))
            with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'w') as f:
                f.write(code)
    path.chmod(0o600)
    value = path.read_text().strip()
    if len(value) != 12 or not value.isascii() or not value.isalnum():
        raise SystemExit('Invalid AntiGem pairing file. No changes to code.')
    return value

if __name__ == '__main__':
    if sys.argv[1:] == ['init']:
        pairing(Path.home(), True)
    elif sys.argv[1:] == ['show'] and sys.stdout.isatty():
        print('AntiGem pairing code (private):', pairing(Path.home(), False))
    else:
        sys.exit('Use ast code in a private root terminal')
