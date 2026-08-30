import csv
from collections import defaultdict, Counter
import statistics as st
D="data/external/episodes_fresh"
WIN={f"2026-08-{d}" for d in range(22,29)}
teams={}
for r in csv.DictReader(open(f"{D}/teams.csv",encoding="utf-8",errors="replace")):
    if r["ladder_score"]: teams[r["team_id"]]=(r["team_name"],float(r["ladder_score"]))
seat={}
for r in csv.DictReader(open(f"{D}/episodes.csv",encoding="utf-8",errors="replace")):
    if r["type"]!="EPISODE_TYPE_PUBLIC": continue
    day=r["create_time"][:10]
    if day not in WIN: continue
    for s in (0,1):
        try: rt=float(r[f"rating_{s}"])
        except (ValueError,TypeError): rt=None
        seat[(r["episode_id"],str(s))]=(r[f"sub_{s}"],r[f"team_{s}"],rt)
sub_rt=defaultdict(list); sub_h=defaultdict(Counter); sub_team={}
for r in csv.DictReader(open(f"{D}/stream_hashes.csv",encoding="utf-8",errors="replace")):
    k=(r["episode_id"],r["seat"]); m=seat.get(k)
    if not m or r["turns"]!="719": continue
    sub,tid,rt=m; sub_team[sub]=tid
    if rt is not None: sub_rt[sub].append(rt)
    if r["stream_h100"]: sub_h[sub][r["stream_h100"]]+=1
MIN=10
subs=[s for s in sub_rt if len(sub_rt[s])>=MIN and sub_h[s]]
print(f"WINDOW 2026-08-22..28 only.  submissions with >={MIN} rated complete episodes: {len(subs)}")
allv=sorted(st.median(sub_rt[s]) for s in subs)
print(f"population median {st.median(allv):.0f}  p75 {allv[len(allv)*3//4]:.0f}  "
      f"p90 {allv[len(allv)*9//10]:.0f}  p99 {allv[int(len(allv)*.99)]:.0f}  max {max(allv):.0f}")
print(f"share >=2600: {sum(1 for x in allv if x>=2600)/len(allv)*100:.1f}%   "
      f">=2820 (top-10 cut): {sum(1 for x in allv if x>=2820)/len(allv)*100:.2f}%\n")
fam=defaultdict(list)
for s in subs: fam[sub_h[s].most_common(1)[0][0]].append(s)
rows=[]
for h,mem in fam.items():
    if len(mem)<4: continue
    v=sorted(st.median(sub_rt[s]) for s in mem)
    rows.append((st.median(v),h,len(mem),v[len(v)//4],v[len(v)*3//4],max(v),
                 sum(1 for x in v if x>=2600)/len(v)*100))
rows.sort(reverse=True)
LBL={"eb87e7254ef1fe1e":"<-- v48","1d2f338d76feabc4":"<-- OUR SHIPPED",
     "97868990f2d1f0ac":"(was TOP-A)","fec859248599fc59":"(was TOP-B)"}
print(f"{'h100':<18}{'n_sub':>6}{'median':>9}{'p25':>8}{'p75':>8}{'max':>8}{'>=2600':>8}  note")
for med,h,n,p25,p75,mx,top in rows[:20]:
    print(f"{h:<18}{n:>6}{med:>9.0f}{p25:>8.0f}{p75:>8.0f}{mx:>8.0f}{top:>7.0f}%  {LBL.get(h,'')}")
for h,l in LBL.items():
    if not any(r[1]==h for r in rows[:20]):
        m=[r for r in rows if r[1]==h]
        if m: med,_,n,p25,p75,mx,top=m[0]; print(f"{h:<18}{n:>6}{med:>9.0f}{p25:>8.0f}{p75:>8.0f}{mx:>8.0f}{top:>7.0f}%  {l}")
        else:
            mem=fam.get(h,[])
            print(f"{h:<18}{len(mem):>6}{'(<4 subs in window)':>33}  {l}")
