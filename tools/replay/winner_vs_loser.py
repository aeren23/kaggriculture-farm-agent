#!/usr/bin/env python3
"""Inside each top-vs-top episode, what does the winner do differently from the loser?

Both seats of a top-segment game are strong agents in the same town, so the per-episode difference
(winner minus loser) removes the town and leaves what decided the game. For each metric: the mean
difference, and in how many episodes the winner had more (a sign test, ties excluded). The margin
itself is split into revenue per product and costs, which sum to it exactly.

    python winner_vs_loser.py <strategy.jsonl>
"""
import json
import statistics as st
import sys

from strategy_report import total, upto, wmean_day  # noqa: E402

PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER")


def metrics(x):
    m = {}
    for a in ("COW", "SHEEP", "GOOSE"):
        m["buy " + a] = total(x["animals"].get(a))
        m["buy %s by d9" % a] = upto(x["animals"].get(a), 9)
    m["animals total"] = sum(total(x["animals"].get(a)) for a in ("COW", "SHEEP", "GOOSE"))
    for c in ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON"):
        m["plant " + c] = total(x["planted"].get(c))
    for p in PRODUCTS:
        m["harvest " + p] = total(x["harvest"].get(p))
    for p in PRODUCTS:
        n = total(x["sold"].get(p))
        m["$/u " + p] = total(x["sold_rev"].get(p)) / n if n else float("nan")
    m["land #1 day"] = (x["land_days"] + [30])[0]
    m["land #2 day"] = (x["land_days"] + [30, 30])[1]
    m["hires total"] = sum(x["hires"].values())
    m["bought WHEAT"] = total(x["bought"].get("WHEAT"))
    m["bought FERTILIZER"] = total(x["bought"].get("FERTILIZER"))
    ms = sorted(x["melon_sales"])
    m["melon first sale hour (d10=0)"] = (ms[0][0] - 10) * 24 + ms[0][1] if ms else float("nan")
    m["mean sale day STRAWBERRY"] = wmean_day(x["sold"].get("STRAWBERRY"))
    m["mean sale day MILK"] = wmean_day(x["sold"].get("MILK"))
    for p in PRODUCTS:
        m["rev " + p] = total(x["sold_rev"].get(p))
    m["cost buys"] = sum(total(v) for v in x["bought_cost"].values())
    return m


def main():
    diffs = {}
    n = 0
    for line in open(sys.argv[1], encoding="utf-8"):
        r = json.loads(line)
        if not r.get("verified") or r["rewards"][0] == r["rewards"][1]:
            continue
        w = 0 if r["rewards"][0] > r["rewards"][1] else 1
        mw, ml = metrics(r["seats"][w]), metrics(r["seats"][1 - w])
        n += 1
        for k in mw:
            if mw[k] == mw[k] and ml[k] == ml[k]:
                diffs.setdefault(k, []).append(mw[k] - ml[k])
    print("decided episodes:", n)
    print("%-32s %10s %8s %s" % ("metric (winner - loser)", "mean", "median", "winner more / less"))
    for k, v in diffs.items():
        more = sum(1 for d in v if d > 0)
        less = sum(1 for d in v if d < 0)
        print("%-32s %10.1f %8.1f   %3d / %3d" % (k, st.mean(v), st.median(v), more, less))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
