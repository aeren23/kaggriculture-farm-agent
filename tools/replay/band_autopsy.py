#!/usr/bin/env python3
"""Where does the gap to a rating band open? Ledger every episode against it, in one pass.

Phase A of `docs/plans-2/step15-mine-the-band-we-cannot-beat.md`. Across 757 live episodes we
lose **82% of our games against opponents rated 2750-2850, by a median of $285** -- a quarter of
one percent of bank, on a board already profiled as identical to ours. That is the whole
distance to the top-10 cutoff, and this answers the only question that matters about it: is the
$285 concentrated in something nameable, or spread evenly?

It streams rather than hoards: each replay is downloaded, reduced to a per-product and per-day
summary by `money_ledger.ledger`, and **deleted**. Forty-eight replays are ~1.4 GB on disk and
about 6 MB as summaries.

Two readings this reports and keeps apart:

* **per product** -- the exact-revenue columns, aggregated across the band. A real mechanism is
  concentrated; a spread-even result means there is no single mechanism to build, which is a
  finding and not a failure.
* **per day** -- when the bank curves separate. The earlier it opens, the more it is an
  opening or mid-game behaviour rather than an endgame one; `endgame_audit.py` already showed
  both sides liquidate clean, so a late-opening gap would contradict that.

**Prediction written before running it** (step15 §3): if the band's edge is the contested-market
trading v42 introduced, the gap concentrates in the steep-curve goods -- MILK, WOOL, STRAWBERRY,
MELON -- and in days 12-24, and is near zero in WHEAT and EGG whose glut curves are flat.

    python band_autopsy.py <episodes.json> [--limit N] [--out summary.json]
"""
import json
import os
import statistics as st
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

from money_ledger import ledger                      # noqa: E402

CDN = "https://www.kaggleusercontent.com/episodes/%s.json"
CACHE = os.path.join(REPO, "build", "_band_cache")
GOODS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
         "EGG", "MILK", "WOOL", "FERTILIZER")
STEEP = ("MILK", "WOOL", "STRAWBERRY", "MELON")
FLAT = ("WHEAT", "EGG")


def fetch(episode):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, "%s.json" % episode)
    if not os.path.exists(path):
        urllib.request.urlretrieve(CDN % episode, path)
    return path


def summarise(path, our_seat):
    replay = json.load(open(path, encoding="utf-8"))
    ours = ledger(replay, our_seat)
    theirs = ledger(replay, 1 - our_seat)
    if abs(ours["residual"]) > 0.5 or abs(theirs["residual"]) > 0.5:
        return None                       # partition broken; refuse to report it
    return {
        "ours_final": ours["final"], "theirs_final": theirs["final"],
        "revenue_gap": {g: theirs["revenue"].get(g, 0.0) - ours["revenue"].get(g, 0.0)
                        for g in GOODS},
        "exact_share": {g: (ours["exact"].get(g, 0.0) + theirs["exact"].get(g, 0.0))
                        for g in GOODS},
        "earned_gap": theirs["gross_in"] - ours["gross_in"],
        "spent_gap": theirs["gross_out"] - ours["gross_out"],
        "day_gap": [t - o for o, t in zip(ours["by_day"], theirs["by_day"])],
    }


def main():
    argv = sys.argv[1:]
    args = [a for a in argv if not a.startswith("--")]
    flags = {}
    for i, a in enumerate(argv):
        if a.startswith("--") and i + 1 < len(argv):
            flags[a[2:]] = argv[i + 1]
            if argv[i + 1] in args:
                args.remove(argv[i + 1])
    if not args:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    episodes = json.load(open(args[0], encoding="utf-8"))
    limit = int(flags.get("limit", len(episodes)))
    out_path = flags.get("out", os.path.join(REPO, "build", "band_summary.json"))

    rows = []
    for k, ep in enumerate(episodes[:limit]):
        eid = ep["episode"]
        try:
            path = fetch(eid)
            row = summarise(path, int(ep.get("seat", 0)))
        except Exception as exc:
            print("  %-12s FAILED %s: %s" % (eid, type(exc).__name__, exc))
            continue
        finally:
            try:
                os.remove(os.path.join(CACHE, "%s.json" % eid))
            except OSError:
                pass
        if row is None:
            print("  %-12s partition broken -- skipped" % eid)
            continue
        row["episode"] = eid
        row["opp_score"] = ep.get("opp_score")
        rows.append(row)
        print("  [%2d/%d] %-12s opp %6.0f  margin %+9.0f"
              % (k + 1, min(limit, len(episodes)), eid, ep.get("opp_score") or 0,
                 row["ours_final"] - row["theirs_final"]), flush=True)

    if not rows:
        raise SystemExit("no episodes could be summarised")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(rows, fh)

    print("\n%d episodes summarised  (wrote %s)\n" % (len(rows), out_path))
    margins = [r["ours_final"] - r["theirs_final"] for r in rows]
    print("margin      median %s   mean %s"
          % (format(st.median(margins), "+,.0f"),
             format(sum(margins) / len(margins), "+,.0f")))
    print("gross earned gap (them - us)  median %s"
          % format(st.median([r["earned_gap"] for r in rows]), "+,.0f"))
    print("gross spent  gap (them - us)  median %s"
          % format(st.median([r["spent_gap"] for r in rows]), "+,.0f"))

    head = "\n%-12s%14s%14s%10s" % ("product", "median gap", "mean gap", "exact%")
    print(head)
    print("-" * (len(head) - 1))
    totals = {}
    for g in GOODS:
        vals = [r["revenue_gap"][g] for r in rows]
        exact = sum(r["exact_share"][g] for r in rows)
        gross = sum(abs(r["revenue_gap"][g]) for r in rows) or 1.0
        totals[g] = st.median(vals)
        print("%-12s%14s%14s%9.0f%%"
              % (g, format(st.median(vals), "+,.0f"),
                 format(sum(vals) / len(vals), "+,.0f"),
                 100.0 * min(1.0, exact / (gross * len(rows)))))

    steep = sum(totals[g] for g in STEEP)
    flat = sum(totals[g] for g in FLAT)
    print("\nsteep-curve goods (%s) summed median gap: %s"
          % ("/".join(STEEP), format(steep, "+,.0f")))
    print("flat-curve goods  (%s) summed median gap: %s"
          % ("/".join(FLAT), format(flat, "+,.0f")))
    print("step15 §3 predicted the gap concentrates in the steep goods and is near zero in the")
    print("flat ones. A spread-even result means there is no single mechanism to build.")

    days = max(len(r["day_gap"]) for r in rows)
    print("\nwhen the gap opens (median cumulative bank gap, them - us)\n")
    line = ""
    for d in range(days):
        vals = [r["day_gap"][d] for r in rows if len(r["day_gap"]) > d]
        if vals:
            line += " d%d:%s" % (d + 1, format(st.median(vals), "+,.0f"))
        if (d + 1) % 6 == 0:
            print("   " + line)
            line = ""
    if line:
        print("   " + line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
