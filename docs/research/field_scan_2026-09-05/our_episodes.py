"""Our episodes: did we win, lose, or fail? Bank against the opponent's, per submission."""
import csv, os
from collections import defaultdict
D="data/external/episodes_0901"
OURS={55923346:"frontier",55868012:"v48",55803849:"melon20-rev",55784274:"route-upg",
      55750947:"W-5",55727292:"agent_route+sync",55680246:"agent_route"}
out=defaultdict(list)
with open(os.path.join(D,"episodes.csv"),newline="",encoding="utf-8") as f:
    for r in csv.DictReader(f):
        for seat in (0,1):
            s=r["sub_%d"%seat]
            if s and int(s) in OURS:
                mine=float(r["bank_%d"%seat] or 0); opp=float(r["bank_%d"%(1-seat)] or 0)
                oppr=float(r["rating_%d"%(1-seat)] or 0)
                out[int(s)].append((mine,opp,oppr,r["state"],r["end_time"][:10]))
print("%-18s%5s%6s%6s%12s%12s%12s" % ("submission","eps","W","L","our bank","opp bank","opp rating"))
print("-"*74)
for s,name in sorted(OURS.items(), key=lambda kv:-kv[0]):
    v=out[s]
    if not v: print("%-18s%5s  (no public episodes sampled)"%(name,"0")); continue
    w=sum(1 for m,o,_,_,_ in v if m>o); l=sum(1 for m,o,_,_,_ in v if m<o)
    print("%-18s%5d%6d%6d%12s%12s%12.0f"
          % (name,len(v),w,l,
             format(sum(m for m,_,_,_,_ in v)/len(v),",.0f"),
             format(sum(o for _,o,_,_,_ in v)/len(v),",.0f"),
             sum(r for _,_,r,_,_ in v)/len(v)))
    for m,o,r,st,d in v[-8:]:
        print("      %s  ours %9s  opp %9s (rated %4.0f)  %s" % (d,format(m,",.0f"),format(o,",.0f"),r,"WIN " if m>o else "loss"))
