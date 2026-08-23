"""Price function replica, sell sizing, and opponent volume reconstruction.

`price()` mirrors the engine's `market_price()` in
`kaggle_environments/envs/kaggriculture/kaggriculture.py` exactly (same
formula, same floating-point operation order) -- Phase 2's done-item
requires bit-for-bit agreement with the engine, verified in
`tests/test_market.py`, not eyeballed.
"""

from __future__ import annotations

import math

from agent import constants

_MAX_SELL_LOOP_ITERATIONS = 100_000  # safety cap, mirrors the engine's own escape hatch


def _shape(func: str, x: float, t: float | None = None) -> float:
    """Reproduces kaggriculture.py's `_shape` exactly.

    `t` is only consulted by `hinge` (engine 1.32.7): the curve is linear in `x/t` up
    to the scale `t`, then a quadratic term takes over past it, so price stays calm
    right up until the resource is genuinely scarce and then runs away.
    """
    x = max(0.0, x)
    if func == "linear":
        return x
    if func == "sq":
        return x * x
    if func == "sqrt":
        return math.sqrt(x)
    if func == "log":
        return math.log(1.0 + x)
    if func == "log10":
        return math.log10(1.0 + x)
    if func == "hinge":
        if not t or t <= 0:
            return x
        u = x / t
        return u + constants.HINGE_GAIN * max(0.0, u - 1.0) ** 2
    return x


def price(item: str, inventory: float, params: dict | None = None) -> int:
    """Reproduces kaggriculture.py's `market_price()` exactly. Floored at `PRICE_FLOOR`."""
    p = (params or constants.MARKET_PARAMS)[item]
    base, i0, t = p["base"], p["I0"], p["T"]
    if inventory < i0:
        f = p["below_func"]
        amp = p["below_target"] * base / _shape(f, t, t)
        computed = base + amp * _shape(f, i0 - inventory, t)
    else:
        f = p["above_func"]
        amp = p["above_target"] * base / _shape(f, t, t)
        computed = base - amp * _shape(f, inventory - i0, t)
    return max(constants.PRICE_FLOOR, round(computed))


def cumulative_sell_revenue(
    item: str,
    units: int,
    starting_inventory: float | None = None,
    params: dict | None = None,
) -> int:
    """Revenue from selling `units` of `item` one at a time into the market.

    Defaults to starting from an untouched market (`I0`). Mirrors the
    engine's per-unit price update: a sale at the $1 floor does not add to
    market inventory (`agent-design.md` section 1.3).
    """
    p = params or constants.MARKET_PARAMS
    inventory = starting_inventory if starting_inventory is not None else p[item]["I0"]
    total = 0
    for _ in range(units):
        unit_price = price(item, inventory, params)
        total += unit_price
        if unit_price > constants.PRICE_FLOOR:
            inventory += 1
    return total


def cumulative_buy_cost(
    item: str,
    units: int,
    starting_inventory: float,
    params: dict | None = None,
) -> int:
    """Cost of buying `units` of `item` one at a time from the market.
    
    Mirrors the engine's per-unit price update: inventory drops by 1
    after each unit purchased.
    """
    inventory = starting_inventory
    total = 0
    for _ in range(units):
        unit_price = price(item, inventory, params)
        total += unit_price
        inventory -= 1
    return total


def max_buyable_units(
    item: str,
    budget: float,
    starting_inventory: float,
    params: dict | None = None,
) -> int:
    """How many units can be bought before exceeding `budget`."""
    inventory = starting_inventory
    spent = 0.0
    count = 0
    for _ in range(_MAX_SELL_LOOP_ITERATIONS):
        unit_price = price(item, inventory, params)
        if spent + unit_price > budget:
            break
        spent += unit_price
        inventory -= 1
        count += 1
    return count


def max_units_above_price(
    item: str,
    starting_inventory: float,
    min_price: int,
    params: dict | None = None,
) -> int:
    """How many units of `item` can be sold from `starting_inventory` before the next
    unit's price would drop below `min_price` -- for sizing a sell batch that avoids
    crashing through a floor (`agent-design.md` section 1.3's melon/wool sizing logic).
    """
    inventory = starting_inventory
    count = 0
    for _ in range(_MAX_SELL_LOOP_ITERATIONS):
        unit_price = price(item, inventory, params)
        if unit_price < min_price:
            break
        count += 1
        if unit_price <= constants.PRICE_FLOOR:
            break  # floored; further sells don't move inventory or price
        inventory += 1
    return count


def town_consumption(
    item: str,
    unlocked_shops: list[str],
    step: int,
    day: int,
    shop_sell_interval: int = constants.TOWN_SHOP_SELL_INTERVAL,
    center_sell_interval: int = constants.TOWN_CENTER_SELL_INTERVAL,
) -> int:
    """Units of `item` the town consumes this step. Mirrors `_town_consume` exactly.

    Deterministic given public state -- this is what makes opponent volume
    reconstructible (`reconstruct_opponent_volume` below).
    """
    consumed = 0
    if step % shop_sell_interval == 0:
        for shop_name in unlocked_shops:
            products = constants.SHOPS[shop_name]
            if item in products:
                consumed += 2 if len(products) == 1 else 1
    if step % center_sell_interval == 0 and item in constants.TOWN_CENTER_PRODUCTS:
        consumed += 1  # 1.32.6: flat drain, no escalating schedule
    return consumed


def reconstruct_opponent_volume(
    item: str,
    inventory_before: float,
    inventory_after: float,
    consumed_by_town: int,
    our_sells: int,
    our_buys: int,
    params: dict | None = None,
) -> int | None:
    """Net (sells - buys) the opponent made in one turn, derived from public state alone.

    `opponent_net = delta_inventory - our_sells + our_buys + consumed_by_town`
    (`agent-design.md` section 2.3). Returns `None` when either inventory
    snapshot prices at the floor -- a floored sale does not add to market
    inventory, so the reconstruction is ambiguous for that turn (the
    documented limitation, not a bug: floored products fall back to zero
    assumed drift in the caller).
    """
    if price(item, inventory_before, params) <= constants.PRICE_FLOOR:
        return None
    if price(item, inventory_after, params) <= constants.PRICE_FLOOR:
        return None
    delta_inventory = inventory_after - inventory_before
    return int(delta_inventory - our_sells + our_buys + consumed_by_town)
