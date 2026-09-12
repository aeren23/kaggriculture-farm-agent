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

`--seed-list` measures a specific set of towns rather than the first N seeds. The shop draw is
driven by the episode RNG and is independent of the agents, so seeds carrying a rare draw can be
found cheaply with short `pass`-vs-`pass` episodes and then benched directly -- without it, a
draw that shows up once in sixteen seeds can never be measured at all.

    python paired_measure.py <base main.py> <variant main.py> [more...] [--seeds N]
    python paired_measure.py <base main.py> <variant main.py> --seed-list 4006,4093,4113
"""
import json
import os
import statistics as st
import subprocess
import sys
from collections import defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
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
#: the step the package's SE program reads its own town-draw gate at (router.py: `step==432`)
V219_STEP = 432
TOMATO_SHOPS = ("PIZZA_SHOP", "FARMERS_MARKET")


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
    if BUCKET_BY == "tomato":
        # The package's own SE program decides at step 432 (day 18) on the count of
        # tomato-buying shop instances, so that is the draw to split on -- read at the
        # same step it is read at, not at DRAW_DAY.
        at18 = min(V219_STEP, len(steps) - 1)
        shops18 = (steps[at18][0]["observation"].get("town") or {}).get("unlocked_shops") or []
        return (float(env.state[0].reward or 0), float(env.state[1].reward or 0),
                sum(1 for s in shops18 if s in TOMATO_SHOPS))
    return (float(env.state[0].reward or 0), float(env.state[1].reward or 0), straw)


def run_arm_isolated(left, right, n, label):
    """Run one arm's whole seed set in its own process, and return its rows.

    **Arms must not share a process.** Measured 2026-09-12: single-arm runs of these
    packages are stable at 8-11 s an episode across 16 seeds, but a four-arm run in one
    process produced a single episode that took **2,173 seconds**, and a two-arm run one
    that took **4,061**. The cause was not found — it is not `sys.modules` growth (775
    entries, flat across 8 episodes) and not a module-name collision (the packages load
    their siblings under hashed names) — so rather than keep guessing, arms are isolated,
    which removes the whole class of interaction regardless of mechanism.

    A crashed or hung arm therefore costs that arm, not the run.
    """
    cmd = [sys.executable, os.path.abspath(__file__), "--worker", left, right,
           ",".join(str(s) for s in n)]
    try:
        proc = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=3600)
    except subprocess.TimeoutExpired:
        print("   %-28s TIMED OUT after 3600 s -- arm dropped" % label, file=sys.stderr)
        return []
    for line in proc.stdout.splitlines():
        if line.startswith("@@"):
            rows = json.loads(line[2:])
            print("   %-28s %d/%d seeds" % (label, len(rows), len(n)), file=sys.stderr)
            return [tuple(r) for r in rows]
    print("   %-28s FAILED: %s" % (label, (proc.stderr or "").strip().splitlines()[-1:]),
          file=sys.stderr)
    return []


def bucket(n):
    if BUCKET_BY == "wool":
        return "no YARN_STORE" if n == 0 else "YARN_STORE x%d" % n
    if BUCKET_BY == "tomato":
        return "no tomato shop" if n == 0 else "tomato shops x%d" % n
    return "poor draw (0-1 buyers)" if n <= 1 else "rich draw (2+ buyers)"


def worker_main(left, right, seeds):
    """One arm, one process: play every seed and emit the rows as JSON on a marker line."""
    rows = []
    for seed in seeds:
        ours, theirs, draw = play(left, right, seed)
        rows.append([seed, ours, theirs, draw])
    print("@@" + json.dumps(rows))
    return 0


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        return worker_main(sys.argv[2], sys.argv[3],
                           [int(x) for x in sys.argv[4].split(",") if x])

    # `--seeds N` consumes its VALUE too -- stripping only the flag left "24" behind as a
    # positional and the harness tried to load it as an agent file
    argv = sys.argv[1:]
    n = 24
    seed_list = None
    args = []
    i = 0
    while i < len(argv):
        if argv[i] == "--seeds" and i + 1 < len(argv):
            n = int(argv[i + 1])
            i += 2
            continue
        # An explicit seed list is how a rare draw gets measured at all. The shop draw is
        # driven by the episode RNG and is independent of the agents, so seeds carrying a
        # particular town can be found cheaply with short episodes and then benched directly
        # -- otherwise a draw that appears once in sixteen seeds is never measurable.
        if argv[i] == "--seed-list" and i + 1 < len(argv):
            seed_list = [int(x) for x in argv[i + 1].split(",") if x]
            i += 2
            continue
        args.append(argv[i])
        i += 1
    seeds = seed_list if seed_list else [SEED0 + k for k in range(n)]
    if len(args) < 2:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    base, variants = args[0], args[1:]

    print("base    : %s" % base)
    for v in variants:
        print("variant : %s" % v)
    print("seeds   : %d, paired; opponent is the unguarded base in every arm%s"
          % (len(seeds), "  (explicit list)" if seed_list else ""))

    results = defaultdict(list)
    for name in ["BASE"] + variants:
        left = base if name == "BASE" else name
        results[name] = run_arm_isolated(left, base, seeds, name)

    base_by_seed = {s: o for s, o, _, _ in results["BASE"]}

    head = "%-34s%8s%12s%12s%12s%10s" % ("arm", "n", "p10", "median", "vs base", "W-L-T")
    print("\n" + head)
    print("-" * len(head))
    for name in ["BASE"] + variants:
        rows = results[name]
        if not rows:
            # an arm that crashed or timed out is reported as such, not silently
            # averaged into nothing -- an empty arm used to raise from statistics.median
            print("%-34s%8s   arm produced no episodes (crashed or timed out)"
                  % (os.path.basename(os.path.dirname(name)), "-"))
            continue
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

    label_by = {"wool": "YARN_STORE draw (wool's only buyer)",
                "tomato": "day-18 tomato-shop draw, read where the package reads it",
                "strawberry": "day-%d strawberry-buyer draw" % DRAW_DAY}
    print("\n\nsplit by the %s (paired deltas against BASE)\n"
          % label_by.get(BUCKET_BY, BUCKET_BY))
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
