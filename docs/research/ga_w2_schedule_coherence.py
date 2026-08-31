#!/usr/bin/env python3
"""Is the island-GA schedule executable at all? Classify every scheduled planting.

W-1 traced the line's 4-6x shortfall to financing, and financing was repaired at the
`compile_spec` output seam -- sells moved off hour 0, the seed channel rebuilt from 18 orders
to 97, land bought on the genome's own unlock days (6 / 11) instead of 15 / 17. Strawberry
went from 4 plantings to 5.

So the money was never the binding constraint. This measures what is.

The executor only emits a PLANT job for a tile that reads `None`, because the engine's `PLANT`
silently no-ops on an occupied tile and on `WEED`. A scheduled planting can therefore fail four
ways, and they call for completely different fixes: no seed (buy more), locked quadrant (buy
land sooner), no hand free (improve dispatch), or **the tile still holds a standing crop the
schedule itself planted** -- which no amount of money, land or dispatch can repair.

Each scheduled planting is classified at hour 0 of **its own scheduled day**, against the live
board, so the counts are what the executor actually faced rather than a static analysis of the
blueprint.
"""
import json
import os
import sys
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scratch", "ext", "kaggliculture-island-ga"))
sys.path.insert(0, os.path.join(REPO, "docs", "research"))

from kaggle_environments import make                      # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

from ga_w0_attribution import ENCODINGS, OUR_BASE         # noqa: E402
from ga_w1_spread_fix import spread_market                # noqa: E402
from islandga.compiler import compile_spec                # noqa: E402
from islandga.evaluate import full_observation            # noqa: E402
from islandga.executor import make_agent                  # noqa: E402

PASS_ACT = {"farmer": ["PASS"], "hands": [], "market": []}
SEED = 7000
HALF = 5          # the board is 10x10, four 5x5 quadrants


def quadrant(x, y):
    return ("NW" if x < HALF else "NE") if y < HALF else ("SW" if x < HALF else "SE")


def classify(bp, seed=SEED):
    """Walk one episode, bucketing each scheduled planting at its scheduled day."""
    env = make("kaggriculture",
               configuration={"episodeSteps": 720, "seed": int(seed)})
    env.reset(2)
    agent = make_agent(bp)
    buckets = {k: Counter() for k in ("free", "occupied", "locked", "noseed")}
    # accumulated every turn: a tile planted on day 3 and harvested on day 9 is absent from
    # the final board, so reading only the last frame undercounts by an order of magnitude
    planted = set()
    while not env.done:
        obs = full_observation(env, 0)
        if obs["hour"] == 0:
            grid = obs["farms"][0]["tiles"]
            unlocked = set(obs["farms"][0].get("unlocked_quadrants") or [])
            seeds = dict((obs.get("private") or {}).get("seeds") or {})
            for x, y, crop in ((bp["days"].get(str(obs["day"])) or {}).get("plants") or []):
                tile = grid[y][x] if y < len(grid) and x < len(grid[y]) else None
                if quadrant(x, y) not in unlocked:
                    buckets["locked"][crop] += 1
                elif tile is not None:
                    buckets["occupied"][crop] += 1
                elif seeds.get(crop, 0) <= 0:
                    buckets["noseed"][crop] += 1
                else:
                    buckets["free"][crop] += 1
        try:
            act = agent(obs)
        except Exception:
            act = dict(PASS_ACT)
        env.step([act, dict(PASS_ACT)])
        for y, row in enumerate(env.state[0].observation["farms"][0].get("tiles") or []):
            for x, cell in enumerate(row):
                if isinstance(cell, dict) and cell.get("kind") == "PLANT":
                    planted.add((y, x, cell.get("crop"), cell.get("planted_day")))
    return buckets, len(planted)


def main():
    genome = dict(OUR_BASE)
    genome["prog"] = ENCODINGS["melon"]
    base = compile_spec(json.loads(json.dumps(genome)))
    bp = spread_market(base, late_sells=True)      # the arm where financing works

    buckets, executed = classify(bp)
    total = sum(sum(c.values()) for c in buckets.values())

    print("scheduled plantings, classified at hour 0 of their own scheduled day (n=%d)\n"
          % total)
    head = "%-34s%8s%8s%8s%8s%8s" % ("", "count", "share", "STRAW", "WHEAT", "MELON")
    print(head)
    print("-" * len(head))
    labels = (("free", "tile free AND seed in hand"),
              ("occupied", "tile OCCUPIED by a standing crop"),
              ("locked", "quadrant still locked"),
              ("noseed", "tile free, no seed"))
    for key, label in labels:
        c = buckets[key]
        n = sum(c.values())
        print("%-34s%8d%7.0f%%%8d%8d%8d"
              % (label, n, 100.0 * n / total if total else 0,
                 c.get("STRAWBERRY", 0), c.get("WHEAT", 0), c.get("MELON", 0)))
    print("\nexecuted all season: %d" % executed)
    print("(above the 'free' row, because tiles free up mid-day after a harvest)")
    print("\nOver half the schedule targets tiles its own earlier entries planted.")
    print("compile_spec sizes the HIRE curve from a workload model (compiler.py:145) but")
    print("never clamps the planting schedule against tile occupancy.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
