"""Our SELL volume + realized revenue by item, uncontested (finn) vs contested (bea)."""
import sys, os, json, collections
sys.path.insert(0,os.path.abspath("."))
from kaggle_environments import make
import main as ours
REF="data/external/reference-agents"

def run(opp, seed=7000):
    log=collections.defaultdict(lambda: [0,0.0])   # item -> [units, revenue]
    last_obs={}
    def wrapped(obs, config=None):
        act = ours.agent(obs, config)
        last_obs['o']=obs; last_obs['a']=act
        return act
    env=make("kaggriculture",configuration={"episodeSteps":720,"seed":seed,"townCenterSellInterval":24},debug=False)
    env.run([wrapped, opp])
    # replay steps to attribute: use recorded actions in env.steps
    for step in range(len(env.steps)-1):
        obs=env.steps[step][0].observation
        act=env.steps[step+1][0].action if step+1 < len(env.steps) else None
        act=env.steps[step][0].action
        if not act: continue
        for o in (act.get("market") or []):
            if isinstance(o,list) and o and o[0]=="SELL":
                item=o[1]; qty=int(o[2] or 0)
                px=obs["market"]["prices"].get(item,0)
                log[item][0]+=qty; log[item][1]+=qty*px
    return log, env.state[0].reward

for name in ["fallow_finn","broker_bea"]:
    log,rew=run(f"{REF}/{name}.py")
    print(f"\n=== vs {name}: final ${rew:,.0f} ===")
    tot=sum(v[1] for v in log.values())
    for item,(u,r) in sorted(log.items(), key=lambda kv:-kv[1][1]):
        print(f"  {item:12s} units={u:>5}  approx_rev=${r:>10,.0f}  ({100*r/max(tot,1):>5.1f}%)")
    print(f"  TOTAL approx gross ${tot:,.0f}")
