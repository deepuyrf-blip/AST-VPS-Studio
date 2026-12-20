import getpass,json,os,re,tempfile
from pathlib import Path
import requests
os.umask(0o077)
def save(p,value):
    with tempfile.NamedTemporaryFile('w',dir=p.parent,delete=False) as f:f.write(value)
    os.replace(f.name,p)

def main():
    p=Path('/root/.config/ast-studio.json')
    cfg=json.loads(p.read_text()) if p.exists() else {}
    token=getpass.getpass('New bot token (hidden; blank keeps existing): ').strip() or cfg.get('telegram','')
    if not re.fullmatch(r'\d+:[A-Za-z0-9_-]{25,}',token):raise SystemExit('Invalid bot token format')
    try:
        bot=requests.get('https://api.telegram.org/bot'+token+'/getMe',timeout=15).json()['result']['username']
    except Exception:raise SystemExit('Telegram verification failed')
    print('Using @'+bot+'. Only run one polling server per bot.')
    owner=int(input('Owner Telegram user ID: ').strip() or cfg.get('owner',0))
    if owner<=0:raise SystemExit('Owner ID required')
    trusted=[int(x) for x in input('Other fully trusted Telegram IDs, comma separated (blank: none): ').split(',') if x.strip()]
    if any(i<=0 for i in trusted):raise SystemExit('Positive IDs only')
    labels=[x.strip() for x in input('Authorized OpenAI account labels for 95% auto-switch, comma separated (blank: disabled): ').split(',') if x.strip()]
    pwd=getpass.getpass('Local VNC password, exactly 8 printable ASCII characters: ')
    if not re.fullmatch('[!-~]{8}',pwd):raise SystemExit('Invalid VNC password')
    save(p,json.dumps(dict(telegram=token,owner=owner,trusted=trusted,labels=labels)))
    save(Path('/root/.local/state/colab-vnc.pass'),pwd+'\n')

if __name__=='__main__':main()
