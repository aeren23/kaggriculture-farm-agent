#!/usr/bin/env python3
"""W-1 fix: spread the compiler's market channel across the day instead of 3 hours.

`ga-w1-executor-diagnosis-2026-08-31.md` traced the 4-6x to the market channel: the executor
trades on **86 of 720 turns** against our route's 395, issues **18 BUY_SEED** against our 106,
and therefore plants **82 tiles against 185** -- only **4 strawberry against the 33 the genome
allocates**.

Reading `compiler.py` finds the cause, and it is not in `executor.py` at all. The whole
market channel is emitted into three hours of each day:

    t0 = d*24      -- every sell for the day
    t1 = d*24 + 1  -- seeds, animals, land, hires
    t2 = d*24 + 2  -- overflow hires

Three turns x 30 days = 90, and 86 were measured. `push()` then caps each turn at 10 orders
and **silently drops the rest at compile time**, which is why an earlier probe counting orders
in the emitted action list found "zero dropped past the cap": they never reach the list.
31% of the executor's trading turns sit exactly at the cap.

Two independent defects follow, and this script separates them:

* **`spread`** -- redistribute each day's surviving orders across all 24 hours, preserving
  their relative order. Costs nothing and tests the truncation half.
* **`late_sells`** -- additionally move sells to the back half of the day. The compiler sells
  at hour 0, i.e. *before* the day's harvests exist, so a sell can only ever move yesterday's
  shed. This tests the "sell as production arrives" half.

Nothing under `scratch/ext/` is modified: `compile_spec` is a pure function and this
post-processes its output, which is the same seam the earlier integration used.
"""
import json
import os
import statistics as st
import sys
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = os.path.join(REPO, "scratch", "ext", "kaggliculture-island-ga")
sys.path.insert(0, REPO)
sys.path.insert(0, LIB)
sys.path.insert(0, os.path.join(REPO, "docs", "research"))

from kaggle_environments import make                      # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

from ga_w0_attribution import ENCODINGS, OUR_BASE         # noqa: E402
from islandga.compiler import compile_spec                # noqa: E402
from islandga.evaluate import full_observation            # noqa: E402
from islandga.executor import make_agent                  # noqa: E402

PASS_ACT = {"farmer": ["PASS"], "hands": [], "market": []}
SEEDS = (7000, 7003, 11, 16)
PER_TURN = 8          # leave headroom under the engine's 10-order cap


def spread_market(bp, late_sells=False):
    """Redistribute each day's orders over its 24 hours, preserving order.

    Purchases stay at the front of the day because they enable it (seeds must exist before
    the planting hours); sells optionally move to the back half so they can carry the day's
    own harvest rather than only yesterday's shed.
    """
    out = {}
    for day in range(30):
        buys, sells = [], []
        for hour in range(24):
            for order in bp["market"].get(str(day * 24 + hour)) or []:
                (sells if order and order[0] == "SELL" else buys).append(list(order))
        if not (buys or sells):
            continue

        def place(orders, hours):
            """Fill `hours` round-robin so no turn exceeds PER_TURN.

            The first version called this twice over the SAME hour range when
            `late_sells` was off, so a turn could receive PER_TURN buys and PER_TURN sells
            and the engine's 10-order cap then dropped the excess. That made the
            `spread`-only arm look worse than stock when it was really losing orders --
            an artefact of the harness, not a result.
            """
            for i, order in enumerate(orders):
                hour = hours[(i // PER_TURN) % len(hours)]
                out.setdefault(str(day * 24 + hour), []).append(order)

        if late_sells:
            place(buys, list(range(0, 12)))
            place(sells, list(range(12, 24)))
        else:
            # one shared budget, so buys and sells cannot collide on a turn
            place(buys + sells, list(range(0, 24)))
    new = dict(bp)
    new["market"] = out
    return new



def seed_refill(bp):
    """Re-emit the seed demand the compiler's 10-order cap truncated away.

    `spread_market` can only redistribute orders that survived compilation; `push()` drops
    the rest while building the table, so redistribution alone leaves STRAWBERRY at 4 of the
    33 tiles the genome allocates. This recomputes what each day's plant targets need and
    adds `BUY_SEED` orders for the shortfall, one day ahead so the seed exists when the
    planting hour arrives.
    """
    from islandga.engine_facts import CROPS
    out = {k: [list(o) for o in v] for k, v in bp["market"].items()}
    for day in range(30):
        want = Counter()
        for x, y, crop in ((bp["days"].get(str(day)) or {}).get("plants") or []):
            want[crop] += 1
        if not want:
            continue
        buy_day = max(0, day - 1)
        hour = 0
        for crop, n in sorted(want.items()):
            while n > 0 and hour < 12:
                turn = str(buy_day * 24 + hour)
                slot = out.setdefault(turn, [])
                if len(slot) >= PER_TURN:
                    hour += 1
                    continue
                take = min(n, 6)
                slot.append(["BUY_SEED", crop, take])
                n -= take
                hour += 1
    new = dict(bp)
    new["market"] = out
    return new


def run(bp, seed):
    env = make("kaggriculture",
               configuration={"episodeSteps": 720, "seed": int(seed)})
    env.reset(2)
    agent = make_agent(bp)
    turns_trading = 0
    orders = Counter()
    while not env.done:
        try:
            act = agent(full_observation(env, 0))
        except Exception:
            act = dict(PASS_ACT)
        market = act.get("market") or []
        if market:
            turns_trading += 1
        for o in market:
            if isinstance(o, list) and o:
                orders[o[0]] += 1
        env.step([act, dict(PASS_ACT)])
    farm = env.state[0].observation["farms"][0]
    return float(env.state[0].reward or 0), turns_trading, orders


def plantings(bp, seed):
    env = make("kaggriculture",
               configuration={"episodeSteps": 720, "seed": int(seed)})
    env.reset(2)
    agent = make_agent(bp)
    seen = set()
    while not env.done:
        try:
            act = agent(full_observation(env, 0))
        except Exception:
            act = dict(PASS_ACT)
        env.step([act, dict(PASS_ACT)])
        for y, row in enumerate(env.state[0].observation["farms"][0].get("tiles") or []):
            for x, cell in enumerate(row):
                if isinstance(cell, dict) and cell.get("kind") == "PLANT":
                    seen.add((y, x, cell.get("crop"), cell.get("planted_day")))
    return Counter(c for _, _, c, _ in seen)


def main():
    genome = dict(OUR_BASE)
    genome["prog"] = ENCODINGS["melon"]
    base = compile_spec(json.loads(json.dumps(genome)))

    arms = {
        "stock (3 hours/day)": base,
        "spread (24 hours)": spread_market(base),
        "spread + late sells": spread_market(base, late_sells=True),
        "+ seed refill": seed_refill(spread_market(base, late_sells=True)),
    }

    head = ("%-22s%11s%10s%10s%10s%12s"
            % ("arm", "bank", "trading", "SELL", "BUY_SEED", "plantings"))
    print(head)
    print("-" * len(head))
    for name, bp in arms.items():
        banks, trading, orders = [], [], Counter()
        for seed in SEEDS:
            bank, t, o = run(bp, seed)
            banks.append(bank)
            trading.append(t)
            orders += o
        plants = plantings(bp, SEEDS[0])
        n = len(SEEDS)
        print("%-22s%11s%10.0f%10d%10d%12d"
              % (name, format(st.median(banks), ",.0f"), st.median(trading),
                 orders["SELL"] // n, orders["BUY_SEED"] // n, sum(plants.values())))
        print("      crops: %s" % dict(plants))

    print("\nagent_route, same portfolio, our executor: $173,508 on 185 plantings.")
    print("A bank that moves with `spread` means the compiler's 3-hour window and its")
    print("silent 10-order truncation were the defect, not anything in executor.py.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
