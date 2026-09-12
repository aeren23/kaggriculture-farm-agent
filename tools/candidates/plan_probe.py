#!/usr/bin/env python3
"""Which of the package's 13 action tapes does the router actually pick, and how often?

`router.py` holds thirteen complete 719-step tapes in `actions.json` and chooses between them
once, at step 144 (day 6), on the first two shops the town opened:

    if step == ROUTE_STEP:      state.plan = SHOP_PLANS.get(tuple(shops[:2]), 0)
    if step == FINAL_PLAN_STEP: state.plan = 2

Every one of the fifteen mappings in `SHOP_PLANS` involves YARN_STORE; any other pair keeps
plan 0. Plan 2 is the shared endgame tape from day 27 on, not a route choice.

Before asking whether that selector is well-calibrated, it is worth knowing what it is even
doing on the seed set we measure with -- a selector that returns plan 0 in fifteen of sixteen
seeds cannot be the thing separating us from the field, and an alternative-tape experiment
would be measuring nothing.

`SHOP_PLANS` is read out of the router source rather than duplicated here, so this cannot
drift away from the package it is describing.

    python plan_probe.py <base main.py> [--seeds N]
"""
import ast
import os
import re
import sys
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from kaggle_environments import make                      # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

SEED0 = 4000


def shop_plans(router_path):
    """The router's own SHOP_PLANS table, parsed from its source."""
    source = open(router_path, encoding="utf-8").read()
    match = re.search(r"^SHOP_PLANS\s*=\s*(\{.*?^\})", source, re.S | re.M)
    if not match:
        raise SystemExit("SHOP_PLANS not found in %s -- the selector has moved" % router_path)
    step = re.search(r"^ROUTE_STEP\s*=\s*(\d+)", source, re.M)
    if not step:
        raise SystemExit("ROUTE_STEP not found in %s" % router_path)
    return ast.literal_eval(match.group(1)), int(step.group(1))


def main():
    argv = sys.argv[1:]
    n = 16
    args = []
    i = 0
    while i < len(argv):
        if argv[i] == "--seeds" and i + 1 < len(argv):
            n = int(argv[i + 1])
            i += 2
            continue
        args.append(argv[i])
        i += 1
    if not args:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    base = args[0]
    plans, route_step = shop_plans(os.path.join(os.path.dirname(os.path.abspath(base)),
                                                "router.py"))

    print("base       : %s" % base)
    print("selector   : %d mappings, decided at step %d (day %d)\n"
          % (len(plans), route_step, route_step // 24))

    chosen = Counter()
    print("  %-7s%12s  %-34s%6s" % ("seed", "bank", "first two shops", "plan"))
    for k in range(n):
        seed = SEED0 + k
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed})
        env.reset(2)
        env.run([base, base])
        at = min(route_step, len(env.steps) - 1)
        shops = (env.steps[at][0]["observation"].get("town") or {}).get("unlocked_shops") or []
        pair = tuple(shops[:2])
        plan = plans.get(pair, 0)
        chosen[plan] += 1
        print("  %-7d%12s  %-34s%6d"
              % (seed, format(float(env.state[0].reward or 0), ",.0f"),
                 " + ".join(pair) or "(none yet)", plan))

    print("\nplans chosen: %s"
          % ", ".join("plan %d x%d" % (p, c) for p, c in sorted(chosen.items())))
    if len(chosen) == 1:
        print("The selector returns ONE tape across this whole seed set -- forcing alternatives")
        print("on it would compare tapes the live draw would never have selected. Widen the seed")
        print("set, or pick seeds by their draw, before reading any tape comparison.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
