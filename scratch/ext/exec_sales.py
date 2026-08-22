"""Executed (not merely ordered) unit economics per player, via _commit_unit hook."""
import sys, os, collections
sys.path.insert(0,os.path.abspath("."))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
REF="data/external/reference-agents"
_orig = kg._commit_unit
LOG = collections.defaultdict(lambda: collections.defaultdict(lambda: [0,0.0]))
FARMS = {}
def hook(op,item,price,farm,private,market,shed_capacity=100):
    ok=_orig(op,item,price,farm,private,market,shed_capacity)
    if ok:
        pid = FARMS.get(id(farm),"?")
        LOG[pid][(op,item)][0]+=1; LOG[pid][(op,item)][1]+=price
    return ok
kg._commit_unit = hook

def run(a,b,seed=7000,tcsi=24):
    LOG.clear(); FARMS.clear()
    env=make("kaggriculture",configuration={"episodeSteps":720,"seed":seed,"townCenterSellInterval":tcsi},debug=False)
    env.reset(2)
    # tag farms by identity each step (engine deep-copies state, so re-tag)
    import kaggle_environments.envs.kaggriculture.kaggriculture as K
    orig_interp = K.interpreter
    def interp(state, env_, *a_, **k_):
        for i,s in enumerate(state):
            f=s.observation.get("farms")
            if f:
                for j,fm in enumerate(f): FARMS[id(fm)]=j
        return orig_interp(state, env_, *a_, **k_)
    K.interpreter = interp
    env.interpreter = interp
    env.run([a,b])
    K.interpreter = orig_interp
    return env.state[0].reward, env.state[1].reward

def report(tag,a,b):
    r=run(a,b)
    print(f"MARK ===== {tag} : p0=${r[0]:,.0f}  p1=${r[1]:,.0f} =====")
    for pid in (0,1):
        rows=LOG[pid]
        rev=sum(v[1] for (op,_),v in rows.items() if op=="SELL")
        cost=sum(v[1] for (op,_),v in rows.items() if op.startswith("BUY"))
        print(f"MARK  player{pid}: gross_sales=${rev:,.0f}  market_spend=${cost:,.0f}")
        for (op,item),(u,m) in sorted(rows.items(), key=lambda kv:-kv[1][1]):
            if u: print(f"MARK    {op:12s} {item:11s} units={u:>5} money=${m:>10,.0f} avg=${m/u:>7,.1f}")
report("OURS vs BROKER_BEA", "main.py", f"{REF}/broker_bea.py")
report("OURS vs FALLOW_FINN", "main.py", f"{REF}/fallow_finn.py")
