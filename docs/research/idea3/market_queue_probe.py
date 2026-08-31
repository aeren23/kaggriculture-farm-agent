import os,statistics as st
from collections import Counter
from kaggle_environments import make
import kaggle_environments.envs.kaggriculture.kaggriculture as kg
assert hasattr(kg,"HINGE_GAIN")
CAP=10
full=0; turns=0; comp=Counter(); full_comp=Counter()
sell_units_ordered=Counter(); executed=Counter()
for sd in (7000,7003,11,16):
    env=make("kaggriculture",configuration={"seed":sd},debug=False)
    env.run(["agent_route/main.py","agent_v48/main.py"])
    for t,s in enumerate(env.steps):
        orders=((s[0].get("action") or {}).get("market") or [])
        if not orders: continue
        turns+=1
        n=len(orders)
        if n>=CAP:
            full+=1
            for o in orders:
                if isinstance(o,list) and o: full_comp[o[0] if o[0]!="SELL" else f"SELL {o[1]}"]+=1
        for o in orders:
            if isinstance(o,list) and o:
                comp[o[0] if o[0]!="SELL" else f"SELL {o[1]}"]+=1
print(f"turns issuing market orders: {turns}")
print(f"turns at the {CAP}-order cap: {full}  ({full/turns*100:.1f}%)")
print("\ncomposition of ALL market orders:")
for k,v in comp.most_common(12): print(f"   {k:<22}{v:>7}  {v/sum(comp.values())*100:>5.1f}%")
if full:
    print(f"\ncomposition of orders on turns AT the cap:")
    for k,v in full_comp.most_common(12): print(f"   {k:<22}{v:>7}  {v/sum(full_comp.values())*100:>5.1f}%")
else:
    print("\nThe queue is NEVER full -- fertilizer orders cannot be crowding anything out.")
