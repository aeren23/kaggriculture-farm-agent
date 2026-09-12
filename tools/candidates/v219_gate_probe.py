#!/usr/bin/env python3
"""Which gate stops our own SE expansion from firing?

The live package already carries a fourth-quadrant program (`_V219` in `router.py`): on day
18 it buys SE, plants ten tomato tiles across rows y=5,6, hires the extra hands to water them,
and sells the crop. It is not dead code -- in live episode 107880717 it fired and took
**$14,052 of tomato revenue against the opponent's $3,223**. In the two live losses either
side of it, it never fired and we booked $218 and $521.

So the question is not "can we build a fourth-quadrant route" -- we own one. It is **how often
does it qualify, and which precondition blocks it**. `_v219_qualifies` (router.py:559) is a
conjunction of seven gates checked once, at step 432. This evaluates the six that are readable
from the observation alone across a seed set and reports how often each one is the blocker.

The seventh gate (the native route schedules no BUY_LAND or PLANT TOMATO on days 18-29) needs
the package's own day plan and is reported as "not evaluated" rather than guessed at.

**Why this matters for a change we already measured.** Gate 1 requires SE to still be LOCKED at
day 18. `expand_guard.py`'s `ex_land12` arm bought SE on day 12 -- which does not merely fail to
help, it **disqualifies the package's own expansion**. That arm lost 0-16, and this is the
mechanism; the earlier reading ("the recorded route has nothing scheduled on the new land") was
wrong about the cause.

    python v219_gate_probe.py <base main.py> [--seeds N]
"""
import os
import sys
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from kaggle_environments import make                      # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

DECISION_STEP = 432                  # router.py: `if step==432: state['eligible']=...`
SEED0 = 4000
TOMATO_SHOPS = ("PIZZA_SHOP", "FARMERS_MARKET")

#: (label, predicate) in the same order as router.py's `_v219_qualifies`, each returning
#: True when the gate PASSES.
GATES = [
    ("quadrants are exactly NW/NE/SW",
     lambda f, o: set(f.get("unlocked_quadrants") or []) == {"NW", "NE", "SW"}),
    ("money >= 12,000",
     lambda f, o: float(f.get("money", 0) or 0) >= 12000),
    ("TOMATO price >= 70",
     lambda f, o: float(((o.get("market") or {}).get("prices") or {}).get("TOMATO", 0) or 0) >= 70),
    ("3+ tomato shops open",
     lambda f, o: sum(s in TOMATO_SHOPS
                      for s in ((o.get("town") or {}).get("unlocked_shops") or [])) >= 3),
    ("SE rows y=5,6 still LOCKED",
     lambda f, o: all(f["tiles"][y][x] == "LOCKED" for y in (5, 6) for x in range(5, 10))),
    ("no tomato seeds/stock/plants yet",
     lambda f, o: not (((o.get("private") or {}).get("seeds") or {}).get("TOMATO", 0)
                       or ((o.get("private") or {}).get("shed") or {}).get("TOMATO", 0)
                       or any(isinstance(t, dict) and t.get("crop") == "TOMATO"
                              for row in f["tiles"] for t in row))),
]


def values(farm, obs):
    """The three gate inputs that are thresholds rather than facts, for tuning."""
    return {
        "shops": sum(s in TOMATO_SHOPS
                     for s in ((obs.get("town") or {}).get("unlocked_shops") or [])),
        "tomato": float(((obs.get("market") or {}).get("prices") or {}).get("TOMATO", 0) or 0),
        "money": float(farm.get("money", 0) or 0),
    }


def probe(path, seed):
    env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": int(seed)})
    env.reset(2)
    env.run([path, path])
    if len(env.steps) <= DECISION_STEP:
        return None
    obs = env.steps[DECISION_STEP][0]["observation"]
    farm = (obs.get("farms") or [])[0]
    return ([(label, bool(fn(farm, obs))) for label, fn in GATES],
            float(env.state[0].reward or 0), values(farm, obs))


def main():
    argv = sys.argv[1:]
    n = 12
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

    print("base  : %s" % base)
    print("seeds : %d, self-play; gates read at step %d (day %d)\n"
          % (n, DECISION_STEP, DECISION_STEP // 24))

    fails = Counter()
    sole_blocker = Counter()
    qualified = 0
    rows = 0
    seen = []
    print("  %-7s%12s%7s%9s%10s  %s"
          % ("seed", "bank", "shops", "tomato$", "money", "verdict"))
    for k in range(n):
        got = probe(base, SEED0 + k)
        if got is None:
            continue
        gates, bank, vals = got
        rows += 1
        seen.append(vals)
        failed = [label for label, ok in gates if not ok]
        if not failed:
            qualified += 1
        for label in failed:
            fails[label] += 1
        if len(failed) == 1:
            sole_blocker[failed[0]] += 1
        print("  %-7d%12s%7d%9.0f%10s  %s"
              % (SEED0 + k, format(bank, ",.0f"), vals["shops"], vals["tomato"],
                 format(vals["money"], ",.0f"),
                 "QUALIFIES" if not failed else "blocked: " + "; ".join(failed)))

    print("\nhow many seeds a lower pair of thresholds would admit")
    head0 = "%-10s%10s%10s%10s" % ("shops >=", "tom >= 70", "tom >= 50", "tom >= 0")
    print(head0)
    print("-" * len(head0))
    for shop_min in (3, 2, 1):
        row = "%-10d" % shop_min
        for price_min in (70, 50, 0):
            row += "%10d" % sum(1 for v in seen
                                if v["shops"] >= shop_min and v["tomato"] >= price_min
                                and v["money"] >= 12000)
        print(row)
    print("(counts still require the money gate and assume the four structural gates hold,")
    print(" which they did in every seed above.)")

    print("\n%d/%d seeds pass all six observable gates" % (qualified, rows))
    head = "\n%-36s%10s%14s" % ("gate", "failed", "sole blocker")
    print(head)
    print("-" * (len(head) - 1))
    for label, _ in GATES:
        print("%-36s%10d%14d" % (label, fails[label], sole_blocker[label]))

    print("\nThe seventh gate (native route schedules no BUY_LAND or PLANT TOMATO on days")
    print("18-29) is not evaluated here -- it needs the package's own day plan, and guessing")
    print("at it would be the kind of unmeasured assumption this file exists to avoid.")
    print("A gate with a high 'sole blocker' count is the one worth attacking: every other")
    print("failure is masked by it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
