"""Probes whether the hire-reserve gate is still needed once _wheat_topup_order's
check-order bug is fixed (agent/routing.py, fixed 2026-08-18). Forces reserve=0
unconditionally at hour 1 on top of the now-fixed topup, to see whether the
combined system reproduces `master` without the reserve mechanism at all.

    uv run python docs/research/sim_priority2_w2g_reserve_probe.py
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import actions, constants, market, routing  # noqa: E402
from sim_strawberry_portfolio import BASELINE, run  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)


def make_market_orders(reserve_mode: str):
    """reserve_mode: 'current' (unchanged), 'off' (always 0)."""
    def _market_orders(metrics, farm, private, market_state, intent, day, hour):
        feed_reserve = 0.0
        if hour == 0:
            herd_size = sum(1 for row in farm["tiles"] for tile in row if routing._is_animal(tile))
            herd_size += sum(private["shed"].get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
            if herd_size > 0 and private["shed"].get("WHEAT", 0) < herd_size * constants.FEED_CRITICAL_DAYS_BUFFER:
                topup_mock = routing._wheat_topup_order(metrics, farm, private, market_state, intent, day)
                if topup_mock is not None:
                    qty_mock = int(topup_mock[2]) if len(topup_mock) > 2 else 0
                    feed_reserve = market.cumulative_buy_cost("WHEAT", qty_mock, market_state["inventory"]["WHEAT"] - 1)

        orders = routing._hire_orders(farm, hour, intent.hire_hands, reserve_for_feed=feed_reserve)
        if hour == 1:
            if reserve_mode == "off":
                reserve = 0.0
            else:
                current_hands = len(farm["hands"])
                hands_still_needed = max(0, intent.hire_hands - current_hands)
                reserve = routing._cost_to_hire(intent.hire_hands) if hands_still_needed > 0 else 0.0

            topup = routing._wheat_topup_order(metrics, farm, private, market_state, intent, day, hire_reserve=reserve)
            if topup is not None:
                orders.append(topup)
                qty = int(topup[2]) if len(topup) > 2 else 0
                actual_cost = market.cumulative_buy_cost("WHEAT", qty, market_state["inventory"]["WHEAT"] - 1)
                budget = [max(0.0, farm["money"] - reserve - actual_cost)]
            else:
                budget = [max(0.0, farm["money"] - reserve)]

            orders += routing._land_orders(budget, farm, intent)
            orders += routing._animal_orders(metrics, budget, farm, private, intent)
            orders += routing._seed_orders(metrics, budget, farm, private, intent, day)

        herd_size = sum(1 for row in farm["tiles"] for tile in row if routing._is_animal(tile))
        placed_or_held = herd_size + sum(private["shed"].get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
        wants_more = placed_or_held < intent.geese_target + intent.sheep_target + intent.cow_target
        orders += routing._sell_orders(metrics, market_state, private["shed"], intent, herd_size, wants_more)
        return actions.truncate_market_orders(metrics, orders, constants.MAX_MARKET_ORDERS_PER_TURN)
    return _market_orders


def measure(seeds, arm):
    opp = BASELINE if arm == "mirror" else None
    return [run(s, BASELINE, opp) for s in seeds]


def report(name, rows, seeds):
    money = [r["money"] for r in rows]
    print(f"{name}: mean=${statistics.mean(money):.0f} sd=${statistics.pstdev(money):.0f} "
          f"plost={sum(r['plants_lost'] for r in rows)} alost={sum(r['animals_lost'] for r in rows)}")
    for s, r in zip(seeds, rows):
        if r["plants_lost"] or r["animals_lost"]:
            print(f"    seed={s}: money={r['money']:.0f} plost={r['plants_lost']} alost={r['animals_lost']}")


if __name__ == "__main__":
    _ORIGINAL = routing._market_orders

    for name, mode in [("reserve current (as shipped, fixed topup)", "current"),
                        ("reserve OFF (fixed topup, no reserve at all)", "off")]:
        routing._market_orders = make_market_orders(mode)
        print(f"\n=== {name} ===")
        report("pass", measure(SEEDS, "pass"), SEEDS)
        report("mirror", measure(SEEDS, "mirror"), SEEDS)

    routing._market_orders = _ORIGINAL
