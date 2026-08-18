"""Separates the two independent changes `_market_orders` accumulated against `master`,
which the earlier bisection (`sim_priority2_w2g_bisect.py`) confounded:

  A. ORDERING. `master` queues  HIRE -> land -> animals -> seeds -> topup -> sells.
     The current tree queues    HIRE -> topup -> land -> animals -> seeds -> sells.
     This matters because the ENGINE spends money order-by-order in queue order
     (`kaggriculture.py::_process_market`: `for i in range(max_len)`, and
     `_commit_unit` decrements `farm["money"]` per unit, partial fills allowed).
     So whichever order is queued first has first claim on the day's cash.
     `_market_orders`' own docstring still describes `master`'s ordering in both
     trees -- the move was never documented, which is itself evidence it was
     incidental rather than a measured decision.

  B. BUDGET THREADING. `master`'s _land/_animal/_seed_orders each check
     affordability against `farm["money"]` INDEPENDENTLY (deliberately
     over-requesting and letting the engine arbitrate). The current tree threads a
     single shared `budget[0]` that `reserve` (tomorrow's hire payroll) and the
     topup's `actual_cost` are both pre-subtracted from.

Both are applied on top of the 2026-08-19 `_wheat_topup_order` fixes (check-order +
maintenance-past-cutoff), which are correct in isolation but were measured to regress
the assembled system -- the open question this script answers is WHICH of A or B the
regression actually rides on.

    uv run python docs/research/sim_priority2_w2g_ordering_ablation.py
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
# The 2026-08-19 fixed topup: `total_target` checked before `herd` (so feed is
# pre-staged before the first animal), and past `_FEED_TOPUP_LAST_DAY` the sizing
# drops to maintenance-only (herd, no lookahead) instead of suppressing outright.
# --------------------------------------------------------------------------

def fixed_topup(metrics, farm, private, market_state, intent, day, hire_reserve=0.0):
    total_target = intent.geese_target + intent.sheep_target + intent.cow_target
    if total_target <= 0:
        return None
    shed = private["shed"]
    herd = sum(1 for row in farm["tiles"] for tile in row if routing._is_animal(tile))
    herd += sum(shed.get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
    if day <= routing._FEED_TOPUP_LAST_DAY:
        target_herd = min(herd + routing._FEED_TOPUP_LOOKAHEAD, total_target)
    else:
        target_herd = herd
    want = routing._FEED_DAYS_BUFFER * target_herd + routing._FEED_TOPUP_MARGIN
    need = want - shed.get("WHEAT", 0)
    if need <= 0:
        return None
    unit_price = market.price("WHEAT", market_state["inventory"]["WHEAT"] - 1)
    room = constants.SHED_CAPACITY - sum(shed.values())
    available = max(0.0, farm["money"] - hire_reserve)
    budget_units = int(available * routing._FEED_TOPUP_MONEY_FRACTION) // max(1, unit_price)
    quantity = min(need, room, budget_units)
    if quantity <= 0:
        return None
    guarded = actions.guarded_buy_shed_item(
        metrics, "BUY_PRODUCT", "WHEAT", quantity, shed, constants.SHED_CAPACITY,
        farm["money"], unit_price,
    )
    return None if guarded == ["PASS"] else guarded


# --------------------------------------------------------------------------
# `master`-style INDEPENDENT affordability checks (no shared budget pool).
# --------------------------------------------------------------------------

def indep_land_orders(farm, intent):
    unlocked = len(farm["unlocked_quadrants"])
    if unlocked >= intent.land_target:
        return []
    n_extra = unlocked - 1
    if n_extra >= len(constants.LAND_PRICES):
        return []
    if farm["money"] < constants.LAND_PRICES[n_extra]:
        return []
    return [["BUY_LAND"]]


def indep_animal_orders(metrics, farm, private, intent):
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


def indep_seed_orders(metrics, farm, private, intent, day):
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


# --------------------------------------------------------------------------
# Variant builder: topup position x budget mode, hire-reserve gate always as
# shipped (measured inert on baseline by sim_priority2_w2g_reserve_probe.py).
# --------------------------------------------------------------------------

def make_market_orders(topup_position: str, budget_mode: str, topup_fn=fixed_topup):
    def _market_orders(metrics, farm, private, market_state, intent, day, hour):
        feed_reserve = 0.0
        if hour == 0:
            herd = sum(1 for row in farm["tiles"] for t in row if routing._is_animal(t))
            herd += sum(private["shed"].get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
            if herd > 0 and private["shed"].get("WHEAT", 0) < herd * constants.FEED_CRITICAL_DAYS_BUFFER:
                mock = topup_fn(metrics, farm, private, market_state, intent, day)
                if mock is not None:
                    qty = int(mock[2]) if len(mock) > 2 else 0
                    feed_reserve = market.cumulative_buy_cost(
                        "WHEAT", qty, market_state["inventory"]["WHEAT"] - 1)

        orders = routing._hire_orders(farm, hour, intent.hire_hands, reserve_for_feed=feed_reserve)
        if hour == 1:
            current_hands = len(farm["hands"])
            reserve = (routing._cost_to_hire(intent.hire_hands)
                       if max(0, intent.hire_hands - current_hands) > 0 else 0.0)

            topup = topup_fn(metrics, farm, private, market_state, intent, day, hire_reserve=reserve)
            topup_cost = 0.0
            if topup is not None:
                qty = int(topup[2]) if len(topup) > 2 else 0
                topup_cost = market.cumulative_buy_cost(
                    "WHEAT", qty, market_state["inventory"]["WHEAT"] - 1)

            if topup_position == "first" and topup is not None:
                orders.append(topup)

            if budget_mode == "shared":
                # Only pre-subtract the topup when it actually precedes growth in
                # the queue -- a topup queued LAST cannot take money before them.
                spent_ahead = topup_cost if topup_position == "first" else 0.0
                budget = [max(0.0, farm["money"] - reserve - spent_ahead)]
                orders += routing._land_orders(budget, farm, intent)
                orders += routing._animal_orders(metrics, budget, farm, private, intent)
                orders += routing._seed_orders(metrics, budget, farm, private, intent, day)
            else:
                orders += indep_land_orders(farm, intent)
                orders += indep_animal_orders(metrics, farm, private, intent)
                orders += indep_seed_orders(metrics, farm, private, intent, day)

            if topup_position == "last" and topup is not None:
                orders.append(topup)

        herd = sum(1 for row in farm["tiles"] for t in row if routing._is_animal(t))
        placed = herd + sum(private["shed"].get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
        wants_more = placed < intent.geese_target + intent.sheep_target + intent.cow_target
        orders += routing._sell_orders(metrics, market_state, private["shed"], intent, herd, wants_more)
        return actions.truncate_market_orders(metrics, orders, constants.MAX_MARKET_ORDERS_PER_TURN)
    return _market_orders


def measure(arm):
    opp = BASELINE if arm == "mirror" else None
    return [run(s, BASELINE, opp) for s in SEEDS]


def report(name, rows):
    money = [r["money"] for r in rows]
    line = (f"  {name:8s} mean=${statistics.mean(money):>7.0f} sd=${statistics.pstdev(money):>6.0f} "
            f"plost={sum(r['plants_lost'] for r in rows)} alost={sum(r['animals_lost'] for r in rows)}")
    print(line, flush=True)


if __name__ == "__main__":
    _ORIGINAL = routing._market_orders

    print("TARGET (master 45056c6):  pass $70,915   mirror $49,212   0/0")
    print("REF   (current committed): pass $68,221   mirror $45,815  (hire-reserve gate active)\n")

    variants = [
        ("V0 current committed code, verbatim", None),
        ("V1 fixed topup | topup FIRST | shared budget", ("first", "shared")),
        ("V2 fixed topup | topup LAST  | shared budget", ("last", "shared")),
        ("V3 fixed topup | topup LAST  | independent money", ("last", "independent")),
        ("V4 fixed topup | topup FIRST | independent money", ("first", "independent")),
    ]

    for name, cfg in variants:
        routing._market_orders = _ORIGINAL if cfg is None else make_market_orders(*cfg)
        print(f"=== {name} ===", flush=True)
        report("pass", measure("pass"))
        report("mirror", measure("mirror"))
        print(flush=True)

    routing._market_orders = _ORIGINAL
