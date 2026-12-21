import json, subprocess, sys, math, time, os
import requests

cli = "/root/.opencode/bin/opencode"
allowed = set(json.load(open("/root/.config/ast-studio.json")).get("labels",[]))

def accounts():
    env = dict(os.environ, OPENCODE_DISABLE_AUTOUPDATE="1")
    for key in ("MANAGERPID", "INVOCATION_ID", "JOURNAL_STREAM"):
        env.pop(key, None)
    # Background children can inherit stdout without keeping the CLI alive.
    with os.fdopen(os.memfd_create("oc-report"), "w+b") as output:
        subprocess.run([cli,"api","get","/api/credential"], timeout=35, check=True,
                       env=env, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.DEVNULL)
        output.seek(0)
        data = output.read()
    return [x for x in json.loads(data)["data"] if x["integrationID"]=="openai"]

def usage(x, windows=None):
    try:
        v=x["value"]
        r=requests.get("https://chatgpt.com/backend-api/wham/usage",
            headers={"Authorization":"Bearer "+v["access"],"ChatGPT-Account-Id":v["metadata"]["accountID"]},
            timeout=8,allow_redirects=False)
        if r.status_code!=200:
            print(x["label"],r.status_code)
            return
        d=r.json()["rate_limit"]
        nums=[]
        for k in ("primary_window","secondary_window"):
            if d.get(k) is None:
                continue
            w=d[k]
            p=float(w["used_percent"])
            if not math.isfinite(p) or not 0<=p<=100 or w["reset_at"]<=time.time():
                return
            nums.append(p)
            if windows is not None:
                windows[int(w["limit_window_seconds"])]=(p,int(w["reset_at"]))
        print(x["label"],x["active"],nums,d.get("allowed"))
        if nums:
            return max(nums) if d["allowed"] else 100
    except (requests.RequestException,ValueError,KeyError,TypeError):
        print(x["label"],"usage unavailable")

def main():
    rows=accounts()
    if "--audit" in sys.argv:
        for x in rows:
            if x["label"] in allowed:
                usage(x)
        return
    active=[x for x in rows if x["active"]]
    if len(active)!=1 or active[0]["label"] not in allowed:
        return
    old=active[0]
    if (usage(old) or 0)<95:
        return
    candidates=[]
    for x in rows:
        if x["active"] or x["label"] not in allowed:
            continue
        p=usage(x)
        if p is not None and p<95:
            candidates.append((p,x["id"],x["label"]))
    if not candidates:
        print("No eligible account")
        return
    _,target,label=min(candidates)
    if [x["id"] for x in accounts() if x["active"]]!=[old["id"]]:
        return
    subprocess.run([cli,"auth","switch","openai",target],check=True,timeout=15,stdin=subprocess.DEVNULL)
    if [x["id"] for x in accounts() if x["active"]]!=[target]:
        raise RuntimeError("Switch unconfirmed")
    print("Switched to",label)

if __name__=="__main__":
    main()
