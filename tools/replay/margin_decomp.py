#!/usr/bin/env python3
"""Decompose each episode's final margin into exact ledger lines, from our seat's point of view.

Input is `ledger_batch.py`'s JSONL (one verified re-simulation per episode). For every episode the
margin `our money - their money` is split into:

    sell:<ITEM>        our revenue minus theirs for that product (exact, per unit)
    buy:<OP>:<ITEM>    their spend minus ours (positive = we spent less)
    hire, land         their spend minus ours

These lines sum to the final margin exactly, because the engine changes money only through them;
the script prints the residual so a broken partition cannot pass silently.

The point of the split is near-mirror games. Most of our recent live games are decided by under
$1,500 on ~$97k banks, between agents whose unit actions are often identical for all 719 turns --
there the ledger line that differs *is* the reason for the result.

    python margin_decomp.py <ledger.jsonl> --team "<our team name>" [--eps eps.json] [--last N]
"""
import argparse
import json
import statistics as st
import sys
from collections import defaultdict

STARTING_MONEY = 3000.0


def lines_for(row, seat):
    """Exact ledger lines (ours minus theirs, in margin terms) for `seat`."""
    me, op = row["seats"][seat], row["seats"][1 - seat]
    out = defaultdict(float)
    for item in set(me["sell_rev"]) | set(op["sell_rev"]):
        out["sell:" + item] += me["sell_rev"].get(item, 0.0) - op["sell_rev"].get(item, 0.0)
    for key in set(me["buy_cost"]) | set(op["buy_cost"]):
        out["buy:" + key] += op["buy_cost"].get(key, 0.0) - me["buy_cost"].get(key, 0.0)
    out["hire"] += op["hire_cost"] - me["hire_cost"]
    out["land"] += op["land_cost"] - me["land_cost"]
    return dict(out)


def our_seat(row, team):
    teams = row.get("teams") or []
    for i, t in enumerate(teams):
        if t == team:
            return i
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ledger")
    ap.add_argument("--team", required=True)
    ap.add_argument("--eps", help="our_live_episodes.py JSON, for opponent rating and submission")
    ap.add_argument("--min-opp", type=float, default=0.0)
    ap.add_argument("--sub", help="restrict to one of our submission ids (needs --eps)")
    args = ap.parse_args()

    meta = {}
    if args.eps:
        with open(args.eps, encoding="utf-8") as fh:
            for sub, rows in json.load(fh).items():
                for r in rows:
                    meta[int(r["episode"])] = dict(r, sub=sub)

    rows = []
    with open(args.ledger, encoding="utf-8") as fh:
        for line in fh:
            row = json.loads(line)
            if not row.get("verified"):
                continue
            seat = our_seat(row, args.team)
            if seat is None:
                continue
            m = meta.get(int(row["episode"]), {})
            if args.sub and m.get("sub") != args.sub:
                continue
            if m and m.get("opp_score", 0) < args.min_opp:
                continue
            rows.append((row, seat, m))

    print("episodes: %d" % len(rows))
    buckets = {"loss": [], "win": [], "tie": []}
    for row, seat, m in rows:
        margin = row["rewards"][seat] - row["rewards"][1 - seat]
        lines = lines_for(row, seat)
        resid = margin - sum(lines.values())
        key = "win" if margin > 0 else ("loss" if margin < 0 else "tie")
        buckets[key].append((margin, lines, resid, row, seat, m))

    bad = [b for k in buckets for b in buckets[k] if abs(b[2]) > 0.5]
    print("partition residual > $0.50 in %d episodes (must be 0)" % len(bad))

    for key in ("loss", "win", "tie"):
        group = buckets[key]
        if not group:
            continue
        print("\n=== %s  n=%d   margin median %+.0f" % (key.upper(), len(group),
                                                        st.median(g[0] for g in group)))
        agg = defaultdict(list)
        for margin, lines, _, row, seat, m in group:
            for k, v in lines.items():
                agg[k].append(v)
        n = len(group)
        print("  %-26s %10s %10s %9s %9s" % ("line (ours - theirs)", "sum", "mean", "neg eps", "pos eps"))
        for k, vs in sorted(agg.items(), key=lambda kv: sum(kv[1])):
            s = sum(vs)
            if abs(s) < 1:
                continue
            print("  %-26s %10s %10s %9d %9d" % (k, format(s, "+,.0f"), format(s / n, "+,.0f"),
                                                 sum(v < -0.5 for v in vs), sum(v > 0.5 for v in vs)))
        # near-mirror structure
        unit_same = sum(1 for g in group if g[3]["diverge"]["unit"] is None)
        mkt_first = [g[3]["diverge"]["market"] for g in group if g[3]["diverge"]["market"]]
        print("  unit actions identical all game: %d/%d   first market divergence median t=%s"
              % (unit_same, n, st.median(mkt_first) if mkt_first else None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
