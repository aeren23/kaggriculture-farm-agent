import json,glob,csv
from collections import defaultdict
import statistics as st
from kaggle_environments import make
name={}
for r in csv.DictReader(open("data/external/episodes_fresh/teams.csv",encoding="utf-8",errors="replace")):
    name[r["team_id"]]=r["team_name"]
MS=[5,10,15,20,25]
def money_by_day(steps,seat):
    m={}
    for t,s in enumerate(steps):
        try: m[t//24]=s[0]["observation"]["farms"][seat]["money"]
        except Exception: pass
    return m
rows={}
for tid in ["16714457","16705390","16644287"]:
    tn=name[tid]; acc=defaultdict(list)
    for f in sorted(glob.glob(f"docs/web-search/top5_replays/team_{tid}/replays_raw/*.json")):
        rep=json.load(open(f,encoding="utf-8"))
        if "steps" not in rep: rep=rep.get("replay",rep)
        ns=list((rep.get("info") or {}).get("TeamNames") or [])
        if tn not in ns: continue
        m=money_by_day(rep["steps"],ns.index(tn))
        for d in MS:
            if d in m: acc[d].append(m[d])
        acc["final"].append((rep.get("rewards") or [0,0])[ns.index(tn)] or 0)
    rows[tn+" [live]"]=acc
ours=defaultdict(list)
for r in csv.DictReader(open("docs/replay-analyze-55803849/episode_features.csv",encoding="utf-8",errors="replace")):
    if r.get("is_ours")!="1": continue
    for d in MS:
        if r.get(f"money_day{d}"): ours[d].append(float(r[f"money_day{d}"]))
    if r.get("final_money"): ours["final"].append(float(r["final_money"]))
rows["OURS shipped [live, n=%d]"%len(ours['final'])]=ours
for label,path in (("agent_route [LOCAL]","agent_route/main.py"),("agent_v48 [LOCAL]","agent_v48/main.py")):
    acc=defaultdict(list)
    for sd in (7000,7003,11,16):
        env=make("kaggriculture",configuration={"seed":sd},debug=False)
        env.run([path,"agent_route/main.py"])
        m=money_by_day(env.steps,0)
        for d in MS:
            if d in m: acc[d].append(m[d])
        acc["final"].append(env.steps[-1][0]["reward"] or 0)
    rows[label]=acc
hdr=f"{'agent':<34}"+"".join(f"{'d'+str(d):>11}" for d in MS)+f"{'final':>11}"
print(hdr); print("-"*len(hdr))
for k,a in rows.items():
    print(f"{k[:32]:<34}"+"".join(f"{st.median(a[d]):>11,.0f}" if a[d] else f"{'-':>11}" for d in MS)
          +(f"{st.median(a['final']):>11,.0f}" if a['final'] else f"{'-':>11}"))
