import csv,glob,json
from collections import defaultdict
import statistics as st
from kaggle_environments import make
P=["wheat","melon","strawberry","milk","wool","carrot"]
live=defaultdict(list)
for r in csv.DictReader(open("docs/replay-analyze-55803849/episode_market.csv",encoding="utf-8",errors="replace")):
    for p in P:
        for k in ("min","end","max"):
            v=r.get(f"price_{p}_{k}")
            if v: live[(p,k)].append(float(v))
        v=r.get(f"inv_{p}_end")
        if v: live[(p,"inv")].append(float(v))
def localmkt(opp,seeds=(7000,7003,11,16,42,3)):
    acc=defaultdict(list)
    for sd in seeds:
        env=make("kaggriculture",configuration={"seed":sd},debug=False)
        env.run(["agent_route/main.py",opp])
        mn=defaultdict(lambda:1e9); mx=defaultdict(float); end={}; inv={}
        for s in env.steps:
            m=s[0]["observation"].get("market") or {}
            pr=m.get("prices") or {}; iv=m.get("inventory") or {}
            for k,v in pr.items():
                k=k.lower(); mn[k]=min(mn[k],v); mx[k]=max(mx[k],v); end[k]=v
            for k,v in iv.items(): inv[k.lower()]=v
        for p in P:
            acc[(p,"min")].append(mn[p]); acc[(p,"max")].append(mx[p])
            acc[(p,"end")].append(end.get(p,0)); acc[(p,"inv")].append(inv.get(p,0))
    return acc
loc=localmkt("agent_route/main.py")
print("market conditions our sells actually meet (medians)\n")
print(f"{'product':<12}{'LIVE min':>10}{'LOCAL min':>11}{'LIVE end':>10}{'LOCAL end':>11}"
      f"{'LIVE inv':>10}{'LOCAL inv':>11}")
print("-"*75)
for p in P:
    print(f"{p:<12}{st.median(live[(p,'min')]):>10,.0f}{st.median(loc[(p,'min')]):>11,.0f}"
          f"{st.median(live[(p,'end')]):>10,.0f}{st.median(loc[(p,'end')]):>11,.0f}"
          f"{st.median(live[(p,'inv')]):>10,.0f}{st.median(loc[(p,'inv')]):>11,.0f}")
print("\ninv = market inventory at game end (higher = more glutted = both players dumped)")
