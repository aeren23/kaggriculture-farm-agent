#!/usr/bin/env python3
"""W-1 fix, second attempt: rebuild the market channel instead of redistributing it.

`ga-w1-cash-crater-2026-08-31.md` traced the island-GA executor's 4-6x to financing: the
compiler emits every sell at hour 0, when the shed holds only yesterday's leftovers, so the
executor sits at $0-$37 from day 5 to day 12, its `BUY_LAND` orders fail, NE and SW open nine
days late, and 29 of the genome's 33 strawberry tiles are never planted.

Post-processing the emitted table recovered **+44%** by moving sells to the back of the day,
but it cannot recover more: `push()` caps each turn at 10 orders and **drops the rest while
building the table**, so those orders are already gone.

**`bp["days"]` is not truncated.** The plant / animal / building schedule survives in full, so
the market channel can be re-derived from it rather than salvaged. That is what this does, and
it stays at the same `compile_spec` seam -- nothing under `scratch/ext/` is modified.

Three things make the rebuild tractable:

* **Seeds** come straight from `days[d]["plants"]`, bought a day early so they exist when the
  planting hour arrives.
* **Land** is retried on several days rather than a fixed few, because the original's failure
  was affordability, not scheduling.
* **Sells overshoot on purpose.** The compiler's own comment says it: *"SELL settles per unit
  and stops at an empty shed, so a modest overshoot self-clamps."* So sizing does not have to
  be exact -- but it does have to be *split*, because one large order dumps the whole shed into
  one price point. Small repeated orders across the back half of the day approximate the
  continuous selling our own route does on 395 turns against this executor's 86.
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
from ga_w1_spread_fix import spread_market                # noqa: E402
from islandga.compiler import compile_spec                # noqa: E402
from islandga.evaluate import full_observation            # noqa: E402
from islandga.executor import make_agent                  # noqa: E402

PASS_ACT = {"farmer": ["PASS"], "hands": [], "market": []}
SEEDS = (7000, 7003, 11, 16)
PER_TURN = 8
SELL_GOODS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
              "EGG", "MILK", "WOOL", "FERTILIZER")
SELL_HOURS = (14, 17, 20, 22)
SELL_CHUNK = 10
LAND_RETRY_SPAN = 12          # days over which a BUY_LAND is retried


def rebuild_market(bp, keep_hires=True, sell_goods=SELL_GOODS, keep_stock_sells=False,
                   flush_chunk=999):
    """Re-derive the whole market channel from the untruncated day schedule.

    `sell_goods` exists because the first version sold every good blindly, **including
    WHEAT**, and WHEAT is feed. The compiler subtracts `herd_by_day[d] + 1` from its own
    wheat sells for exactly that reason; ignoring it emptied the shed to zero by day 14 and
    cost 78% of the bank even though production rose. `keep_stock_sells` restores the
    compiler's own production-sized sell orders, placed late instead of at hour 0.
    """
    out = {}

    def push(turn, order):
        slot = out.setdefault(str(turn), [])
        if len(slot) < PER_TURN:
            slot.append(order)
            return True
        return False

    # HIRE was never the defect -- 321 orders got through -- so the original curve is kept
    # rather than re-invented, placed first so it cannot be crowded out.
    if keep_hires:
        for turn, orders in (bp.get("market") or {}).items():
            for order in orders:
                if isinstance(order, list) and order and order[0] == "HIRE":
                    day = int(turn) // 24
                    for hour in (1, 2, 3, 4, 5):
                        if push(day * 24 + hour, list(order)):
                            break

    unlock = (bp.get("meta") or {}).get("unlock") or {}
    for quad, day in sorted(unlock.items(), key=lambda kv: kv[1] if kv[1] is not None else 99):
        if day is None or day > 29:
            continue
        # retry across a span: the original failed on cash, not on timing
        for d in range(int(day), min(30, int(day) + LAND_RETRY_SPAN)):
            push(d * 24 + 6, ["BUY_LAND"])

    seen_animals = set()
    for day in range(30):
        spec = bp["days"].get(str(day)) or {}

        # seeds a day early, so the pouch is stocked when the planting hour comes
        want = Counter(crop for _, _, crop in (spec.get("plants") or []))
        buy_day = max(0, day - 1)
        hour = 7
        for crop, n in sorted(want.items()):
            while n > 0 and hour < 14:
                take = min(n, 6)
                if push(buy_day * 24 + hour, ["BUY_SEED", crop, take]):
                    n -= take
                hour += 1

        for entry in (spec.get("animals") or []):
            key = tuple(entry[:2]) + (entry[2],)
            if key in seen_animals:
                continue
            seen_animals.add(key)
            for d in range(day, min(30, day + 4)):
                push(d * 24 + 8, ["BUY_ANIMAL", entry[2], 1])

        if keep_stock_sells:
            # the compiler's own quantities -- production-sized and wheat-aware -- but
            # moved to the back of the day, where the day's harvest actually exists
            hour = 13
            for src in range(day * 24, day * 24 + 24):
                for order in (bp.get("market") or {}).get(str(src)) or []:
                    if order and order[0] == "SELL":
                        while hour < 24 and not push(day * 24 + hour, list(order)):
                            hour += 1
        if day >= 2:
            for good in sell_goods:
                for hour in SELL_HOURS:
                    push(day * 24 + hour, ["SELL", good, SELL_CHUNK])
        if day >= 28:                     # terminal flush, split so it is not one price point
            for good in SELL_GOODS:
                for hour in (10, 14, 18, 21):
                    push(day * 24 + hour, ["SELL", good, flush_chunk])

    new = dict(bp)
    new["market"] = out
    return new


def run(bp, seed):
    env = make("kaggriculture",
               configuration={"episodeSteps": 720, "seed": int(seed)})
    env.reset(2)
    agent = make_agent(bp)
    trading = 0
    money_at = {}
    quads = {}
    while not env.done:
        try:
            act = agent(full_observation(env, 0))
        except Exception:
            act = dict(PASS_ACT)
        if act.get("market"):
            trading += 1
        env.step([act, dict(PASS_ACT)])
        farm = env.state[0].observation["farms"][0]
        day = len(env.steps) // 24
        money_at[day] = farm.get("money")
        quads[day] = len(farm.get("unlocked_quadrants") or [])
    return (float(env.state[0].reward or 0), trading,
            max(quads.values()) if quads else 1, money_at)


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

    no_wheat = tuple(g for g in SELL_GOODS if g != "WHEAT")
    arms = {
        "stock": base,
        "spread + late sells": spread_market(base, late_sells=True),
        "rebuilt (sells all)": rebuild_market(base),
        "rebuilt, wheat kept": rebuild_market(base, sell_goods=no_wheat),
        "rebuilt + stock sells": rebuild_market(base, sell_goods=no_wheat,
                                                keep_stock_sells=True),
        "rebuilt, sells none": rebuild_market(base, sell_goods=(),
                                              keep_stock_sells=True),
    }

    head = "%-22s%11s%9s%7s%12s" % ("arm", "bank", "trading", "quads", "plantings")
    print(head)
    print("-" * len(head))
    for name, bp in arms.items():
        banks, trading, quads = [], [], []
        money = None
        for seed in SEEDS:
            bank, t, q, m = run(bp, seed)
            banks.append(bank)
            trading.append(t)
            quads.append(q)
            if money is None:
                money = m
        plants = plantings(bp, SEEDS[0])
        print("%-22s%11s%9.0f%7.0f%12d"
              % (name, format(st.median(banks), ",.0f"), st.median(trading),
                 st.median(quads), sum(plants.values())))
        print("      crops: %s" % dict(plants))
        print("      money d5/d6/d11/d12: %s"
              % ", ".join(str(int(money.get(d, 0))) for d in (5, 6, 11, 12)))

    print("\nagent_route, same portfolio, our executor: $173,508 on 185 plantings.")
    print("The cash line at days 5-12 is the one to read: the original sits at $0-$37")
    print("there, which is what makes its BUY_LAND orders fail.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
