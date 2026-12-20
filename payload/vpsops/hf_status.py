"""Outbound health only. No remote commands or personal data."""
import json,time,os,getpass,sys,hashlib
from pathlib import Path
from huggingface_hub import HfApi

def main():
    os.umask(0o077)
    settings=Path('/root/.config/ast-hf.json')
    root=Path('/root/.local/state/vpsops')
    if '--setup' in sys.argv:
        token=getpass.getpass('Hugging Face token for private status dataset: ').strip()
    else:
        token=json.loads(settings.read_text())['token']
    if not token.startswith('hf_'):raise ValueError()
    api=HfApi(endpoint='https://huggingface.co',token=token)
    name=api.whoami()['name']+'/ast-studio-status'
    if '--setup' in sys.argv:
        api.create_repo(repo_id=name,private=True,repo_type='dataset',exist_ok=True)
    if api.dataset_info(name).private is not True:raise ValueError()
    live=json.loads((root/'live.json').read_text())
    status={'healthy':all(s[0] for s in live['checks'].values()),'fresh':time.time()-live['ts']<120,
            'services':len(live['checks']),'gpu_attached':any(g['type']=='GPU' for g in live['gpu'] or [])}
    stamp=root/'hf-last'
    digest=hashlib.sha256(json.dumps(status,sort_keys=True).encode()).hexdigest()
    if '--setup' in sys.argv or not stamp.exists() or stamp.read_text()!=digest or time.time()-stamp.stat().st_mtime>21600:
        status['checked_at']=int(live['ts'])
        api.upload_file(path_or_fileobj=json.dumps(status).encode(),path_in_repo='health.json',repo_id=name,repo_type='dataset')
        stamp.write_text(digest)
    if '--setup' in sys.argv:
        settings.write_text(json.dumps({'token':token}))
        print('Private status feed connected.')

if __name__=='__main__':
    try:main()
    except Exception as exc:raise SystemExit('HF status failed: '+type(exc).__name__)
