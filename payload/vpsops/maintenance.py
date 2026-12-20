import os,sys,time,secrets,json,subprocess,hashlib,tarfile,shutil,re,fcntl,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
from .monitor import STATE,PROJECTS,save,load

BACK=STATE/'snapshots'
KEY=STATE/'recovery.key'
HOME=Path('/root')
def clean():
    live=load(STATE/'live.json',{})
    stamp=time.time()
    why=''
    if stamp-live.get('ts',0)>120 or live.get('gpu') is None:why='No fresh monitor data'
    elif any(x.get('running') or x['type']!='Disconnected' for x in live['gpu']):why='Colab open · paused'
    elif live['render']['stage'] in ('rendering','preview','checking'):why='Production active · paused'
    removed=0;count=0
    if not why:
        opened=set()
        for f in Path('/proc').glob('[0-9]*/fd/*'):
            try:opened.add(os.readlink(f))
            except OSError:pass
        for p in PROJECTS.glob('*/control'):
            if p.resolve()!=p or not list(p.parent.glob('delivery/receipts/*Master*.json')):continue
            if any(x.stat().st_mtime>stamp-14*86400 for x in p.iterdir() if not x.is_symlink()):continue
            targets=list(p.glob('input-*.part'))+list((p.parent/'qa').rglob('*.part'))
            for q in targets:
                if q.resolve()!=q:continue
                if q.parent==p:
                    if not re.fullmatch(r'input-[a-f0-9]{12,64}-p\d+-(?:look|reel|motion|final)-[a-f0-9]+\.part',q.name):continue
                elif not re.fullmatch(r'.+\.(?:mp4|png|json|zip)\.[0-9]+\.part',q.name):continue
                if str(q) in opened or q.is_symlink() or not q.is_file():continue
                st=q.stat()
                if st.st_nlink==1 and st.st_mtime<stamp-14*86400:
                    q.unlink();count+=1;removed+=st.st_size
    save(STATE/'clean.json',dict(time=stamp,reason=why or 'Checked',count=count,bytes=removed))

if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1]=='clean':clean()
    else:raise SystemExit('Automatic backup disabled.')
