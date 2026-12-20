import json,os,grp
from pathlib import Path
os.umask(0o077)
cfg=json.load(open('/root/.config/ast-studio.json'))
slots=[cfg['owner'],*cfg['trusted']]
Path('/root/.local/state/video-muse/slots.json').write_text(json.dumps(dict(zip(map(str,slots),['one','two']))))
p=Path('/var/lib/muse-link/feed/view.json')
if not p.exists():
    p.write_text(json.dumps(dict(published=0,active=False,status={'last_recorded':['Waiting for first stage']},history=dict(completed_work=[],recent_stage_log=[],recent_topics_only=[],selected_notes=[]),memory=dict(saved_video_notes=[]))))
    os.chown(p,0,grp.getgrnam('muse-link').gr_gid)
    p.chmod(0o640)
