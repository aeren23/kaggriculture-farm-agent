"""Is our bank variance driven by the town's shop draw -- which is visible from day 1?

Each shop demands a fixed basket. WOOL has exactly one buyer (YARN_STORE); if it never
unlocks, wool has ZERO drain and any unit sold is permanent glut. STRAWBERRY has four,
MILK three. The draw is exogenous, but it is also OBSERVABLE in obs["town"].
"""
import json, os
from collections import Counter
R="data/external/our_replays"
DEMAND={"BAKERY":["EGG","WHEAT"],"BRUNCH_SPOT":["EGG","WHEAT","STRAWBERRY"],
        "FARMERS_MARKET":["WHEAT","CARROT","TOMATO","STRAWBERRY"],
        "ICE_CREAM_SHOP":["STRAWBERRY","MILK","WHEAT"],"PET_CAFE":["CARROT"],
        "PIZZA_SHOP":["MILK","TOMATO","WHEAT"],"SMOOTHIE_SHOP":["STRAWBERRY","MILK"],
        "YARN_STORE":["WOOL"]}
GOODS=("STRAWBERRY","MILK","WOOL")
rows=[]
for f in sorted(os.listdir(R)):
    d=json.load(open(os.path.join(R,f),encoding="utf-8"))
    names=(d.get("info") or {}).get("TeamNames") or []
    seat=next(i for i,n in enumerate(names) if "ali eren" in (n or "").lower())
    # shop composition at end of day 10 -- early enough to act on, late enough to be settled
    shops10=(d["steps"][10*24+23][0]["observation"].get("town") or {}).get("unlocked_shops") or []
    shopsF=(d["steps"][-1][0]["observation"].get("town") or {}).get("unlocked_shops") or []
    m=d["steps"][-1][0]["observation"].get("market") or {}
    px={g:float((m.get("prices") or {}).get(g,0) or 0) for g in GOODS}
    def buyers(shops,g): return sum(1 for s in shops if g in DEMAND.get(s,[]))
    rows.append((d["rewards"][seat],f[:-5],shops10,shopsF,px,
                 {g:(buyers(shops10,g),buyers(shopsF,g)) for g in GOODS}))
rows.sort()
print("%-12s%10s%s" % ("episode","bank","   buyers at d10 -> final   |   final price"))
print("%-12s%10s%s" % ("","","   STRAW   MILK   WOOL     |   STRAW  MILK  WOOL"))
print("-"*84)
for bank,f,s10,sF,px,b in rows:
    print("%-12s%10s   %-8s%-7s%-10s|  %5.0f %5.0f %5.0f"
          % (f,format(bank,",.0f"),
             "%d->%d"%b["STRAWBERRY"],"%d->%d"%b["MILK"],"%d->%d"%b["WOOL"],
             px["STRAWBERRY"],px["MILK"],px["WOOL"]))
print("\nshop composition at day 10 (what an agent can actually see and react to):")
for bank,f,s10,sF,px,b in rows:
    print("  %-12s %s" % (f, ", ".join("%s x%d"%(k,v) for k,v in sorted(Counter(s10).items()))))
