"""How fast is the ladder inflating? A fixed agent lost 396 points in 13 days."""
import csv, os, statistics as st
from collections import defaultdict
D="data/external/episodes_0907"
byday=defaultdict(list)
for r in csv.DictReader(open(os.path.join(D,"episodes.csv"),encoding="utf-8")):
    d=(r["end_time"] or r["create_time"])[:10]
    if not d: continue
    for seat in (0,1):
        v=r["rating_%d"%seat]
        if v:
            try: byday[d].append(float(v))
            except Exception: pass
def q(v,p):
    v=sorted(v); return v[max(0,min(len(v)-1,int(p*len(v))))]
print("%-12s%8s%10s%10s%10s%10s" % ("date","n","median","p75","p90","p99"))
print("-"*60)
days=sorted(k for k in byday if k>="2026-08-15")
for d in days:
    v=byday[d]
    if len(v)<200: continue
    print("%-12s%8d%10.0f%10.0f%10.0f%10.0f"
          % (d,len(v),st.median(v),q(v,.75),q(v,.90),q(v,.99)))
