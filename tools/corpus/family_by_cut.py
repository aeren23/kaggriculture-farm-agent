"""Do we actually hold a top family, or only its first four days?

`top100_families.py` clustered on `stream_h100` -- identical actions to turn 100, i.e. day 4.
The field scan's own reactivity result says top-500 teams share an opening 86% of the time and
only 9% by turn 400, so a t100 match is weak evidence of running the same route. This re-runs
the same clustering at every available cut.
"""
import csv, os
from collections import Counter, defaultdict
D="data/external/episodes_0901"
OURS={"1d2f338d76feabc4":"agent_route","eb87e7254ef1fe1e":"agent_v48",
      "ea7d40dcf32b3980":"agent_v48(alt)","1150e561cee76840":"agent_frontier"}
CUTS=["stream_h24","stream_h100","stream_h200","stream_h400","stream_h719"]

sub_team={}; ep_sub={}
for r in csv.DictReader(open(os.path.join(D,"agents.csv"),encoding="utf-8")):
    if r["submission_id"]:
        ep_sub[(int(r["episode_id"]),int(r["agent_index"]))]=int(r["submission_id"])
        sub_team[int(r["submission_id"])]=int(r["team_id"] or 0)
rating={}
for r in csv.DictReader(open(os.path.join(D,"teams.csv"),encoding="utf-8")):
    try: rating[int(r["team_id"])]=float(r["ladder_score"] or 0)
    except Exception: pass

team_hashes={c:defaultdict(Counter) for c in CUTS}
for r in csv.DictReader(open(os.path.join(D,"stream_hashes.csv"),encoding="utf-8")):
    sub=ep_sub.get((int(r["episode_id"]),int(r["seat"])))
    if sub is None: continue
    t=sub_team.get(sub,0)
    for c in CUTS:
        if r.get(c): team_hashes[c][t][r[c]]+=1

top=sorted(((v,k) for k,v in rating.items() if v), reverse=True)[:100]
print("teams with a rating: %d, top-100 cutoff %.0f\n" % (len(rating), top[-1][0] if top else 0))
print("%-14s%10s%12s%14s%38s" % ("cut","families","biggest","top100 seen","do we hold the biggest?"))
print("-"*90)
for c in CUTS:
    fam=defaultdict(list)
    seen=0
    for score,t in top:
        h=team_hashes[c].get(t)
        if not h: continue
        seen+=1
        fam[h.most_common(1)[0][0]].append((score,t))
    if not fam:
        print("%-14s  no coverage"%c); continue
    big=max(fam.items(), key=lambda kv: len(kv[1]))
    ours = OURS.get(big[0], "-- NO --")
    print("%-14s%10d%12d%14d%38s" % (c,len(fam),len(big[1]),seen,ours))
    hit=[(h,v) for h,v in fam.items() if h in OURS]
    for h,v in hit:
        print("      OURS %-16s %-18s %d top-100 teams, best %.0f"
              % (h, OURS[h], len(v), max(s for s,_ in v)))
    if not hit: print("      none of our four fingerprints appears in any top-100 family")
