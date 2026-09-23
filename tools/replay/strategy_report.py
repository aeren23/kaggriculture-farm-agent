#!/usr/bin/env python3
"""Aggregate `strategy_extract.py` rows into a strategy profile per team and for the whole sample.

    python strategy_report.py <strategy.jsonl> [--min-seats 6] [--top 12]

Sections: (1) per team -- record, bank, herd, plantings, land, crew, trade, sale timing, prices;
(2) does the herd follow the town? correlation of cows/sheep bought with the dairy/yarn shops open
on day 9; (3) melon race timing; (4) the sample's day-by-day selling curve for the steep goods.
Everything is a median over seats unless it says otherwise.
"""
import argparse
import json
import statistics as st
from collections import defaultdict

DAIRY = ("PIZZA_SHOP", "ICE_CREAM_SHOP", "SMOOTHIE_SHOP")
CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")
PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER")


def total(series):
    return sum(float(v) for v in (series or {}).values())


def upto(series, day):
    return sum(float(v) for d, v in (series or {}).items() if int(d) <= day)


def wmean_day(series):
    n = total(series)
    return sum(int(d) * float(v) for d, v in (series or {}).items()) / n if n else float("nan")


def corr(xs, ys):
    if len(xs) < 3:
        return float("nan")
    mx, my = st.mean(xs), st.mean(ys)
    sx = sum((x - mx) ** 2 for x in xs) ** 0.5
    sy = sum((y - my) ** 2 for y in ys) ** 0.5
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy) if sx and sy else float("nan")


def seat_rows(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if not r.get("verified"):
                continue
            shops9 = r["shops_by_day"].get("9", [])
            for s in (0, 1):
                x = r["seats"][s]
                rows.append({
                    "team": (r.get("teams") or ["?", "?"])[s], "episode": r["episode"],
                    "bank": r["rewards"][s], "margin": r["rewards"][s] - r["rewards"][1 - s],
                    "win": 1.0 if r["rewards"][s] > r["rewards"][1 - s] else (0.5 if r["rewards"][s] == r["rewards"][1 - s] else 0.0),
                    "rating": float((r.get("ratings") or {}).get(str(s), 0) or 0),
                    "dairy9": sum(1 for sh in shops9 if sh in DAIRY), "yarn9": shops9.count("YARN_STORE"),
                    "x": x,
                })
    return rows


def profile(rows):
    """Median metrics over a list of seat rows."""
    def med(fn):
        vals = [fn(r) for r in rows]
        vals = [v for v in vals if v == v]
        return st.median(vals) if vals else float("nan")
    x = lambda r: r["x"]  # noqa: E731
    out = {
        "seats": len(rows), "win%": 100 * st.mean(r["win"] for r in rows), "bank": med(lambda r: r["bank"]),
        "margin": med(lambda r: r["margin"]),
    }
    for a in ("COW", "SHEEP", "GOOSE"):
        out["buy " + a] = med(lambda r, a=a: total(x(r)["animals"].get(a)))
        out["buy %s by d9" % a] = med(lambda r, a=a: upto(x(r)["animals"].get(a), 9))
    for c in CROPS:
        out["plant " + c] = med(lambda r, c=c: total(x(r)["planted"].get(c)))
    out["straw planted d4-13"] = med(lambda r: sum(v for d, v in (x(r)["planted"].get("STRAWBERRY") or {}).items() if 4 <= int(d) <= 13))
    out["land #1 day"] = med(lambda r: (x(r)["land_days"] + [99])[0])
    out["land #2 day"] = med(lambda r: (x(r)["land_days"] + [99, 99])[1])
    out["3rd land %"] = 100 * st.mean(1.0 if len(x(r)["land_days"]) >= 3 else 0.0 for r in rows)
    out["hires/day d0-9"] = med(lambda r: sum(v for d, v in x(r)["hires"].items() if int(d) <= 9) / 10)
    out["hires/day d10-19"] = med(lambda r: sum(v for d, v in x(r)["hires"].items() if 10 <= int(d) <= 19) / 10)
    out["hires/day d20-29"] = med(lambda r: sum(v for d, v in x(r)["hires"].items() if int(d) >= 20) / 10)
    for p in ("WHEAT", "FERTILIZER"):
        out["bought " + p] = med(lambda r, p=p: total(x(r)["bought"].get(p)))
    for p in PRODUCTS:
        out["harvest " + p] = med(lambda r, p=p: total(x(r)["harvest"].get(p)))
    for p in PRODUCTS:
        out["sold " + p] = med(lambda r, p=p: total(x(r)["sold"].get(p)))
    for p in PRODUCTS:
        out["$/u " + p] = med(lambda r, p=p: total(x(r)["sold_rev"].get(p)) / total(x(r)["sold"].get(p))
                              if total(x(r)["sold"].get(p)) else float("nan"))
    for p in ("MILK", "WOOL", "STRAWBERRY", "WHEAT"):
        out["mean sale day " + p] = med(lambda r, p=p: wmean_day(x(r)["sold"].get(p)))
    out["melon first sale d.h"] = med(lambda r: (min(x(r)["melon_sales"])[0] + min(x(r)["melon_sales"])[1] / 100)
                                      if x(r)["melon_sales"] else float("nan"))
    out["revenue"] = med(lambda r: sum(total(v) for v in x(r)["sold_rev"].values()))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jsonl")
    ap.add_argument("--min-seats", type=int, default=6)
    ap.add_argument("--top", type=int, default=12)
    args = ap.parse_args()
    rows = seat_rows(args.jsonl)
    teams = defaultdict(list)
    for r in rows:
        teams[r["team"]].append(r)
    chosen = sorted((t for t in teams if len(teams[t]) >= args.min_seats),
                    key=lambda t: -st.mean(r["win"] for r in teams[t]))[:args.top]
    cols = {"ALL": profile(rows)}
    for t in chosen:
        cols[t] = profile(teams[t])
    keys = list(cols["ALL"].keys())
    width = 11
    print("%-24s" % "metric" + "".join("%*s" % (width, n[:width - 1]) for n in cols))
    for k in keys:
        cells = []
        for n in cols:
            v = cols[n][k]
            cells.append(("%.1f" % v if abs(v) < 100 and v != int(v) else "%.0f" % v) if v == v else "-")
        print("%-24s" % k + "".join("%*s" % (width, c) for c in cells))

    print("\n-- does the herd follow the town? (all verified seats, n=%d)" % len(rows))
    cows = [total(r["x"]["animals"].get("COW")) for r in rows]
    sheep = [total(r["x"]["animals"].get("SHEEP")) for r in rows]
    geese = [total(r["x"]["animals"].get("GOOSE")) for r in rows]
    print("  corr(cows bought, dairy shops open day 9)  %+.2f" % corr(cows, [r["dairy9"] for r in rows]))
    print("  corr(sheep bought, yarn stores open day 9) %+.2f" % corr(sheep, [r["yarn9"] for r in rows]))
    for k in range(0, 4):
        sub = [r for r in rows if r["dairy9"] == k]
        if sub:
            print("  dairy shops %d on day 9: seats %3d  cows %.1f  sheep %.1f  geese %.1f  bank %.0f" % (
                k, len(sub), st.mean(total(r["x"]["animals"].get("COW")) for r in sub),
                st.mean(total(r["x"]["animals"].get("SHEEP")) for r in sub),
                st.mean(total(r["x"]["animals"].get("GOOSE")) for r in sub), st.median(r["bank"] for r in sub)))
    for k in range(0, 3):
        sub = [r for r in rows if r["yarn9"] == k]
        if sub:
            print("  yarn stores %d on day 9: seats %3d  sheep %.1f  bank %.0f" % (
                k, len(sub), st.mean(total(r["x"]["animals"].get("SHEEP")) for r in sub), st.median(r["bank"] for r in sub)))

    print("\n-- selling curve (all seats): share of season units sold by day")
    for p in ("MILK", "WOOL", "STRAWBERRY", "MELON", "WHEAT", "FERTILIZER"):
        by_day = defaultdict(float)
        for r in rows:
            for d, v in (r["x"]["sold"].get(p) or {}).items():
                by_day[int(d)] += float(v)
        tot = sum(by_day.values()) or 1
        print("  %-10s" % p + " ".join("%2d" % round(100 * by_day.get(d, 0) / tot) for d in range(30)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
