"""Bisects the ~$2,694 pass / ~$3,397 mirror gap found after disabling hire-reserve,
W2a, and W2b entirely (docs/research/sim_priority2_isolate_regression2.py) -- that
disabled state still falls short of `master`'s pristine numbers, so the gap must live
in the _land_orders/_animal_orders/_seed_orders/_wheat_topup_order budget-threading
refactor itself, not in whether any reserve is applied.

Swaps in each function's PRE-SESSION logic one at a time (unconstrained money, no
budget[0] pre-clamp, original _market_orders build order: land -> animals -> seeds ->
topup) on top of the fully-disabled baseline, to find which swap(s) close the gap.

    uv run python docs/research/sim_priority2_w2g_bisect.py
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


# --------------------------------------------------------------------------
# Pre-session (pristine, `master` @ 45056c6) logic, as pure functions of
# `farm["money"]` directly -- no budget[0] pre-clamp, no sequential deduction.
# --------------------------------------------------------------------------

def pristine_land_orders(farm, intent):
    unlocked = len(farm["unlocked_quadrants"])
    if unlocked >= intent.land_target:
        return []
    n_unlocked_extra = unlocked - 1
    if n_unlocked_extra >= len(constants.LAND_PRICES):
        return []
    if farm["money"] < constants.LAND_PRICES[n_unlocked_extra]:
        return []
    return [["BUY_LAND"]]


def pristine_animal_orders(metrics, farm, private, intent):
    orders = []
    shed = private["shed"]
    for animal, target in (
        ("GOOSE", intent.geese_target), ("SHEEP", intent.sheep_target), ("COW", intent.cow_target),
    ):
        if target <= 0:
            continue
        carried = sum(inv.get(animal, 0) for inv in private.get("inventories", []))
        held_or_placed = shed.get(animal, 0) + carried + sum(
            1 for row in farm["tiles"] for tile in row
            if routing._is_animal(tile) and tile.get("animal") == animal
        )
        wanted = routing.feedable_herd_growth(farm, shed, max(0, target - held_or_placed))
        if wanted <= 0:
            continue
        guarded = actions.guarded_buy_shed_item(
            metrics, "BUY_ANIMAL", animal, wanted, shed, constants.SHED_CAPACITY,
            farm["money"], constants.ANIMALS[animal]["cost"],
        )
        if guarded != ["PASS"]:
            orders.append(guarded)
    return orders


def pristine_seed_orders(metrics, farm, private, intent, day):
    orders = []
    for crop, target in intent.crop_targets.items():
        if routing.planting_cutoff_passed(crop, day):
            continue
        have = routing._planted_tile_count(farm, crop) + private["seeds"].get(crop, 0)
        if have >= target:
            continue
        guarded = actions.guarded_buy_seed(metrics, crop, target - have, farm["money"])
        if guarded != ["PASS"]:
            orders.append(guarded)
    return orders


def pristine_wheat_topup_order(metrics, farm, private, market_state, intent, day):
    if day > routing._FEED_TOPUP_LAST_DAY:
        return None
    total_target = intent.geese_target + intent.sheep_target + intent.cow_target
    if total_target <= 0:
        return None
    shed = private["shed"]
    herd = sum(1 for row in farm["tiles"] for tile in row if routing._is_animal(tile))
    want = routing._FEED_DAYS_BUFFER * min(herd + routing._FEED_TOPUP_LOOKAHEAD, total_target) + routing._FEED_TOPUP_MARGIN
    need = want - shed.get("WHEAT", 0)
    if need <= 0:
        return None
    unit_price = market.price("WHEAT", market_state["inventory"]["WHEAT"] - 1)
    room = constants.SHED_CAPACITY - sum(shed.values())
    budget_units = int(farm["money"] * routing._FEED_TOPUP_MONEY_FRACTION) // max(1, unit_price)
    quantity = min(need, room, budget_units)
    if quantity <= 0:
        return None
    guarded = actions.guarded_buy_shed_item(
        metrics, "BUY_PRODUCT", "WHEAT", quantity, shed, constants.SHED_CAPACITY,
        farm["money"], unit_price,
    )
    return None if guarded == ["PASS"] else guarded


# --------------------------------------------------------------------------
# _market_orders variants -- pristine build order (land -> animals -> seeds ->
# topup), swapping exactly one function to pristine logic per variant.
# --------------------------------------------------------------------------

def make_market_orders(use_pristine: set[str]):
    def _market_orders(metrics, farm, private, market_state, intent, day, hour):
        orders = routing._hire_orders(farm, hour, intent.hire_hands, reserve_for_feed=0.0)
        if hour == 1:
            budget = [farm["money"]]

            if "land" in use_pristine:
                orders += pristine_land_orders(farm, intent)
            else:
                orders += routing._land_orders(budget, farm, intent)

            if "animal" in use_pristine:
                orders += pristine_animal_orders(metrics, farm, private, intent)
            else:
                orders += routing._animal_orders(metrics, budget, farm, private, intent)

            if "seed" in use_pristine:
                orders += pristine_seed_orders(metrics, farm, private, intent, day)
            else:
                orders += routing._seed_orders(metrics, budget, farm, private, intent, day)

            if "topup" in use_pristine:
                topup = pristine_wheat_topup_order(metrics, farm, private, market_state, intent, day)
            else:
                topup = routing._wheat_topup_order(metrics, farm, private, market_state, intent, day)
            if topup is not None:
                orders.append(topup)

        herd_size = sum(1 for row in farm["tiles"] for tile in row if routing._is_animal(tile))
        placed_or_held = herd_size + sum(private["shed"].get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
        wants_more = placed_or_held < intent.geese_target + intent.sheep_target + intent.cow_target
        orders += routing._sell_orders(metrics, market_state, private["shed"], intent, herd_size, wants_more)
        return actions.truncate_market_orders(metrics, orders, constants.MAX_MARKET_ORDERS_PER_TURN)
    return _market_orders


def measure(seeds, arm):
    opp = BASELINE if arm == "mirror" else None
    return [run(s, BASELINE, opp) for s in seeds]


def report(name, rows):
    money = [r["money"] for r in rows]
    print(f"{name}: mean=${statistics.mean(money):.0f} sd=${statistics.pstdev(money):.0f} "
          f"plost={sum(r['plants_lost'] for r in rows)} alost={sum(r['animals_lost'] for r in rows)}")


if __name__ == "__main__":
    _ORIGINAL = routing._market_orders

    variants = [
        ("baseline: none pristine (all current, unconstrained budget)", set()),
        ("land pristine only", {"land"}),
        ("animal pristine only", {"animal"}),
        ("seed pristine only", {"seed"}),
        ("topup pristine only", {"topup"}),
        ("ALL FOUR pristine (= should match master exactly)", {"land", "animal", "seed", "topup"}),
    ]

    for name, which in variants:
        routing._market_orders = make_market_orders(which)
        print(f"\n=== {name} ===")
        report("pass", measure(SEEDS, "pass"))
        report("mirror", measure(SEEDS, "mirror"))

    routing._market_orders = _ORIGINAL
