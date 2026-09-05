"""Reconcile: how many episodes actually land in the first hours of a submission's life?"""
import csv, os, statistics as st, datetime as dt
from collections import defaultdict
D="data/external/episodes_0901"
ep_t={}
for r in csv.DictReader(open(os.path.join(D,"episodes.csv"),encoding="utf-8")):
    s=(r["end_time"] or r["create_time"])[:19]
    if s:
        try: ep_t[int(r["episode_id"])]=dt.datetime.fromisoformat(s)
        except Exception: pass
by=defaultdict(list)
for r in csv.DictReader(open(os.path.join(D,"agents.csv"),encoding="utf-8")):
    if not r["submission_id"]: continue
    t=ep_t.get(int(r["episode_id"]))
    if t: by[int(r["submission_id"])].append((t,float(r["rating_after"] or 0)))
c={h:[] for h in (3,6,12,24,48)}
first_r=[]; span=[]
for s,v in by.items():
    v=[x for x in sorted(v) if x[1]]
    if len(v)<40: continue
    t0=v[0][0]
    first_r.append(v[0][1])
    span.append((v[-1][0]-t0).total_seconds()/3600.0)
    for h in c: c[h].append(sum(1 for t,_ in v if (t-t0).total_seconds()<=h*3600))
print("population: %d submissions with >=40 sampled episodes\n" % len(first_r))
print("%-22s%12s%10s%10s" % ("sampled episodes by","median","p10","p90"))
print("-"*54)
for h in (3,6,12,24,48):
    g=sorted(c[h])
    print("%-22s%12.0f%10.0f%10.0f" % ("hour %d"%h, st.median(g), g[int(.1*len(g))], g[int(.9*len(g))]))
print("\nrating at the FIRST sampled episode: median %.0f  p10 %.0f  p90 %.0f"
      % (st.median(first_r), sorted(first_r)[int(.1*len(first_r))], sorted(first_r)[int(.9*len(first_r))]))
print("total lifespan sampled: median %.0f hours" % st.median(span))
