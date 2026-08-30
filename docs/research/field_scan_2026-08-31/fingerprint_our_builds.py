import json,hashlib,os,sys
from kaggle_environments import make
PRE=(24,48,100,136,200,300,400,719)
def sh(steps,seat):
    h=hashlib.sha256(); row={}
    for t,step in enumerate(steps):
        if not t: continue
        a=step[seat].get("action") or {}
        h.update(json.dumps(a,sort_keys=True,separators=(",",":")).encode()); h.update(b"\0")
        if t in PRE: row[f"h{t}"]=h.hexdigest()[:16]
    return row
AGENTS={"v48":"agent_v48/main.py","shipped":"agent_route/main.py"}
SEEDS=[7000,7003,11,16,42]
res={}
for name,path in AGENTS.items():
    print(f"\n=== {name} ({path}) ===")
    per={}
    for sd in SEEDS:
        env=make("kaggriculture",configuration={"seed":sd},debug=False)
        env.run([path,"agent_route/main.py"])
        r=sh(env.steps,0)
        per[sd]=r
        print(f"  seed {sd:>5}: h24={r.get('h24')} h100={r.get('h100')} h200={r.get('h200')} h400={r.get('h400')}")
    for p in ("h24","h100","h200","h400","h719"):
        vals={per[s].get(f"{p}") for s in SEEDS}
        print(f"  {p}: {len(vals)} distinct across {len(SEEDS)} seeds")
    res[name]=per
json.dump({k:{str(s):v for s,v in p.items()} for k,p in res.items()},open("/tmp/our_fp.json","w"))
