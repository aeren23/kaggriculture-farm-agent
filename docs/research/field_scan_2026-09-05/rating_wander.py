"""How much does a single submission's rating wander, and how fast do episodes arrive?

Calibrates what can be read from a fresh submission after N hours. Without this, normal Elo
wander gets read as a result -- the exact error that made 1667.7 and 1442.9 look like a
verdict on two builds.
"""
import csv, os, statistics as st
from collections import defaultdict
D="data/external/episodes_0901"
ep_time={}
for r in csv.DictReader(open(os.path.join(D,"episodes.csv"),encoding="utf-8")):
    ep_time[int(r["episode_id"])]=(r["end_time"] or r["create_time"])[:19]
by_sub=defaultdict(list)
for r in csv.DictReader(open(os.path.join(D,"agents.csv"),encoding="utf-8")):
    if not r["submission_id"]: continue
    e=int(r["episode_id"])
    by_sub[int(r["submission_id"])].append((ep_time.get(e,""), float(r["rating_after"] or 0)))

# wander: for submissions with >= 20 sampled episodes, the spread of rating_after
spreads=[]; finals=[]
for s,v in by_sub.items():
    if len(v)<20: continue
    v=sorted(v)
    rr=[x for _,x in v if x]
    if len(rr)<20: continue
    spreads.append(max(rr)-min(rr))
    # late-window wander: last 20 episodes only
    late=rr[-20:]
    finals.append(max(late)-min(late))
print("submissions with >=20 sampled episodes: %d" % len(spreads))
print("rating spread over ALL sampled episodes   median %.0f   p90 %.0f"
      % (st.median(spreads), sorted(spreads)[int(.9*len(spreads))]))
print("rating spread over the LAST 20 episodes   median %.0f   p90 %.0f"
      % (st.median(finals), sorted(finals)[int(.9*len(finals))]))

# arrival rate: episodes per calendar day for the most-sampled submissions
rates=[]
for s,v in by_sub.items():
    days=defaultdict(int)
    for t,_ in v:
        if t: days[t[:10]]+=1
    if len(days)>=3: rates.append(st.median(days.values()))
print("\nsampled episodes per submission per day   median %.1f   p90 %.1f   (public sample only)"
      % (st.median(rates), sorted(rates)[int(.9*len(rates))]))
print("n = %d submissions with >=3 active days" % len(rates))
