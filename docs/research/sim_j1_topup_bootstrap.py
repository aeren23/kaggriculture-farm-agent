"""J-1c substrate: let `_wheat_topup_order` bootstrap a herd from zero.

**The defect this removes, found by `sim_j1_feed_supply_trace.py`.** The shipped
`_wheat_topup_order` opens with:

    herd = <animals on tiles> + <animals in shed>
    if herd == 0:
        return None

so the farm may not buy feed until it already owns an animal -- while
`feedable_herd_growth` will not approve buying an animal until feed exists. Grown wheat is
the only thing that breaks the cycle, which makes `portfolio._WHEAT_TILES` a hard
prerequisite of the entire animal engine rather than a crop allocation. Measured at
`_WHEAT_TILES = 0`: **zero top-up orders all season, herd exactly 0 on every seed, final
$12.2k against the shipped $47.1k.**

This module patches only that guard, as a module attribute (P4-4's standing rule), leaving
the sizing formula, the money fraction, the shed-room clamp and `_FEED_TOPUP_LAST_DAY`
exactly as shipped. When the herd is zero it sizes the order from the intent's own animal
target instead, so the first purchase has feed banked for it.

**NOT SHIPPED.** This exists so J-1's factorial can be re-run on a substrate where the
wheat axis is actually free to move -- the same two-substrate method P5-1/P5-2 used for the
feed-gate double-spend (`sim_priority5_gate_correction.py`).

    import sim_j1_topup_bootstrap as boot
    boot.apply()   /   boot.revert()
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from agent import actions, constants, market, routing  # noqa: E402

_ORIGINAL = routing._wheat_topup_order

# How many animals' worth of feed to bank before the herd exists at all. Matches
# `_FEED_TOPUP_LOOKAHEAD`'s role once the herd is nonzero, so the bootstrap case is not a
# separate policy -- it is the same policy evaluated at herd 0.
_BOOTSTRAP_ANIMALS = routing._FEED_TOPUP_LOOKAHEAD


def _wheat_topup_order_bootstrapping(metrics, farm, private, market_state, intent, day):
    """`_wheat_topup_order` with the `herd == 0` early return replaced by a bootstrap size."""
    if day > routing._FEED_TOPUP_LAST_DAY:
        return None
    shed = private["shed"]
    herd = sum(1 for row in farm["tiles"] for tile in row if routing._is_animal(tile))
    herd += sum(shed.get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
    total_target = intent.geese_target + intent.sheep_target + intent.cow_target
    if total_target <= 0:
        return None                      # the intent wants no animals; nothing to feed
    if herd == 0:
        # THE ONLY BEHAVIOURAL CHANGE: bank feed for the first animals instead of refusing.
        want = routing._FEED_DAYS_BUFFER * min(_BOOTSTRAP_ANIMALS, total_target) \
            + routing._FEED_TOPUP_MARGIN
    else:
        want = routing._FEED_DAYS_BUFFER * min(herd + routing._FEED_TOPUP_LOOKAHEAD, total_target) \
            + routing._FEED_TOPUP_MARGIN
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
    return guarded if guarded != ["PASS"] else None


def apply() -> None:
    routing._wheat_topup_order = _wheat_topup_order_bootstrapping


def revert() -> None:
    routing._wheat_topup_order = _ORIGINAL
