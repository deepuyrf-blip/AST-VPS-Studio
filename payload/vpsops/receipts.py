from pathlib import Path
import re,json
PROJECTS=Path('/root/roblox-shorts-blender')
def check(condition):
    if not condition:raise ValueError('Invalid segment')
def read_json(p,cap):
    check(p.stat().st_size<=cap)
    return json.loads(p.read_text())
def project_dir(name):
    check(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}", name))
    path = PROJECTS / name
    check(path.resolve() == path and path.is_dir())
    return path


def progress(item):
    """Count only matching, non-overlapping segment receipts for this explicitly linked cut."""
    root = project_dir(item["project"])
    rev = item["revision"]
    check(re.fullmatch("[0-9a-f]{12,64}", rev))
    total = item["total"]
    check(type(total) is int and 0 < total <= 1000000)
    folder = root / "qa" / "renders" / rev / "final"
    check(folder.resolve() == folder)
    count, last, latest = 0, 0, 0
    spans = []
    for file in folder.glob("F*/verified.json"):
        check(file.resolve() == file)
        info = read_json(file, 2 * 1024 * 1024)
        a, b = info["span"]
        check(info["mode"] == "final" and info["revision"] == rev)
        check(type(a) is int and type(b) is int and 1 <= a < b <= total + 1)
        check(file.parent.name == f"F{a:04d}-{b-1:04d}" and info["frames"] == list(range(a, b)))
        check(re.fullmatch("[0-9a-f]{64}", info["receipt"]) and info["fps"] == 30)
        for name in ("master.mp4", "telegram.mp4"):
            clip = file.parent / name
            check(not clip.is_symlink() and clip.is_file() and
                  clip.stat().st_size == info["clips"][name]["bytes"] > 0)
        spans.append((a, b))
        latest = max(latest, file.stat().st_mtime)
    for a, b in sorted(spans):
        check(last <= a)
        count += b - a
        last = b
    return count, total, latest


