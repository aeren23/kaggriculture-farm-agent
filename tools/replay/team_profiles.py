#!/usr/bin/env python3
"""Per-team strategy profile from `ledger_batch.py` rows: what each team grows, keeps and sells.

For every team with enough episodes, medians over its seats of: plantings per crop, animals bought
per species, land-purchase days, mean crew (hires/day), idle board (empty unlocked tiles) at a few
day boundaries, harvested units and sold units per product, realized $/unit, and final bank --
plus its record inside this sample.

The profile is *descriptive*. Within-episode features are mostly outcomes (step16 §2): the seat
whose economy went well could afford more of everything, so a column here is a lead to test, not a
target to copy.

    python team_profiles.py <ledger.jsonl> [more.jsonl ...] [--teams "A,B,C"] [--min-eps 8]
"""
import argparse
import json
import statistics as st
import sys
from collections import defaultdict

CROPS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON"]
SPECIES = ["COW", "SHEEP", "GOOSE"]
PRODUCTS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]


def med(xs):
    return st.median(xs) if xs else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ledgers", nargs="+")
    ap.add_argument("--teams", default="")
    ap.add_argument("--min-eps", type=int, default=8)
    args = ap.parse_args()
    want = [t.strip() for t in args.teams.split(",") if t.strip()]

    seats = defaultdict(list)
    for path in args.ledgers:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                row = json.loads(line)
                if not row.get("verified") or "profile" not in row:
                    continue
                for s, team in enumerate(row.get("teams") or []):
                    if want and team not in want:
                        continue
                    seats[team].append((row, s))

    teams = [t for t in (want or sorted(seats, key=lambda t: -len(seats[t])))
             if len(seats.get(t, [])) >= args.min_eps]
    if not teams:
        print("no team with >= %d episodes" % args.min_eps)
        return 0

    def col(team, fn, agg=med):
        return agg([fn(row, s) for row, s in seats[team]])

    width = 14
    header = "%-34s" % "metric" + "".join("%*s" % (width, t[:width - 1]) for t in teams)
    print(header)
    print("-" * len(header))

    def line(label, fn, fmt="%.0f", agg=med):
        vals = []
        for t in teams:
            v = col(t, fn, agg)
            vals.append(fmt % v if v == v else "-")
        print("%-34s" % label + "".join("%*s" % (width, v) for v in vals))

    line("episodes", lambda r, s: len(seats[r["teams"][s]]))
    line("win rate % (this sample)", lambda r, s: 100.0 * (
        (r["rewards"][s] > r["rewards"][1 - s]) + 0.5 * (r["rewards"][s] == r["rewards"][1 - s])),
         agg=lambda xs: sum(xs) / len(xs) if xs else float("nan"))
    line("final bank", lambda r, s: r["rewards"][s])
    line("margin", lambda r, s: r["rewards"][s] - r["rewards"][1 - s])
    for c in CROPS:
        line("plant " + c, lambda r, s, c=c: r["profile"][s]["plantings"].get(c, 0))
    for a in SPECIES:
        line("animals bought " + a, lambda r, s, a=a: r["profile"][s]["animals_bought"].get(a, 0))
    line("land day #1", lambda r, s: (r["profile"][s]["land_days"] + [99])[0])
    line("land day #2", lambda r, s: (r["profile"][s]["land_days"] + [99, 99])[1])
    line("land day #3", lambda r, s: (r["profile"][s]["land_days"] + [99, 99, 99])[2])
    line("crew: mean hires/day", lambda r, s: sum(r["profile"][s]["hires_by_day"].values()) / 30.0, "%.1f")
    line("crew: day 20+ hires/day", lambda r, s: sum(v for d, v in r["profile"][s]["hires_by_day"].items()
                                                    if int(d) >= 20) / 10.0, "%.1f")
    for d in ("11", "17", "23"):
        line("empty tiles end d" + d, lambda r, s, d=d: r["profile"][s]["census"].get(d, {}).get("empty", float("nan")))
        line("weeds end d" + d, lambda r, s, d=d: r["profile"][s]["census"].get(d, {}).get("weeds", float("nan")))
    line("hire spend", lambda r, s: r["seats"][s]["hire_cost"])
    line("seed+animal+product spend", lambda r, s: sum(r["seats"][s]["buy_cost"].values()))
    for p in PRODUCTS:
        line("harvest " + p, lambda r, s, p=p: r["seats"][s]["harvest"].get(p, 0))
    for p in PRODUCTS:
        line("sold " + p, lambda r, s, p=p: r["seats"][s]["sell_units"].get(p, 0))
    for p in PRODUCTS:
        line("$/unit " + p, lambda r, s, p=p: (r["seats"][s]["sell_rev"].get(p, 0) /
                                               r["seats"][s]["sell_units"][p])
             if r["seats"][s]["sell_units"].get(p) else float("nan"))
    line("revenue total", lambda r, s: sum(r["seats"][s]["sell_rev"].values()))
    line("revenue after t400", lambda r, s: sum(r["seats"][s]["sell_rev_late"].values()))
    line("unused seed $ at end", lambda r, s: sum(n * {"WHEAT": 10, "CARROT": 20, "TOMATO": 50,
                                                       "STRAWBERRY": 100, "MELON": 80}.get(k, 0)
                                                  for k, n in r["leftovers"][s]["seeds"].items()))
    line("unsold units at end", lambda r, s: sum(r["leftovers"][s]["shed"].get(k, 0) for k in PRODUCTS)
         + sum(r["leftovers"][s]["carried"].get(k, 0) for k in PRODUCTS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
