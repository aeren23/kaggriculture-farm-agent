#!/usr/bin/env python3
"""Compare our live submissions on equal footing: results by opponent rating band, and a rating-weighted score.

A submission's own rating is a poor A/B statistic while both are still climbing from 600 (early games are against
weak opponents). This lists each submission's episodes (`our_live_episodes.list_episodes`), drops the games played
before its rating first reached `--from-rating`, and reports per opponent-rating band: games, W/L/T and the mean
result (W=1, T=0.5, L=0), plus the mean expected score from the rating gap, so "score minus expected" is a
performance measure that does not depend on who happened to be drawn.

    python live_compare.py 56566703 56589848 [--from-rating 1900] [--json out.json]
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from our_live_episodes import credentials, list_episodes, rows_for  # noqa: E402

BANDS = [(0, 1900), (1900, 2100), (2100, 2300), (2300, 2500), (2500, 4000)]
ELO_DIVISOR = 400.0       # only used to turn a rating gap into an expected score; the ladder's own scale differs a little


def expected(mine, theirs):
    return 1.0 / (1.0 + 10 ** ((theirs - mine) / ELO_DIVISOR))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("subs", nargs="+")
    ap.add_argument("--from-rating", type=float, default=1900.0)
    ap.add_argument("--json")
    args = ap.parse_args()
    tok = credentials()
    out = {}
    for sub in args.subs:
        rows = rows_for(sub, list_episodes(sub, tok))
        rows = [r for r in rows if r["ours"] != 0 or r["theirs"] != 0]
        started = next((i for i, r in enumerate(rows) if r["before"] >= args.from_rating), len(rows))
        rows = rows[started:]
        out[sub] = rows
        if not rows:
            print("submission %s: no games since its rating reached %.0f" % (sub, args.from_rating))
            time.sleep(3)
            continue

        def res(r):
            return 1.0 if r["ours"] > r["theirs"] else (0.5 if r["ours"] == r["theirs"] else 0.0)

        tot = sum(res(r) for r in rows)
        exp = sum(expected(r["before"], r["opp_score"]) for r in rows)
        print("\n== submission %s: %d games since rating >= %.0f | score %.1f vs expected %.1f (%+.1f)  rating now %.0f" % (
            sub, len(rows), args.from_rating, tot, exp, tot - exp, rows[-1]["after"]))
        print("   %-12s %5s %9s %7s %9s" % ("opp rating", "n", "W/L/T", "score%", "expected%"))
        for lo, hi in BANDS:
            b = [r for r in rows if lo <= r["opp_score"] < hi]
            if not b:
                continue
            w = sum(r["ours"] > r["theirs"] for r in b)
            l = sum(r["ours"] < r["theirs"] for r in b)
            print("   %-12s %5d %9s %6.0f%% %8.0f%%" % ("%d-%d" % (lo, hi), len(b), "%d/%d/%d" % (w, l, len(b) - w - l),
                                                          100 * sum(res(r) for r in b) / len(b),
                                                          100 * sum(expected(r["before"], r["opp_score"]) for r in b) / len(b)))
        time.sleep(3)
    if args.json:
        json.dump(out, open(args.json, "w"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
