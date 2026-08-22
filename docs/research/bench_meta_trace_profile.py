"""Decodes and profiles the shared public "meta line" field plan.

Tiers 6-9 of the reference-agents dataset embed a base85/zlib-compressed 720-step action
TRACE -- a literal recorded 712-turn farmer/hand/market sequence that the dataset's NOTICE
documents as being played identically by 104 distinct public teams. This script decodes it
and prints the full production blueprint: hires per day, seeds, land days, animal buys, and
the unit-action histogram.

ANALYSIS ONLY. The trace is explicitly not the dataset author's to license and is NOT to be
copied into our submission -- see the dataset NOTICE and
`docs/analyzes/external-meta-analysis-2026-08-20.md` s11.

    uv run python docs/research/bench_meta_trace_profile.py
"""
import sys, json, collections
sys.path.insert(0, "data/external/reference-agents")
import broker_bea as bb
T = bb._TRACE

hires=collections.Counter(); buyseed=collections.defaultdict(collections.Counter)
buyprod=collections.defaultdict(collections.Counter); buyani=collections.defaultdict(collections.Counter)
sells=collections.defaultdict(collections.Counter); land=collections.Counter()
unit=collections.Counter(); unitday=collections.defaultdict(collections.Counter)
handcount=collections.Counter(); hire_turns=collections.defaultdict(set)
for step,a in enumerate(T):
    d=step//24; h=step%24
    for o in (a.get("market") or []):
        k=o[0]
        if k=="HIRE": hires[d]+=1; hire_turns[d].add(h)
        elif k=="BUY_LAND": land[d]+=1
        elif k=="BUY_SEED": buyseed[d][o[1]]+=o[2]
        elif k=="BUY_PRODUCT": buyprod[d][o[1]]+=o[2]
        elif k=="BUY_ANIMAL": buyani[d][o[1]]+=o[2]
        elif k=="SELL": sells[d][o[1]]+=o[2]
    acts=[a.get("farmer") or ["PASS"]]+ (a.get("hands") or [])
    handcount[d]=max(handcount[d], len(a.get("hands") or []))
    for act in acts:
        unit[act[0]]+=1; unitday[d][act[0]]+=1

print("=== TOTALS over season ===")
tot_seed=collections.Counter(); tot_prod=collections.Counter(); tot_ani=collections.Counter(); tot_sell=collections.Counter()
for d in range(30):
    tot_seed.update(buyseed[d]); tot_prod.update(buyprod[d]); tot_ani.update(buyani[d]); tot_sell.update(sells[d])
print("seeds bought :", dict(tot_seed))
print("products bought:", dict(tot_prod))
print("animals bought:", dict(tot_ani))
print("units sold  :", dict(tot_sell))
print("total HIRE orders:", sum(hires.values()), " BUY_LAND:", sum(land.values()), "on days", [d for d in land])
print("\nunit-action histogram:", dict(unit.most_common()))
tot=sum(unit.values()); print("PASS share: %.1f%%" % (100*unit['PASS']/tot))
print("\n=== per day ===")
print(f"{'d':>2} {'hires':>5} {'hTurns':>6} {'maxHands':>8} {'PASS':>5} {'PLANT':>5} {'WATER':>5} {'HARV':>5} {'FEED':>4} {'CARE':>4} {'FERT':>4} land seeds")
for d in range(30):
    ud=unitday[d]
    print(f"{d:>2} {hires[d]:>5} {len(hire_turns[d]):>6} {handcount[d]:>8} {ud['PASS']:>5} {ud['PLANT']:>5} {ud['WATER']:>5} {ud['HARVEST']:>5} {ud['FEED']:>4} {ud['CARE']:>4} {ud['FERTILIZE']:>4} {land[d]:>4} {dict(buyseed[d]) if buyseed[d] else ''}")
