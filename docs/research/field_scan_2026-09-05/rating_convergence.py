"""How many episodes before a submission's rating means anything?"""
import csv, os, statistics as st
from collections import defaultdict
D="data/external/episodes_0901"
ep_t={}
for r in csv.DictReader(open(os.path.join(D,"episodes.csv"),encoding="utf-8")):
    ep_t[int(r["episode_id"])]=(r["end_time"] or r["create_time"])[:19]
by=defaultdict(list)
for r in csv.DictReader(open(os.path.join(D,"agents.csv"),encoding="utf-8")):
    if not r["submission_id"]: continue
    by[int(r["submission_id"])].append((ep_t.get(int(r["episode_id"]),""), float(r["rating_after"] or 0)))
marks=[1,3,5,10,20,40]
gap={m:[] for m in marks}
for s,v in by.items():
    v=[x for x in sorted(v) if x[1]]
    if len(v)<50: continue
    final=st.median([r for _,r in v[-10:]])
    for m in marks:
        if len(v)>=m: gap[m].append(v[m-1][1]-final)
print("submissions with >=50 sampled episodes: %d\n" % len(gap[1]))
print("%-12s%14s%14s%14s" % ("after N eps","median gap","p10","p90"))
print("-"*54)
for m in marks:
    g=sorted(gap[m])
    if not g: continue
    print("%-12d%+14.0f%+14.0f%+14.0f"
          % (m, st.median(g), g[int(.1*len(g))], g[int(.9*len(g))]))
print("\n(gap = rating after N episodes MINUS its own converged rating)")
