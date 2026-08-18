"""Isolates which mechanism costs money on the shipped baseline portfolio.

Master (45056c6, before this session) measured $70,915 pass / $49,212 mirror on
`sim_strawberry_portfolio.BASELINE`, 8 seeds, health clean. The current tree measures
$63,018 / $47,250 -- a real regression even though W2d is a proven no-op. This
monkeypatches `_market_orders` to a version identical to the shipped one except the
hire-reserve/feed-reserve throttle is disabled (`reserve = 0`, `feed_reserve = 0`,
i.e. budget = [farm["money"]] unconditionally) -- W2a (`_pick_task` urgency) and W2b
(`_can_plant` water-flow cap) are untouched, since neither lives in `_market_orders`.

    uv run python docs/research/sim_priority2_isolate_regression.py
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import actions, constants, routing  # noqa: E402
from sim_strawberry_portfolio import BASELINE, run  # noqa: E402

_ORIGINAL_MARKET_ORDERS = routing._market_orders


def _no_reserve_market_orders(metrics, farm, private, market_state, intent, day, hour):
    """Byte-for-byte the shipped `_market_orders`, with `reserve` and `feed_reserve`
    hardcoded to 0 -- i.e. the hire-reserve/feed-reserve mechanism disabled, W2a/W2b
    left fully active (they are not in this function)."""
    orders = routing._hire_orders(farm, hour, intent.hire_hands, reserve_for_feed=0.0)
    if hour == 1:
        budget = [farm["money"]]
        topup = routing._wheat_topup_order(metrics, farm, private, market_state, intent, day)
        if topup is not None:
            orders.append(topup)
        orders += routing._land_orders(budget, farm, intent)
        orders += routing._animal_orders(metrics, budget, farm, private, intent)
        orders += routing._seed_orders(metrics, budget, farm, private, intent, day)
    herd_size = sum(1 for row in farm["tiles"] for tile in row if routing._is_animal(tile))
    placed_or_held = herd_size + sum(private["shed"].get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
    wants_more_animals = placed_or_held < intent.geese_target + intent.sheep_target + intent.cow_target
    orders += routing._sell_orders(
        metrics, market_state, private["shed"], intent, herd_size, wants_more_animals
    )
    return actions.truncate_market_orders(metrics, orders, constants.MAX_MARKET_ORDERS_PER_TURN)


def measure(seeds, arm):
    opponent = BASELINE if arm == "mirror" else None
    return [run(seed, BASELINE, opponent) for seed in seeds]


def report(name, rows):
    money = [r["money"] for r in rows]
    print(f"{name}: mean=${statistics.mean(money):.0f} sd=${statistics.pstdev(money):.0f} "
          f"plost={sum(r['plants_lost'] for r in rows)} alost={sum(r['animals_lost'] for r in rows)}")


if __name__ == "__main__":
    SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)

    print("=== WITH hire-reserve/feed-reserve (current tree, as shipped) ===")
    report("pass", measure(SEEDS, "pass"))
    report("mirror", measure(SEEDS, "mirror"))

    routing._market_orders = _no_reserve_market_orders
    try:
        print("\n=== WITHOUT hire-reserve/feed-reserve (W2a/W2b still active) ===")
        report("pass", measure(SEEDS, "pass"))
        report("mirror", measure(SEEDS, "mirror"))
    finally:
        routing._market_orders = _ORIGINAL_MARKET_ORDERS
