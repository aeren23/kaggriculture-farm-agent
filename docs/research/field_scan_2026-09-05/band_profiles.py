"""Median board is identical across bands. So where does 1,400 rating points live?"""
import csv, os, statistics as st
from collections import defaultdict
D="data/external/episodes_0901"
OURS={55923346:"frontier",55868012:"v48",55727292:"agent_route+sync",55750947:"W-5",55680246:"agent_route"}
ep_sub={}; sub_team={}
for r in csv.DictReader(open(os.path.join(D,"agents.csv"),encoding="utf-8")):
    if r["submission_id"]:
        ep_sub[(int(r["episode_id"]),int(r["agent_index"]))]=int(r["submission_id"])
        sub_team[int(r["submission_id"])]=int(r["team_id"] or 0)
rating={}
for r in csv.DictReader(open(os.path.join(D,"teams.csv"),encoding="utf-8")):
    try: rating[int(r["team_id"])]=float(r["ladder_score"] or 0)
    except Exception: pass
F=["tiles_planted","plants_strawberry","plants_melon","plants_wheat","peak_crew","final_money"]
groups=defaultdict(lambda: defaultdict(list))
for r in csv.DictReader(open(os.path.join(D,"episode_features.csv"),encoding="utf-8")):
    sub=ep_sub.get((int(r["episode_id"]),int(r["seat"])))
    if sub is None: continue
    if sub in OURS: g="US"
    else:
        sc=rating.get(sub_team.get(sub,0),0)
        if not sc: continue
        g=("top-10" if sc>2830 else "top-100" if sc>2591 else "2000-2591" if sc>2000
           else "1500-2000" if sc>1500 else "1000-1500" if sc>1000 else None)
        if g is None: continue
    for k in F:
        try: groups[g][k].append(float(r[k] or 0))
        except Exception: pass
def q(v,p): 
    v=sorted(v); return v[max(0,min(len(v)-1,int(p*len(v))))]
head="%-12s%7s%8s%8s%8s%7s%11s%11s%11s%9s"%("group","n","tiles","STRAW","WHEAT","crew","money p10","money med","money p90","sd")
print(head); print("-"*len(head))
for g in ["top-10","top-100","2000-2591","1500-2000","1000-1500","US"]:
    d=groups[g]; m=d.get("final_money") or []
    if not m: continue
    print("%-12s%7d%8.0f%8.0f%8.0f%7.0f%11s%11s%11s%9s"
          % (g,len(m),st.median(d["tiles_planted"]),st.median(d["plants_strawberry"]),
             st.median(d["plants_wheat"]),st.median(d["peak_crew"]),
             format(q(m,.10),",.0f"),format(st.median(m),",.0f"),format(q(m,.90),",.0f"),
             format(st.pstdev(m),",.0f")))
