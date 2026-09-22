#!/usr/bin/env python3
"""How does a top-10 agent beat the rest of the field -- volume, price, or cost?

Input: `ledger_batch.py` JSONL built from the top-10 replay archive, plus the archive's own
`episodes.parquet` index, which names the top-10 team(s) in each episode. For every episode where
exactly one seat is a top-10 team, the margin `top - other` is split into exact ledger lines
(`margin_decomp.lines_for`) and, per product, into a **volume** part and a **price** part:

    revenue gap = (u_top - u_oth) * p_oth      <- volume: sold more units at the other's price
                + u_top * (p_top - p_oth)      <- price: got a better average price per unit

which sums exactly to the revenue gap. Harvested units show whether a volume gap is production
(grew more) or selling (sold more of what was grown).

    python top_vs_field.py <arc_ledger.jsonl> <archive dir> [--min-margin 0]
"""
import argparse
import json
import os
import statistics as st
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from margin_decomp import lines_for  # noqa: E402

PRODUCTS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]


def load_index(root):
    import pyarrow.parquet as pq
    t = pq.read_table(os.path.join(root, "episodes.parquet"),
                      columns=["episode_id", "team_name", "daily_rank", "date"]).to_pylist()
    top = defaultdict(set)
    for r in t:
        top[int(r["episode_id"])].add(r["team_name"])
    return top


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ledger")
    ap.add_argument("archive", nargs="?")
    ap.add_argument("--team", help="instead of the archive index: this team's seat vs its opponent")
    ap.add_argument("--eps", help="our_live_episodes.py JSON (with --team): opponent rating filter")
    ap.add_argument("--min-opp", type=float, default=0.0)
    ap.add_argument("--last", type=int, default=0, help="only the newest N episodes (by episode id)")
    args = ap.parse_args()
    top_of = load_index(args.archive) if args.archive else {}
    opp_rating = {}
    if args.eps:
        with open(args.eps, encoding="utf-8") as fh:
            for rows in json.load(fh).values():
                for r in rows:
                    opp_rating[int(r["episode"])] = float(r.get("opp_score") or 0)

    groups = {"top_vs_field": [], "top_vs_top": []}
    with open(args.ledger, encoding="utf-8") as fh:
        for line in fh:
            row = json.loads(line)
            if not row.get("verified"):
                continue
            teams = row.get("teams") or []
            if args.team:
                if args.team not in teams:
                    continue
                if opp_rating.get(int(row["episode"]), 1e9) < args.min_opp:
                    continue
                tops = {args.team}
            else:
                tops = top_of.get(int(row["episode"]), set())
            flags = [t in tops for t in teams]
            if flags.count(True) == 1:
                groups["top_vs_field"].append((row, flags.index(True)))
            elif flags.count(True) == 2:
                groups["top_vs_top"].append((row, 0))

    tvf = groups["top_vs_field"]
    if args.last:
        tvf = sorted(tvf, key=lambda rs: int(rs[0]["episode"]))[-args.last:]
    print("episodes: top-vs-field %d, top-vs-top %d" % (len(tvf), len(groups["top_vs_top"])))
    if not tvf:
        return 0
    margins = [row["rewards"][s] - row["rewards"][1 - s] for row, s in tvf]
    w = sum(m > 0 for m in margins); l = sum(m < 0 for m in margins); t = len(margins) - w - l
    print("top seat record vs field: %dW-%dL-%dT (%.1f%%)   margin median %+.0f   p25 %+.0f  p75 %+.0f"
          % (w, l, t, 100.0 * (w + 0.5 * t) / len(margins), st.median(margins),
             sorted(margins)[len(margins) // 4], sorted(margins)[3 * len(margins) // 4]))
    banks_top = [row["rewards"][s] for row, s in tvf]
    banks_oth = [row["rewards"][1 - s] for row, s in tvf]
    print("bank median: top %s   field %s" % (format(st.median(banks_top), ",.0f"),
                                             format(st.median(banks_oth), ",.0f")))

    # exact ledger lines, top minus field
    agg = defaultdict(list)
    for row, s in tvf:
        for k, v in lines_for(row, s).items():
            agg[k].append(v)
    n = len(tvf)
    print("\nledger lines, top minus field (positive = top gained)")
    print("  %-28s %10s %10s %8s %8s" % ("line", "mean/ep", "median", "top+", "top-"))
    for k, vs in sorted(agg.items(), key=lambda kv: -abs(sum(kv[1]))):
        if abs(sum(vs)) / n < 20:
            continue
        print("  %-28s %10s %10s %8d %8d" % (k, format(sum(vs) / n, "+,.0f"),
                                             format(st.median(vs), "+,.0f"),
                                             sum(v > 0.5 for v in vs), sum(v < -0.5 for v in vs)))

    # volume vs price, per product
    print("\nper product: revenue gap split into volume and price (means per episode)")
    print("  %-11s %9s %9s %9s %9s %9s %9s %9s %9s" % ("item", "rev gap", "volume", "price",
                                                      "units T", "units F", "p T", "p F", "harv gap"))
    for item in PRODUCTS:
        vol = pr = gap = 0.0
        ut = uf = rt = rf = hg = 0.0
        for row, s in tvf:
            me, op = row["seats"][s], row["seats"][1 - s]
            u1, u0 = me["sell_units"].get(item, 0), op["sell_units"].get(item, 0)
            r1, r0 = me["sell_rev"].get(item, 0.0), op["sell_rev"].get(item, 0.0)
            p1 = r1 / u1 if u1 else 0.0
            p0 = r0 / u0 if u0 else p1
            vol += (u1 - u0) * p0
            pr += u1 * (p1 - p0)
            gap += r1 - r0
            ut += u1; uf += u0; rt += r1; rf += r0
            hg += me["harvest"].get(item, 0) - op["harvest"].get(item, 0)
        if not (rt or rf):
            continue
        print("  %-11s %9s %9s %9s %9.1f %9.1f %9.1f %9.1f %9.1f"
              % (item, format(gap / n, "+,.0f"), format(vol / n, "+,.0f"), format(pr / n, "+,.0f"),
                 ut / n, uf / n, rt / ut if ut else 0, rf / uf if uf else 0, hg / n))

    # early vs late
    late_t = [sum(row["seats"][s]["sell_rev_late"].values()) for row, s in tvf]
    late_f = [sum(row["seats"][1 - s]["sell_rev_late"].values()) for row, s in tvf]
    all_t = [sum(row["seats"][s]["sell_rev"].values()) for row, s in tvf]
    all_f = [sum(row["seats"][1 - s]["sell_rev"].values()) for row, s in tvf]
    print("\nrevenue after turn 400: top %s  field %s  (share of all revenue: %.0f%% vs %.0f%%)"
          % (format(st.median(late_t), ",.0f"), format(st.median(late_f), ",.0f"),
             100 * sum(late_t) / max(1, sum(all_t)), 100 * sum(late_f) / max(1, sum(all_f))))
    for mark in ("200", "400", "600", "719"):
        gaps = []
        for row, s in tvf:
            m = row["money_at"].get(mark)
            if m:
                gaps.append(m[s] - m[1 - s])
        if gaps:
            print("  money gap at t=%s: median %+.0f   top ahead in %.0f%%"
                  % (mark, st.median(gaps), 100 * sum(g > 0 for g in gaps) / len(gaps)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
