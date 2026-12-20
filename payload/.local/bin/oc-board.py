import runpy,html,time,datetime,pathlib
from concurrent.futures import ThreadPoolExecutor
q=runpy.run_path('/root/.local/bin/oc-quota.py')
if not q['allowed']:q['allowed']={'Configure account labels with ast configure'}
rows={x['label']:x for x in q['accounts']() if x['label'] in q['allowed']}
def stamp(t):
    return datetime.datetime.utcfromtimestamp(t+19800).strftime('%d %b, %I:%M %p')
def signal(windows):
    used=max((windows[k][0] for k in (18000,604800) if k in windows),default=0)
    if used>=100:
        return '🔴 <b>RED ZONE</b>'
    if not {18000,604800}.issubset(windows):
        return '❔'
    return '🟢'*(4-int(used//25))

def card(name):
    x=rows.get(name)
    windows={}
    if x:
        q['usage'](x,windows)
    badge='<b>ACTIVE</b>' if x and x['active'] else ''
    lines=[signal(windows)+' <b>'+html.escape(name)+'</b>'+(' · Active' if badge else '')]
    s=f'<section>{badge}<strong>{html.escape(name)}</strong>'
    for length,label in [(18000,'5 hours'),(604800,'Weekly')]:
        if length not in windows:
            lines.append(label+': unavailable')
            s+=f'<p>{label} · Unavailable</p>'
            continue
        p,t=windows[length]
        lines.append(f'{label}: {p:g}% used · {100-p:g}% left\nReset: {stamp(t)}')
        color='#ff8276' if p>=95 else '#ffc367' if p>=80 else '#52ddbc'
        s+=f'<p><em style="color:{color}">{p:g}% used</em>{label}</p><div><i style="width:{p}%;background:{color}"></i></div><small>{100-p:g}% left · Resets {stamp(t)}</small>'
    return s+'</section>', '\n'.join(lines)
page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="60"><meta name="referrer" content="no-referrer"><title>OpenAI usage</title>
<style>body{background:#0a1019;color:#edf4ff;font:16px system-ui;margin:24px auto;padding:0 16px;max-width:760px}h1{letter-spacing:-1px;margin:0 0 6px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(310px,100%),1fr));gap:14px;margin-top:20px}section{background:#131e2d;border:1px solid #29394b;border-radius:18px;padding:18px}small,header{color:#a7bacf;font-size:13px}b,em{float:right;color:#52ddbc;font-style:normal}b{font-size:11px;letter-spacing:1px}div,i{display:block;height:6px;border-radius:6px;background:#314051;margin:6px 0}p{margin:16px 0 0;font-size:14px}strong{font-size:18px}</style><h1>OpenAI usage</h1>'''
with ThreadPoolExecutor(5) as pool:
    sections,messages=zip(*pool.map(card,sorted(q['allowed'],key=lambda n:(not rows.get(n,{}).get('active'),n.lower()))))
cards=''.join(sections)
report=pathlib.Path('/root/.cache/oc-limit.tmp')
report.write_text(f'<b>OpenAI limits</b> · {stamp(time.time())} IST\nReset times: IST\n\n'+'\n\n'.join(messages))
report.replace('/root/.cache/oc-limit.txt')
page+=f'<header>Updated {stamp(time.time())} IST · Refreshes every minute<br>All reset times in IST · Switch threshold 95%</header><main>{cards}</main></html>'
tmp=pathlib.Path('/root/.cache/oc-board.tmp')
tmp.write_text(page)
tmp.replace('/root/.cache/oc-board.html')
