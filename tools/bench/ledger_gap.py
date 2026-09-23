#!/usr/bin/env python3
"""Where the bank gap comes from, over many seeds: exact per-product ledgers of A vs B (resim_ledger).

    python ledger_gap.py <agent A .py> <agent B .py> --seeds 4000-4011 [--workers 12]

Prints, per product, the mean revenue / units harvested / $ per unit of each seat and the mean
revenue gap, then costs (buys, hires, land) — the rows that sum to the bank difference.
"""
import argparse
import os
import statistics as st
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "tools", "replay"))


def one(a, b, seed):
    import agent2_kpi as K
    import duel_ledger as D
    import resim_ledger as rl
    K.pin_town()                       # same town for every build on a seed (record and resim alike)
    rec = D.record(a, b, seed)
    ctx, ver = rl.resimulate(rec)
    s = rl.summarize(ctx)
    out = {"seed": seed, "banks": rec["rewards"], "verified": ver["verified"], "seats": []}
    for i in (0, 1):
        x = s[i]
        out["seats"].append({"rev": dict(x["sell_rev"]), "units": dict(x["sell_units"]), "harv": dict(x["harvest"]),
                             "buys": sum(x["buy_cost"].values()), "buy_detail": dict(x["buy_cost"]),
                             "hires": x["hire_cost"], "land": x["land_cost"]})
    return out


def _seeds(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            lo, hi = part.split("-")
            out += list(range(int(lo), int(hi) + 1))
        elif part:
            out.append(int(part))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--seeds", default="4000-4011")
    ap.add_argument("--workers", type=int, default=12)
    args = ap.parse_args()
    seeds = _seeds(args.seeds)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(one, [args.a] * len(seeds), [args.b] * len(seeds), seeds))
    n = len(rows)
    print("seeds %d  verified %d/%d  bank A mean %.0f  B mean %.0f  A wins %d" % (
        n, sum(r["verified"] for r in rows), n, st.mean(r["banks"][0] for r in rows),
        st.mean(r["banks"][1] for r in rows), sum(r["banks"][0] > r["banks"][1] for r in rows)))
    print("%-11s %9s %9s %9s %7s %7s %7s %7s" % ("item", "rev A", "rev B", "gap", "harv A", "harv B", "$/u A", "$/u B"))
    items = sorted({k for r in rows for s in r["seats"] for k in s["rev"]} |
                   {k for r in rows for s in r["seats"] for k in s["harv"]})
    for item in items:
        ra = sum(r["seats"][0]["rev"].get(item, 0) for r in rows) / n
        rb = sum(r["seats"][1]["rev"].get(item, 0) for r in rows) / n
        ua = sum(r["seats"][0]["units"].get(item, 0) for r in rows)
        ub = sum(r["seats"][1]["units"].get(item, 0) for r in rows)
        ha = sum(r["seats"][0]["harv"].get(item, 0) for r in rows) / n
        hb = sum(r["seats"][1]["harv"].get(item, 0) for r in rows) / n
        print("%-11s %9.0f %9.0f %9.0f %7.0f %7.0f %7.1f %7.1f" % (
            item, ra, rb, ra - rb, ha, hb, ra * n / ua if ua else 0, rb * n / ub if ub else 0))
    for key in ("buys", "hires", "land"):
        a = sum(r["seats"][0][key] for r in rows) / n
        b = sum(r["seats"][1][key] for r in rows) / n
        print("%-11s %9.0f %9.0f %9.0f" % (key, a, b, b - a))
    buy_items = sorted({k for r in rows for s in r["seats"] for k in s["buy_detail"]})
    print("buy detail (mean $):", {k: (round(sum(r["seats"][0]["buy_detail"].get(k, 0) for r in rows) / n),
                                      round(sum(r["seats"][1]["buy_detail"].get(k, 0) for r in rows) / n))
                                  for k in buy_items})
    print("per seed A-B:", " ".join("%d:%+.0f" % (r["seed"], r["banks"][0] - r["banks"][1]) for r in rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
