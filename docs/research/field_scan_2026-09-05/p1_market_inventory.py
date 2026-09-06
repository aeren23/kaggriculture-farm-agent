"""Issued SELL orders are not filled sales -- a sell into an empty shed silently shorts.

Market inventory is the ground truth: it is what the price is computed from. Two of our
episodes issue byte-identical strawberry sell schedules and end at $1 vs $183, which is
impossible if the same units actually landed. This reads inventory instead.
"""
import json, os
R="data/external/our_replays"
GOODS=("STRAWBERRY","MILK","WOOL")
I0=10000
rows=[]
for f in sorted(os.listdir(R)):
    d=json.load(open(os.path.join(R,f),encoding="utf-8"))
    names=(d.get("info") or {}).get("TeamNames") or []
    seat=next(i for i,n in enumerate(names) if "ali eren" in (n or "").lower())
    inv={g:{} for g in GOODS}; px={g:{} for g in GOODS}
    for t,step in enumerate(d["steps"]):
        m=step[0]["observation"].get("market") or {}
        if t%24==23:
            for g in GOODS:
                inv[g][t//24]=float((m.get("inventory") or {}).get(g,0) or 0)
                px[g][t//24]=float((m.get("prices") or {}).get(g,0) or 0)
    rows.append((d["rewards"][seat], f[:-5], inv, px))
rows.sort()
for g in GOODS:
    print("\n=== %s : market inventory above the %d baseline, end of day ===" % (g, I0))
    print("%-12s%10s%s" % ("episode","bank","     d10   d14   d18   d21   d24   d27   d29    final $"))
    print("-"*80)
    for bank,f,inv,px in rows:
        print("%-12s%10s   %s   %6.0f"
              % (f,format(bank,",.0f"),
                 " ".join("%5.0f"%(inv[g].get(d,I0)-I0) for d in (10,14,18,21,24,27,29)),
                 px[g].get(29,0)))
