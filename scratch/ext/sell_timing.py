"""When do we sell each premium good, and at what price, contested vs not."""
import sys, os, collections
sys.path.insert(0,os.path.abspath("."))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
REF="data/external/reference-agents"
REAL={"f":None,"env":None,"day":0}
BY=collections.defaultdict(lambda: collections.defaultdict(lambda:[0,0.0]))
_pm=kg._process_market
def pm(state,env):
    if REAL["env"] is not None and env is REAL["env"]:
        REAL["f"]=state[0].observation["farms"]; REAL["day"]=state[0].observation["day"]
    else: REAL["f"]=None
    try: return _pm(state,env)
    finally: REAL["f"]=None
kg._process_market=pm
_cu=kg._commit_unit
def cu(op,item,price,farm,private,market,cap=100):
    b=farm["money"]; ok=_cu(op,item,price,farm,private,market,cap)
    r=REAL["f"]
    if ok and r is not None and op=="SELL":
        for i,x in enumerate(r):
            if x is farm:
                e=BY[(i,item)][REAL["day"]]; e[0]+=1; e[1]+=farm["money"]-b
    return ok
kg._commit_unit=cu
def run(opp,seed=7000):
    BY.clear()
    env=make("kaggriculture",configuration={"episodeSteps":720,"seed":seed,"townCenterSellInterval":24},debug=False)
    REAL["env"]=env; env.run(["main.py",opp]); return env
for opp,label in [(f"{REF}/broker_bea.py","CONTESTED (broker_bea)"),(f"{REF}/fallow_finn.py","UNCONTESTED (fallow_finn)")]:
    run(opp)
    print(f"MARK ===== {label} =====")
    for item in ["WOOL","MELON","MILK","FERTILIZER"]:
        d=BY[(0,item)]
        if not d: print(f"MARK  {item}: never sold"); continue
        tot_u=sum(v[0] for v in d.values()); tot_m=sum(v[1] for v in d.values())
        s=" ".join(f"d{k}:{v[0]}@${v[1]/v[0]:.0f}" for k,v in sorted(d.items()))
        print(f"MARK  {item:11s} total {tot_u:>3}u ${tot_m:>8,.0f} | {s}")
