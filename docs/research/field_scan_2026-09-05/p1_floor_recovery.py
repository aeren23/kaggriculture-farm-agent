"""Does a floored price recover if you stop selling into it?

Phase 3's candidate is a floor-aware sell stop: hold a good while its price is at $1 and sell
it when the town's continuous drain has pulled inventory back. That only pays if the price
actually recovers -- and unsold inventory scores ZERO, so the downside of holding is the $1 we
would have got. This measures the recovery directly from our own live episodes.
"""
import json, os
from collections import defaultdict
R="data/external/our_replays"
GOODS=("STRAWBERRY","MILK","WOOL","MELON")
FLOOR=2.0
for f in sorted(os.listdir(R)):
    d=json.load(open(os.path.join(R,f),encoding="utf-8"))
    names=(d.get("info") or {}).get("TeamNames") or []
    seat=next(i for i,n in enumerate(names) if "ali eren" in (n or "").lower())
    trace=defaultdict(list); sells=defaultdict(lambda: defaultdict(int))
    for t,step in enumerate(d["steps"]):
        px=(step[0]["observation"].get("market") or {}).get("prices") or {}
        for g in GOODS: trace[g].append(float(px.get(g,0) or 0))
        for s in (0,1):
            a=step[s].get("action")
            if isinstance(a,dict):
                for o in (a.get("market") or []):
                    if isinstance(o,list) and o and o[0]=="SELL" and len(o)>2:
                        try: sells[s][(o[1],t)]+=int(o[2])
                        except Exception: pass
    print("=== %s (bank %s) ===" % (f[:-5], format(d["rewards"][seat],",.0f")))
    for g in GOODS:
        v=trace[g]
        floored=[t for t,p in enumerate(v) if p<=FLOOR]
        if not floored: continue
        t0=floored[0]
        # longest run at the floor, and the best price reached AFTER the first floor touch
        after=v[t0:]
        peak=max(after) if after else 0
        peak_t=t0+after.index(peak) if after else t0
        # quiet windows: 24 consecutive turns where NEITHER player sold this good
        recov=[]
        for t in range(t0, len(v)-24):
            quiet=all(sells[0].get((g,u),0)+sells[1].get((g,u),0)==0 for u in range(t,t+24))
            if quiet: recov.append(v[t+24]-v[t])
        print("   %-11s first $1 on day %2d, %3d turns at floor, peak after = $%.0f (day %d)"
              % (g, t0//24, len(floored), peak, peak_t//24), end="")
        if recov:
            print("  | %d quiet 24h windows, median price change %+.0f"
                  % (len(recov), sorted(recov)[len(recov)//2]))
        else:
            print("  | NO 24h window where both players stopped selling it")
