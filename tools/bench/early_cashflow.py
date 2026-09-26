#!/usr/bin/env python3
"""Day-by-day cash flow of both seats over the opening days: what came in, what went out, on what.

Plays closed-loop duels (town pinned, `agent2_kpi.pin_town`), re-simulates each with the exact
ledger (`resim_ledger`), and prints per day, averaged over seeds: income per product, spend per
category (animals, seeds per crop, bought products, hires, land), money at the end of the day,
and plantings per crop -- seat A beside seat B.

    python early_cashflow.py <agent A .py> <agent B .py> --seeds 4000-4007 [--days 12]
"""
import argparse
import os
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "tools", "replay"))


def one(a, b, seed, days):
    import agent2_kpi as K
    import duel_ledger as D
    import resim_ledger as rl
    K.pin_town()
    rec = D.record(a, b, seed)
    ctx, ver = rl.resimulate(rec)
    out = [defaultdict(float), defaultdict(float)]
    for step, seat, _slot, op, item, price in ctx.units:
        d = step // 24
        if d >= days:
            continue
        key = {"SELL": "in:", "BUY_PRODUCT": "buy:", "BUY_ANIMAL": "animal:", "BUY_SEED": "seed:"}.get(op, op + ":") + str(item)
        out[seat]["%d|%s" % (d, key)] += price
    for step, seat, op, cost in ctx.atomic:
        d = step // 24
        if d < days:
            out[seat]["%d|%s" % (d, op.lower())] += cost
    for step, seat, crop in ctx.plantings:
        d = step // 24
        if d < days:
            out[seat]["%d|plant:%s" % (d, crop)] += 1
    for d, census in ctx.census:
        if d < days:
            for seat in (0, 1):
                out[seat]["%d|money" % d] = census[seat]["money"]
                out[seat]["%d|animals" % d] = sum(census[seat]["animals"].values())
    return [dict(o) for o in out], ver["verified"], rec["rewards"]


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
    ap.add_argument("--seeds", default="4000-4007")
    ap.add_argument("--days", type=int, default=12)
    ap.add_argument("--from-day", type=int, default=0, help="print days from this one on")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    seeds = _seeds(args.seeds)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        res = list(pool.map(one, [args.a] * len(seeds), [args.b] * len(seeds), seeds, [args.days] * len(seeds)))
    n = len(res)
    print("seeds %d verified %d" % (n, sum(r[1] for r in res)))
    tot = [defaultdict(float), defaultdict(float)]
    for sides, _, _ in res:
        for seat in (0, 1):
            for k, v in sides[seat].items():
                tot[seat][k] += v / n
    keys = sorted({k.split("|", 1)[1] for seat in (0, 1) for k in tot[seat]})
    for d in range(args.from_day, args.days):
        rows = []
        for k in keys:
            a, b = tot[0].get("%d|%s" % (d, k), 0), tot[1].get("%d|%s" % (d, k), 0)
            if abs(a) >= 0.5 or abs(b) >= 0.5:
                rows.append("%s %.0f/%.0f" % (k, a, b))
        print("day %2d: %s" % (d, "  ".join(rows)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
