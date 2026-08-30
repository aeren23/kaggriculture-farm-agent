import json,hashlib,glob,csv
from collections import Counter,defaultdict
import statistics as st
PRE=(24,100,200,400,719); CROPS={"CARROT","MELON","STRAWBERRY","TOMATO","WHEAT"}
name={}
for r in csv.DictReader(open("data/external/episodes_fresh/teams.csv",encoding="utf-8",errors="replace")):
    name[r["team_id"]]=(r["team_name"],r["ladder_score"])
def fp(steps,seat):
    h=hashlib.sha256(); row={}
    for t,s in enumerate(steps):
        if not t: continue
        a=s[seat].get("action") or {}
        h.update(json.dumps(a,sort_keys=True,separators=(",",":")).encode()); h.update(b"\0")
        if t in PRE: row[t]=h.hexdigest()[:16]
    return row
def prof(steps,seat):
    pl=Counter(); hires=0; crew=0; land=None
    for t,s in enumerate(steps):
        a=s[seat].get("action") or {}
        for u in [a.get("farmer")]+list(a.get("hands") or []):
            if u and u[0]=="PLANT" and len(u)>1 and u[1] in CROPS: pl[u[1]]+=1
        for m in (a.get("market") or []):
            if not m: continue
            if m[0]=="HIRE": hires+=1
            if m[0]=="BUY_LAND" and land is None: land=t//24
        crew=max(crew,len(a.get("hands") or []))
    return pl,hires,crew,land
print(f"{'team (rank, score)':<30}{'eps':>4}{'W-L':>7}{'bank':>9}{'opp':>9}{'margin':>8}"
      f"{'mel':>5}{'str':>5}{'wht':>5}{'car':>5}{'crew':>5}{'hire':>6}{'land':>5}")
FP={}
for tid in ["16714457","16705390","16644287","16711376","16734551"]:
    tname,score=name.get(tid,("?","?"))
    files=sorted(glob.glob(f"docs/web-search/top5_replays/team_{tid}/replays_raw/*.json"))
    B=[];O=[];W=0;L=0;P=defaultdict(list);H=[];C=[];LD=[];fps=defaultdict(Counter);mv=Counter();skip=0
    for f in files:
        rep=json.load(open(f,encoding="utf-8"))
        if "steps" not in rep: rep=rep.get("replay",rep)
        info=rep.get("info") or {}; tn=list(info.get("TeamNames") or [])
        if tname not in tn: skip+=1; continue
        seat=tn.index(tname); steps=rep["steps"]; rw=rep.get("rewards") or [0,0]
        mv[rep.get("module_version","?")]+=1
        b=rw[seat] or 0; o=rw[1-seat] or 0
        B.append(b);O.append(o); W+= b>o; L+= b<o
        pl,hi,cw,ld=prof(steps,seat)
        for c in CROPS: P[c].append(pl.get(c,0))
        H.append(hi);C.append(cw)
        if ld is not None: LD.append(ld)
        r=fp(steps,seat)
        for t in PRE:
            if t in r: fps[t][r[t]]+=1
    if not B: print(f"{tname[:28]:<30} no matching-seat episodes ({skip} skipped)"); continue
    FP[f"{tname[:20]} ({score})"]=(fps,len(B))
    print(f"{(tname[:20]+' ('+str(score)+')'):<30}{len(B):>4}{f'{W}-{L}':>7}"
          f"{st.median(B):>9,.0f}{st.median(O):>9,.0f}{st.median([b-o for b,o in zip(B,O)]):>8,.0f}"
          f"{st.median(P['MELON']):>5.0f}{st.median(P['STRAWBERRY']):>5.0f}{st.median(P['WHEAT']):>5.0f}"
          f"{st.median(P['CARROT']):>5.0f}{st.median(C):>5.0f}{st.median(H):>6.0f}"
          f"{(st.median(LD) if LD else -1):>5.0f}   engine {dict(mv)}")
print("\n=== distinct action-streams across that team's OWN episodes (scripted <-> reactive) ===")
print(f"{'team':<30}"+"".join(f"{'t'+str(t):>9}" for t in PRE))
for lab,(d,n) in FP.items():
    print(f"{lab:<30}"+"".join(f"{len(d[t]):>5}/{n:<3}" for t in PRE))
