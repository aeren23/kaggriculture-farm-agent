"""Does the shop draw predict our bank locally too, at n > 7?

The seven live replays say yes and are monotone, but n=7 with no control. This runs the
shipped agent_route build across many seeds, recording the shop composition it can SEE at
day 10 and the bank it ends with -- so the relationship is measured on the agent we would
actually change, not inferred from the field.
"""
import os, sys, statistics as st
from collections import Counter, defaultdict
REPO=os.path.abspath(".")
sys.path.insert(0,REPO)
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
assert hasattr(kg,"HINGE_GAIN"), "wrong engine"
DEMAND={"BAKERY":["EGG","WHEAT"],"BRUNCH_SPOT":["EGG","WHEAT","STRAWBERRY"],
        "FARMERS_MARKET":["WHEAT","CARROT","TOMATO","STRAWBERRY"],
        "ICE_CREAM_SHOP":["STRAWBERRY","MILK","WHEAT"],"PET_CAFE":["CARROT"],
        "PIZZA_SHOP":["MILK","TOMATO","WHEAT"],"SMOOTHIE_SHOP":["STRAWBERRY","MILK"],
        "YARN_STORE":["WOOL"]}
AGENT=os.path.join("build","p0_agent_route","main.py")
rows=[]
for seed in range(3000,3040):
    env=make("kaggriculture",configuration={"episodeSteps":720,"seed":seed})
    env.reset(2)
    env.run([AGENT,AGENT])
    steps=env.steps
    def shops(t):
        return (steps[t][0]["observation"].get("town") or {}).get("unlocked_shops") or []
    s10=shops(min(10*24+23,len(steps)-1)); sF=shops(len(steps)-1)
    m=steps[-1][0]["observation"].get("market") or {}
    px=(m.get("prices") or {})
    def b(sh,g): return sum(1 for s in sh if g in DEMAND.get(s,[]))
    rows.append((float(env.state[0].reward or 0), b(s10,"STRAWBERRY"), b(sF,"STRAWBERRY"),
                 b(s10,"WOOL"), b(sF,"WOOL"), b(s10,"MILK"),
                 float(px.get("STRAWBERRY",0) or 0), float(px.get("WOOL",0) or 0)))
    if len(rows)%10==0: print("  ...%d seeds" % len(rows), file=sys.stderr)
print("n = %d self-play episodes (agent_route vs itself)\n" % len(rows))
by=defaultdict(list)
for bank,s10,sF,w10,wF,m10,psx,pwx in rows: by[s10].append(bank)
print("%-28s%7s%14s%14s" % ("STRAWBERRY buyers at d10","n","median bank","mean final $"))
print("-"*64)
pxby=defaultdict(list)
for bank,s10,sF,w10,wF,m10,psx,pwx in rows: pxby[s10].append(psx)
for k in sorted(by):
    print("%-28d%7d%14s%14.0f" % (k,len(by[k]),format(st.median(by[k]),",.0f"),
                                  st.mean(pxby[k])))
wby=defaultdict(list); wpx=defaultdict(list)
for bank,s10,sF,w10,wF,m10,psx,pwx in rows: wby[wF].append(bank); wpx[wF].append(pwx)
print("\n%-28s%7s%14s%14s" % ("WOOL buyers (final)","n","median bank","mean final $"))
print("-"*64)
for k in sorted(wby):
    print("%-28d%7d%14s%14.0f" % (k,len(wby[k]),format(st.median(wby[k]),",.0f"),st.mean(wpx[k])))
def corr(a,b):
    ma,mb=st.mean(a),st.mean(b); sa,sb=st.pstdev(a),st.pstdev(b)
    return 0.0 if not sa or not sb else sum((x-ma)*(y-mb) for x,y in zip(a,b))/(len(a)*sa*sb)
banks=[r[0] for r in rows]
print("\ncorrelation of bank with STRAWBERRY buyers at d10 : %+.3f" % corr([r[1] for r in rows],banks))
print("correlation of bank with STRAWBERRY buyers final  : %+.3f" % corr([r[2] for r in rows],banks))
print("correlation of bank with WOOL buyers final        : %+.3f" % corr([r[4] for r in rows],banks))
print("bank spread across seeds: p10 %s  median %s  p90 %s"
      % tuple(format(sorted(banks)[int(p*len(banks))],",.0f") for p in (.1,.5,.9)))
