#!/usr/bin/env python3
"""P3 — measure a guarded build against its own base, paired on seed and split by draw.

Two rules this harness enforces, both of them lessons this project has already paid for:

* **Paired on seed.** The shop draw moves bank by $46,661 between a 0-buyer and a 3-buyer town
  (P1), which is larger than any effect we are trying to detect. Arms that do not share a seed
  set are measuring the lottery.
* **Reported per draw bucket, never pooled.** A policy that only helps in a bad draw looks
  half-strength when averaged with the good draws where it correctly does nothing -- and one
  that only helps in a good draw is worthless, since the good draws are the games we already win.

Each arm plays the SAME opponent -- the unguarded base -- so the comparison is head to head and
the market is glutted from both sides, which is the condition the live game has and a `pass`
opponent does not.

    python p3_measure.py <base main.py> <variant main.py> [variant main.py ...] [--seeds N]
"""
import os
import statistics as st
import sys
from collections import defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
sys.path.insert(0, REPO)

from kaggle_environments import make                      # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

DEMAND = {"BAKERY": ["EGG", "WHEAT"],
          "BRUNCH_SPOT": ["EGG", "WHEAT", "STRAWBERRY"],
          "FARMERS_MARKET": ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY"],
          "ICE_CREAM_SHOP": ["STRAWBERRY", "MILK", "WHEAT"],
          "PET_CAFE": ["CARROT"],
          "PIZZA_SHOP": ["MILK", "TOMATO", "WHEAT"],
          "SMOOTHIE_SHOP": ["STRAWBERRY", "MILK"],
          "YARN_STORE": ["WOOL"]}
SEED0 = 4000
DRAW_DAY = 10
BUCKET_BY = os.environ.get("P3_BUCKET", "strawberry")


def quantile(v, p):
    v = sorted(v)
    return v[max(0, min(len(v) - 1, int(p * len(v))))]


def play(left, right, seed):
    env = make("kaggriculture",
               configuration={"episodeSteps": 720, "seed": int(seed)})
    env.reset(2)
    env.run([left, right])
    steps = env.steps
    at = min(DRAW_DAY * 24 + 23, len(steps) - 1)
    shops = (steps[at][0]["observation"].get("town") or {}).get("unlocked_shops") or []
    straw = sum(1 for s in shops if "STRAWBERRY" in DEMAND.get(s, []))
    final = (steps[-1][0]["observation"].get("town") or {}).get("unlocked_shops") or []
    if BUCKET_BY == "wool":
        # YARN_STORE is wool's only buyer; the bucket that matters for a yarn route is
        # whether the town ever opens one at all, not how early
        return (float(env.state[0].reward or 0), float(env.state[1].reward or 0),
                sum(1 for s in final if s == "YARN_STORE"))
    return (float(env.state[0].reward or 0), float(env.state[1].reward or 0), straw)


def bucket(n):
    if BUCKET_BY == "wool":
        return "no YARN_STORE" if n == 0 else "YARN_STORE x%d" % n
    return "poor draw (0-1 buyers)" if n <= 1 else "rich draw (2+ buyers)"


def main():
    # `--seeds N` consumes its VALUE too -- stripping only the flag left "24" behind as a
    # positional and the harness tried to load it as an agent file
    argv = sys.argv[1:]
    n = 24
    args = []
    i = 0
    while i < len(argv):
        if argv[i] == "--seeds" and i + 1 < len(argv):
            n = int(argv[i + 1])
            i += 2
            continue
        args.append(argv[i])
        i += 1
    if len(args) < 2:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    base, variants = args[0], args[1:]

    print("base    : %s" % base)
    for v in variants:
        print("variant : %s" % v)
    print("seeds   : %d, paired; opponent is the unguarded base in every arm\n" % n)

    results = defaultdict(list)
    for i in range(n):
        seed = SEED0 + i
        b_ours, b_theirs, straw = play(base, base, seed)
        results["BASE"].append((seed, b_ours, b_theirs, straw))
        for v in variants:
            v_ours, v_theirs, _ = play(v, base, seed)
            results[v].append((seed, v_ours, v_theirs, straw))
        if (i + 1) % 6 == 0:
            print("   ... %d/%d seeds" % (i + 1, n), file=sys.stderr)

    base_by_seed = {s: o for s, o, _, _ in results["BASE"]}

    head = "%-34s%8s%12s%12s%12s%10s" % ("arm", "n", "p10", "median", "vs base", "W-L-T")
    print("\n" + head)
    print("-" * len(head))
    for name in ["BASE"] + variants:
        rows = results[name]
        banks = [o for _, o, _, _ in rows]
        delta = st.median([o - base_by_seed[s] for s, o, _, _ in rows])
        w = sum(1 for _, o, t, _ in rows if o > t)
        ties = sum(1 for _, o, t, _ in rows if o == t)
        label = "BASE (self-play)" if name == "BASE" else os.path.basename(os.path.dirname(name))
        print("%-34s%8d%12s%12s%12s%10s"
              % (label, len(rows), format(quantile(banks, .10), ",.0f"),
                 format(st.median(banks), ",.0f"),
                 "--" if name == "BASE" else format(delta, "+,.0f"),
                 "%d-%d-%d" % (w, len(rows) - w - ties, ties)))

    print("\n\nsplit by the day-%d strawberry-buyer draw (paired deltas against BASE)\n" % DRAW_DAY)
    head2 = "%-34s%-24s%7s%12s%12s" % ("arm", "draw", "n", "median delta", "p10 delta")
    print(head2)
    print("-" * len(head2))
    for name in variants:
        by = defaultdict(list)
        for s, o, t, straw in results[name]:
            by[bucket(straw)].append(o - base_by_seed[s])
        label = os.path.basename(os.path.dirname(name))
        for b in sorted(by):
            d = by[b]
            print("%-34s%-24s%7d%12s%12s"
                  % (label, b, len(d), format(st.median(d), "+,.0f"),
                     format(quantile(d, .10), "+,.0f")))
        label = ""

    print("\nA variant that helps only in the rich-draw bucket is worthless -- those are the")
    print("games we already win. The bucket to read is the poor draw.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
