"""Exact per-player money-flow audit: every credit and debit the engine can make.

Hooks the engine's only three money-mutating paths (`_commit_unit`, `_do_hire`,
`_do_buy_land`) and reconciles them against final bank. A correct run prints
`resid=$0` for BOTH players -- treat any nonzero residual as an instrumentation bug,
not a finding (development rule 6).

    uv run python docs/research/bench_money_audit.py

CRITICAL INSTRUMENTATION HAZARD -- read before reusing this pattern.
`agent/planner.py` calls the real `interpreter()` on deep-copied state, so the engine's
market functions run MANY extra times per turn, on copies, inside our own agent's
decision. A naive hook counts those rollouts as real trades: the first version of this
script over-credited us by $15,320/season and reported 195 MILK where the true figure is
135. The fix is the `REAL["env"]` identity check below -- attribute a commit only when
`_process_market` was entered with the real env object. A depth/re-entrancy guard is NOT
sufficient, because the rollout is a top-level call from the agent, not a nested one.
"""
import sys, os, collections
sys.path.insert(0,os.path.abspath("."))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
REF="data/external/reference-agents"
REAL={"f":None,"env":None}
_pm=kg._process_market
def pm(state,env):
    if REAL["env"] is not None and env is REAL["env"]:
        REAL["f"]=state[0].observation["farms"]
    else:
        REAL["f"]=None
    try:
        return _pm(state,env)
    finally:
        REAL["f"]=None
kg._process_market=pm
LOG=collections.defaultdict(lambda: collections.defaultdict(lambda:[0,0.0]))
def pid(f):
    r=REAL["f"]
    if r is None: return None
    for i,x in enumerate(r):
        if x is f: return i
    return None
_cu=kg._commit_unit
def cu(op,item,price,farm,private,market,cap=100):
    b=farm["money"]; ok=_cu(op,item,price,farm,private,market,cap); p=pid(farm)
    if ok and p is not None:
        e=LOG[p][f"{op} {item}"]; e[0]+=1; e[1]+=farm["money"]-b
    return ok
kg._commit_unit=cu
_dh=kg._do_hire
def dh(farm,private,bs,mult=kg.FARM_HAND_COST_MULT):
    b=farm["money"]; _dh(farm,private,bs,mult); p=pid(farm)
    if p is not None and farm["money"]!=b:
        e=LOG[p]["HIRE"]; e[0]+=1; e[1]+=farm["money"]-b
kg._do_hire=dh
_dl=kg._do_buy_land
def dl(farm,bs):
    b=farm["money"]; _dl(farm,bs); p=pid(farm)
    if p is not None and farm["money"]!=b:
        e=LOG[p]["BUY_LAND"]; e[0]+=1; e[1]+=farm["money"]-b
kg._do_buy_land=dl

def report(tag,a,b,seed=7000):
    LOG.clear()
    env=make("kaggriculture",configuration={"episodeSteps":720,"seed":seed,"townCenterSellInterval":24},debug=False)
    REAL["env"]=env
    env.run([a,b])
    print(f"MARK ===== {tag} (seed {seed}) =====")
    for p in (0,1):
        rows=LOG[p]; net=sum(v[1] for v in rows.values()); fin=env.state[p].reward
        rev=sum(v[1] for k,v in rows.items() if k.startswith("SELL"))
        cost=-sum(v[1] for k,v in rows.items() if not k.startswith("SELL"))
        print(f"MARK  p{p} final=${fin:,.0f} audited=${3000+net:,.0f} resid=${fin-3000-net:,.0f} | sales=${rev:,.0f} costs=${cost:,.0f}")
        for k,(u,m) in sorted(rows.items(), key=lambda kv:-kv[1][1]):
            print(f"MARK    {k:22s} n={u:>5} net=${m:>11,.0f}")
report("OURS vs BROKER_BEA","main.py",f"{REF}/broker_bea.py")
report("OURS vs FALLOW_FINN","main.py",f"{REF}/fallow_finn.py")
