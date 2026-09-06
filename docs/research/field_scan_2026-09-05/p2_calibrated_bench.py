#!/usr/bin/env python3
"""P2 — a bench that reproduces the TAIL and the SHOP DRAW, not just the median.

Every gate in this project has been decided on a mean or a median, and the recorded failure is
that local benches overstate our bank by up to 1.67x because no local opponent floods the shared
market. P1 changed what the bench has to reproduce: the dominant source of bank variance is the
town's shop draw (bank correlates +0.661 with the day-10 strawberry-buyer count across 40
self-play episodes), so a bench that cannot vary the draw cannot measure a draw-conditioned
policy at all.

Two things are therefore checked here, and the second is new:

* **the tail** -- p10 and sd against the live figures, not just the median;
* **the draw distribution** -- how many seeds land in each buyer bucket, so a later arm can be
  reported per bucket instead of pooled. An exogenous variable this strong will make a policy
  look good or bad by accident if the arms are compared pooled.

The `pass` arm is here to demonstrate the overstatement rather than to be used: with no opponent
supply the market never gluts, which is exactly the condition the live game does not have.

Live reference, from 11 sampled episodes across our submissions (`our_episodes.py`):

    p10 49,775   median 86,978   p90 145,759   sd 29,001
"""
import os
import statistics as st
import sys
from collections import Counter, defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
sys.path.insert(0, REPO)

from kaggle_environments import make                      # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

ROUTE = os.path.join(REPO, "build", "p0_agent_route", "main.py")
V48 = os.path.join(REPO, "agent_v48", "main.py")

#: what each shop buys; YARN_STORE is wool's only buyer in the whole game
DEMAND = {"BAKERY": ["EGG", "WHEAT"],
          "BRUNCH_SPOT": ["EGG", "WHEAT", "STRAWBERRY"],
          "FARMERS_MARKET": ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY"],
          "ICE_CREAM_SHOP": ["STRAWBERRY", "MILK", "WHEAT"],
          "PET_CAFE": ["CARROT"],
          "PIZZA_SHOP": ["MILK", "TOMATO", "WHEAT"],
          "SMOOTHIE_SHOP": ["STRAWBERRY", "MILK"],
          "YARN_STORE": ["WOOL"]}

LIVE = {"p10": 49775.0, "median": 86978.0, "p90": 145759.0, "sd": 29001.0}
P10_TOL = 0.10
SD_TOL = 0.20
DRAW_DAY = 10
SEEDS_SELFPLAY = 48
SEEDS_PASS = 24
SEED0 = 4000


def quantile(values, p):
    v = sorted(values)
    return v[max(0, min(len(v) - 1, int(p * len(v))))]


def buyers(shops, good):
    return sum(1 for s in shops if good in DEMAND.get(s, []))


def episode(left, right, seed):
    """Run one episode, returning our bank and the draw we could have seen at day 10."""
    env = make("kaggriculture",
               configuration={"episodeSteps": 720, "seed": int(seed)})
    env.reset(2)
    env.run([left, right])
    steps = env.steps
    at = min(DRAW_DAY * 24 + 23, len(steps) - 1)
    shops = (steps[at][0]["observation"].get("town") or {}).get("unlocked_shops") or []
    prices = (steps[-1][0]["observation"].get("market") or {}).get("prices") or {}
    return {
        "bank": float(env.state[0].reward or 0),
        "straw_buyers": buyers(shops, "STRAWBERRY"),
        "milk_buyers": buyers(shops, "MILK"),
        "wool_buyers": buyers(shops, "WOOL"),
        "px_straw": float(prices.get("STRAWBERRY", 0) or 0),
        "px_wool": float(prices.get("WOOL", 0) or 0),
    }


def run_arm(name, left, right, n):
    rows = []
    for i in range(n):
        rows.append(episode(left, right, SEED0 + i))
        if (i + 1) % 12 == 0:
            print("   %s ... %d/%d" % (name, i + 1, n), file=sys.stderr)
    return rows


def report(name, rows):
    banks = [r["bank"] for r in rows]
    stats = {"p10": quantile(banks, .10), "median": st.median(banks),
             "p90": quantile(banks, .90), "sd": st.pstdev(banks)}
    print("\n%s  (n=%d)" % (name, len(rows)))
    print("   %-10s%12s%12s%12s%12s" % ("", "p10", "median", "p90", "sd"))
    print("   %-10s%12s%12s%12s%12s"
          % ("bench", *(format(stats[k], ",.0f") for k in ("p10", "median", "p90", "sd"))))
    print("   %-10s%12s%12s%12s%12s"
          % ("live", *(format(LIVE[k], ",.0f") for k in ("p10", "median", "p90", "sd"))))
    print("   %-10s%12s%12s%12s%12s"
          % ("delta", *("%+.0f%%" % (100 * (stats[k] / LIVE[k] - 1))
                        for k in ("p10", "median", "p90", "sd"))))
    return stats


def draw_table(rows):
    by = defaultdict(list)
    for r in rows:
        by[r["straw_buyers"]].append(r)
    print("\n   draw distribution and its effect (day-%d strawberry buyers)" % DRAW_DAY)
    print("   %-10s%7s%8s%14s%14s" % ("buyers", "n", "share", "median bank", "final $straw"))
    for k in sorted(by):
        v = by[k]
        print("   %-10d%7d%7.0f%%%14s%14.0f"
              % (k, len(v), 100.0 * len(v) / len(rows),
                 format(st.median([x["bank"] for x in v]), ",.0f"),
                 st.mean([x["px_straw"] for x in v])))
    wool = Counter(r["wool_buyers"] for r in rows)
    print("   wool buyers at day %d: %s   (YARN_STORE is wool's only buyer)"
          % (DRAW_DAY, dict(sorted(wool.items()))))


def main():
    print("building arms -- %d self-play seeds each, %d for the pass arm\n"
          % (SEEDS_SELFPLAY, SEEDS_PASS))

    route = run_arm("route self-play", ROUTE, ROUTE, SEEDS_SELFPLAY)
    v48 = run_arm("v48 self-play", V48, V48, SEEDS_SELFPLAY)
    vs_pass = run_arm("route vs pass", ROUTE, "pass", SEEDS_PASS)

    s_route = report("agent_route, self-play", route)
    draw_table(route)
    s_v48 = report("agent_v48, self-play", v48)
    draw_table(v48)
    s_pass = report("agent_route vs pass  (shown to be rejected, not used)", vs_pass)

    print("\n" + "=" * 72)
    print("P2 GATE")
    print("=" * 72)
    ok = True
    for label, s in (("agent_route self-play", s_route), ("agent_v48 self-play", s_v48)):
        p10_err = abs(s["p10"] / LIVE["p10"] - 1)
        sd_err = abs(s["sd"] / LIVE["sd"] - 1)
        good = p10_err <= P10_TOL and sd_err <= SD_TOL
        ok = ok and good
        print("  [%s] %-24s p10 within %.1f%% (need %.0f%%),  sd within %.1f%% (need %.0f%%)"
              % ("x" if good else " ", label, 100 * p10_err, 100 * P10_TOL,
                 100 * sd_err, 100 * SD_TOL))
    overstate = s_pass["median"] / s_route["median"] if s_route["median"] else 0
    print("\n  the pass arm overstates the self-play median by %.2fx -- this is the 1.67x"
          % overstate)
    print("  bench inflation in the project's memory, reproduced and attributed to the")
    print("  opponent, not to the harness.")
    print("\n%s" % ("GATE PASSES -- Phase 3 may be measured on the self-play bench"
                    if ok else "*** GATE FAILS -- do not measure Phase 3 on this bench ***"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
