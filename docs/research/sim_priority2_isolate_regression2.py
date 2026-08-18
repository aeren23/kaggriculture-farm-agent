"""Isolate regression costs for W2a and W2b on top of Fix 1 disabled."""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments.envs.kaggriculture import kaggriculture as kg

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import actions, constants, routing
from sim_strawberry_portfolio import BASELINE, run

_ORIGINAL_MARKET_ORDERS = routing._market_orders
_ORIGINAL_PICK_TASK = routing._pick_task
_ORIGINAL_CAN_PLANT = routing._can_plant

def _no_reserve_market_orders(metrics, farm, private, market_state, intent, day, hour):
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


def _no_w2a_pick_task(
    position, tasks, taken, can_feed, can_plant, can_build, deliver_target, tier_order, farm
):
    allowed = {
        "FEED": can_feed, "PLANT": can_plant, "BUILD": can_build,
        "DELIVER": deliver_target is not None,
    }
    for tier in tier_order:
        if not allowed.get(tier, True):
            continue
        if tier == "DELIVER":
            return tier, deliver_target
        candidates = tasks.get(tier, [])
        if tier == "BUILD":
            for xy in candidates:
                if xy not in taken:
                    return tier, xy
            continue
        best, best_distance = None, None
        for xy in candidates:
            if xy in taken:
                continue
            distance = routing._manhattan(tuple(position), xy)
            if best is None or distance < best_distance:
                best, best_distance = xy, distance
        if best is not None:
            return tier, best
    return None

def _no_w2b_can_plant(farm, private, day, hour, n_units, plantings_this_turn=0):
    if hour > routing._LAST_PLANTING_HOUR:
        return False
    growing_weight = sum(
        constants.CROP_WATERING_WEIGHTS.get(tile.get("crop"), 1.0)
        for row in farm["tiles"] for tile in row
        if routing._is_plant(tile)
    )
    if growing_weight >= n_units * routing._CROP_TILES_PER_UNIT:
        return False
    return any(
        n > 0 and not routing.planting_cutoff_passed(crop, day)
        for crop, n in private["seeds"].items()
    )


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

    print("\n=== WITHOUT hire-reserve/feed-reserve ===")
    routing._market_orders = _no_reserve_market_orders
    report("pass", measure(SEEDS, "pass"))
    report("mirror", measure(SEEDS, "mirror"))

    print("\n=== WITHOUT hire-reserve AND WITHOUT W2a (no urgency) ===")
    routing._pick_task = _no_w2a_pick_task
    report("pass", measure(SEEDS, "pass"))
    report("mirror", measure(SEEDS, "mirror"))
    routing._pick_task = _ORIGINAL_PICK_TASK

    print("\n=== WITHOUT hire-reserve AND WITHOUT W2b (no flow cap) ===")
    routing._can_plant = _no_w2b_can_plant
    report("pass", measure(SEEDS, "pass"))
    report("mirror", measure(SEEDS, "mirror"))
    routing._can_plant = _ORIGINAL_CAN_PLANT

    print("\n=== WITHOUT hire-reserve AND WITHOUT W2a AND WITHOUT W2b ===")
    routing._pick_task = _no_w2a_pick_task
    routing._can_plant = _no_w2b_can_plant
    report("pass", measure(SEEDS, "pass"))
    report("mirror", measure(SEEDS, "mirror"))
    routing._pick_task = _ORIGINAL_PICK_TASK
    routing._can_plant = _ORIGINAL_CAN_PLANT

    routing._market_orders = _ORIGINAL_MARKET_ORDERS
