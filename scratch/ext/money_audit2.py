"""Money-flow audit with a re-entrancy guard (agent/planner.py runs nested interpreter rollouts)."""
import sys, os, collections
sys.path.insert(0,os.path.abspath("."))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
REF="data/external/reference-agents"
CUR={"f":None}; DEPTH={"d":0}
LOG=collections.defaultdict(lambda: collections.defaultdict(lambda:[0,0.0]))
_pm=kg._process_market
def pm(state,env):
    DEPTH["d"]+=1
    if DEPTH["d"]==1: CUR["f"]=state[0].observation["farms"]
    try: return _pm(state,env)
    finally: DEPTH["d"]-=1
kg._process_market=pm
def pid(f):
    if DEPTH["d"]!=1: return None
    for i,x in enumerate(CUR["f"] or []):
        if x is f: return i
    return None
def wrap(orig, label=None, money_arg=0):
    def w(*a, **k):
        farm=a[money_arg]; b=farm["money"]; r=orig(*a,**k); p=pid(farm)
        if p is not None and farm["money"]!=b:
            key=label or f"{a[0]} {a[1]}"
            e=LOG[p][key]; e[0]+=1; e[1]+=farm["money"]-b
        return r
    return w
_cu=kg._commit_unit
def cu(op,item,price,farm,private,market,cap=100):
    b=farm["money"]; ok=_cu(op,item,price,farm,private,market,cap); p=pid(farm)
    if ok and p is not None:
        e=LOG[p][f"{op} {item}"]; e[0]+=1; e[1]+=farm["money"]-b
    return ok
kg._commit_unit=cu
kg._do_hire=wrap(kg._do_hire,"HIRE")
kg._do_buy_land=wrap(kg._do_buy_land,"BUY_LAND")

def report(tag,a,b,seed=7000):
    LOG.clear()
    env=make("kaggriculture",configuration={"episodeSteps":720,"seed":seed,"townCenterSellInterval":24},debug=False)
    env.run([a,b])
    print(f"MARK ===== {tag} (seed {seed}) =====")
    for p in (0,1):
        rows=LOG[p]; net=sum(v[1] for v in rows.values()); fin=env.state[p].reward
        rev=sum(v[1] for k,v in rows.items() if k.startswith("SELL"))
        print(f"MARK  player{p} final=${fin:,.0f} audited=${3000+net:,.0f} resid=${fin-3000-net:,.0f} | gross_sales=${rev:,.0f}")
        for k,(u,m) in sorted(rows.items(), key=lambda kv:-kv[1][1]):
            print(f"MARK    {k:22s} n={u:>5} net=${m:>11,.0f}")
report("OURS vs BROKER_BEA","main.py",f"{REF}/broker_bea.py")
report("OURS vs FALLOW_FINN","main.py",f"{REF}/fallow_finn.py")
