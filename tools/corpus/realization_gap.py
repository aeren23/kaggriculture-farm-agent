import csv,json,glob
from collections import defaultdict
import statistics as st
from kaggle_environments import make
PROD=["wheat","carrot","melon","strawberry","milk","wool","egg"]
live=defaultdict(list)
for r in csv.DictReader(open("docs/replay-analyze-55803849/episode_features.csv",encoding="utf-8",errors="replace")):
    if r.get("is_ours")!="1": continue
    live["rev"].append(float(r["sell_revenue"])); live["units"].append(float(r["sell_units_total"]))
    live["final"].append(float(r["final_money"]))
    for p in PROD:
        v=r.get(f"sold_units_{p}")
        if v: live[p].append(float(v))
def local(path,opp,seeds=(7000,7003,11,16)):
    acc=defaultdict(list)
    for sd in seeds:
        env=make("kaggriculture",configuration={"seed":sd},debug=False)
        env.run([path,opp])
        rev=0; units=defaultdict(int)
        for t,s in enumerate(env.steps):
            for m in ((s[0].get("action") or {}).get("market") or []):
                pass
        # revenue must come from executed sells: use money delta attribution is unsafe;
        # instead read market price at the turn and the shed drop -> approximate via orders
        # capped by what the shed held.  Simpler: total revenue = final money + all spend.
        # Use the engine-visible proxy: sum over turns of (money increase) when a SELL was ordered.
        prev=None; rev=0
        for t,s in enumerate(env.steps):
            fm=s[0]["observation"]["farms"][0]; mon=fm["money"]
            if prev is not None and mon>prev: rev+=mon-prev
            prev=mon
        acc["rev"].append(rev); acc["final"].append(env.steps[-1][0]["reward"] or 0)
        for t,s in enumerate(env.steps):
            for m in ((s[0].get("action") or {}).get("market") or []):
                if m and m[0]=="SELL" and len(m)>2:
                    try: units[m[1].lower()]+=int(m[2])
                    except Exception: pass
        for p in PROD: acc[p].append(units.get(p,0))
        acc["units"].append(sum(units.values()))
    return acc
loc_mirror=local("agent_route/main.py","agent_route/main.py")
print(f"{'metric':<16}{'LIVE (n=60)':>14}{'LOCAL mirror':>14}{'delta':>12}")
print("-"*56)
for k,lab in (("final","final money"),("rev","gross inflow"),("units","SELL units ordered")):
    a=st.median(live[k]); b=st.median(loc_mirror[k])
    print(f"{lab:<16}{a:>14,.0f}{b:>14,.0f}{b-a:>12,.0f}")
print()
print(f"{'product':<16}{'LIVE units':>14}{'LOCAL units':>14}")
for p in PROD:
    if live[p] or loc_mirror[p]:
        print(f"{p:<16}{(st.median(live[p]) if live[p] else 0):>14,.0f}{(st.median(loc_mirror[p]) if loc_mirror[p] else 0):>14,.0f}")
print("\nNOTE: LIVE 'gross inflow' is sell_revenue from the extractor; LOCAL is summed positive")
print("money deltas -- comparable in magnitude, not identical definitions.")
