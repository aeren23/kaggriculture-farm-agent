"""If everyone farms the same board, the market is the only place a game can be won.

Test: across the whole public field, how much of final bank is explained by the prices the
episode actually realized, versus by how much was planted?
"""
import csv, os, math, statistics as st
D="data/external/episodes_0901"
rows=[]
for r in csv.DictReader(open(os.path.join(D,"episode_features.csv"),encoding="utf-8")):
    try:
        rows.append({k:float(r[k] or 0) for k in
            ("final_money","tiles_planted","plants_strawberry","plants_melon","plants_wheat",
             "peak_crew","price_strawberry_min","price_strawberry_max","price_melon_min",
             "price_melon_max","price_milk_min","price_wheat_min","first_land_day")})
    except Exception: pass
print("n =", len(rows))
def corr(a,b):
    ma,mb=st.mean(a),st.mean(b); sa,sb=st.pstdev(a),st.pstdev(b)
    if not sa or not sb: return 0.0
    return sum((x-ma)*(y-mb) for x,y in zip(a,b))/(len(a)*sa*sb)
y=[r["final_money"] for r in rows]
print("\ncorrelation of final bank with:")
for k in ("tiles_planted","plants_strawberry","plants_melon","peak_crew","first_land_day",
          "price_strawberry_min","price_strawberry_max","price_melon_min","price_melon_max",
          "price_milk_min","price_wheat_min"):
    print("   %-24s %+.3f" % (k, corr([r[k] for r in rows], y)))
lo=sorted(rows,key=lambda r:r["final_money"])[:len(rows)//10]
hi=sorted(rows,key=lambda r:r["final_money"])[-len(rows)//10:]
print("\n%-26s%14s%14s" % ("", "worst decile", "best decile"))
for k in ("final_money","tiles_planted","plants_strawberry","peak_crew",
          "price_strawberry_min","price_strawberry_max","price_melon_max","price_milk_min"):
    print("%-26s%14s%14s" % (k, format(st.median([r[k] for r in lo]),",.0f"),
                             format(st.median([r[k] for r in hi]),",.0f")))
