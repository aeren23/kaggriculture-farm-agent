import glob,os
from collections import defaultdict
import statistics as st
from kaggle_environments import make
P=["strawberry","wool","milk","melon","wheat"]
OPPS={"mirror (agent_route)":"agent_route/main.py","v48":"agent_v48/main.py"}
for f in sorted(glob.glob("docs/research/field_opponents/field_*.py")):
    OPPS[os.path.basename(f)[:-3]]=f
SEEDS=(7000,7003,11,16)
print(f"{'opponent':<26}{'our final':>11}{'opp final':>11}" + "".join(f"{p[:5]:>8}" for p in P))
print(f"{'':<26}{'':>11}{'':>11}" + "".join(f"{'min$':>8}" for p in P))
print("-"*(48+8*len(P)))
for label,path in OPPS.items():
    mn=defaultdict(list); ours=[]; theirs=[]
    for sd in SEEDS:
        try:
            env=make("kaggriculture",configuration={"seed":sd},debug=False)
            env.run(["agent_route/main.py",path])
        except Exception as e:
            print(f"{label:<26} FAILED {type(e).__name__}"); break
        lo=defaultdict(lambda:1e9)
        for s in env.steps:
            pr=(s[0]["observation"].get("market") or {}).get("prices") or {}
            for k,v in pr.items(): lo[k.lower()]=min(lo[k.lower()],v)
        for p in P: mn[p].append(lo[p])
        ours.append(env.steps[-1][0]["reward"] or 0)
        theirs.append(env.steps[-1][1]["reward"] or 0)
    else:
        print(f"{label:<26}{st.median(ours):>11,.0f}{st.median(theirs):>11,.0f}"
              + "".join(f"{st.median(mn[p]):>8,.0f}" for p in P))
print(f"\n{'LIVE (n=60, submission 55803849)':<26}{85345:>11,}{'~91,800':>11}"
      + "".join(f"{v:>8}" for v in [1,1,1,1,25]))
