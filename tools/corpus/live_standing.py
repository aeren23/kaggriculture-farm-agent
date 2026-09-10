"""Are our submissions' live ratings mature, or is a frozen score being read as a verdict?"""
import csv, os, sys
from collections import defaultdict
D="data/external/episodes_0901"
OURS={55923346:"frontier",55868012:"v48",55803849:"melon20-revert",55784274:"route-upgrade",
      55750947:"W-5 ripeness",55727292:"agent_route+sync",55680246:"agent_route"}
rows=defaultdict(list)
with open(os.path.join(D,"agents.csv"),newline="",encoding="utf-8") as f:
    for r in csv.DictReader(f):
        s=int(r["submission_id"]) if r["submission_id"] else 0
        if s in OURS:
            rows[s].append((int(r["episode_id"]), float(r["rating_after"] or 0),
                            float(r["final_bank"] or 0)))
ep_time={}
with open(os.path.join(D,"episodes.csv"),newline="",encoding="utf-8") as f:
    for r in csv.DictReader(f):
        ep_time[int(r["episode_id"])]=r["end_time"] or r["create_time"]
print("%-18s%8s%12s%12s%12s%22s" % ("submission","eps","first rat","last rat","mean bank","last episode"))
print("-"*84)
for s,name in sorted(OURS.items(), key=lambda kv:-kv[0]):
    v=sorted(rows[s])
    if not v:
        print("%-18s%8s" % (name,"none")); continue
    ts=[ep_time.get(e,"") for e,_,_ in v]
    last=max(t for t in ts if t) if any(ts) else "?"
    print("%-18s%8d%12.1f%12.1f%12s%22s"
          % (name,len(v),v[0][1],v[-1][1],
             format(sum(b for _,_,b in v)/len(v),",.0f"), last[:19]))
    tail=[r for _,r,_ in v[-12:]]
    print("      last 12 ratings: %s" % " ".join("%.0f"%r for r in tail))
