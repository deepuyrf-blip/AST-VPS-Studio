import os,re,subprocess,pathlib
root=pathlib.Path('/root/.local/state/vpsops')
root.mkdir(mode=0o700,exist_ok=True)
url=root/'url'
url.unlink(missing_ok=True)
p=subprocess.Popen(['/usr/local/bin/cloudflared','tunnel','--no-autoupdate','--protocol','http2','--metrics','127.0.0.1:19941','--url','http://127.0.0.1:18940'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
for line in p.stdout:
    m=re.search(r'https://[a-z0-9-]+\.trycloudflare\.com\b',line)
    if m:
        tmp=root/'url.tmp'
        tmp.write_text(m[0])
        tmp.replace(url)
        print('HTTPS endpoint registered',flush=True)
    elif 'ERR' in line:print('Tunnel connection warning',flush=True)
raise SystemExit(p.wait() or 1)
