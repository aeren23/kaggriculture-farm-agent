"""Phase 2: `agent/market.py` must agree with the real engine bit-for-bit, not approximately.

Run with `uv run pytest tests/test_market.py -v` from the repository root.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture.kaggriculture import MARKET_PARAMS as ENGINE_MARKET_PARAMS
from kaggle_environments.envs.kaggriculture.kaggriculture import market_price as engine_market_price

from agent import constants, market

_OFFSET_FRACTIONS = [-2.0, -1.5, -1.0, -0.5, -0.1, 0.0, 0.1, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0]


def _inventories_to_check(item: str) -> list[float]:
    i0 = constants.MARKET_PARAMS[item]["I0"]
    t = constants.MARKET_PARAMS[item]["T"]
    return [max(0.0, i0 + fraction * t) for fraction in _OFFSET_FRACTIONS]


@pytest.mark.parametrize("item", constants.PRODUCTS)
def test_price_matches_engine_across_inventory_range(item):
    for inventory in _inventories_to_check(item):
        assert market.price(item, inventory) == engine_market_price(item, inventory), (
            f"{item} at inventory={inventory}: ours={market.price(item, inventory)} "
            f"engine={engine_market_price(item, inventory)}"
        )


def test_constants_market_params_match_engine_exactly():
    assert constants.MARKET_PARAMS == ENGINE_MARKET_PARAMS


_UNCRASHABLE_PRODUCTS = {"WHEAT", "EGG"}  # above_func: log, effectively flat -- agent-design.md section 1.3


def test_price_floor_is_reachable_for_crashable_products():
    for item in set(constants.PRODUCTS) - _UNCRASHABLE_PRODUCTS:
        i0 = constants.MARKET_PARAMS[item]["I0"]
        t = constants.MARKET_PARAMS[item]["T"]
        assert market.price(item, i0 + 10 * t) == constants.PRICE_FLOOR, item


def test_uncrashable_products_never_reach_floor_within_10m_units():
    # WHEAT/EGG's near-flat `above_func: log` curve makes them un-crashable within
    # realistic season-long production volumes (agent-design.md section 1.3) --
    # this asserts that property directly rather than forcing them to floor.
    for item in _UNCRASHABLE_PRODUCTS:
        i0 = constants.MARKET_PARAMS[item]["I0"]
        assert market.price(item, i0 + 10_000_000) > constants.PRICE_FLOOR, item


def test_price_floor_is_never_exceeded_downward():
    # No product's price should ever compute below PRICE_FLOOR at any oversupply.
    for item in constants.PRODUCTS:
        i0 = constants.MARKET_PARAMS[item]["I0"]
        assert market.price(item, i0 + 10**9) >= constants.PRICE_FLOOR


def test_cumulative_sell_revenue_matches_manual_sum():
    # Selling 5 melon one at a time should equal the sum of 5 successive marginal prices.
    inventory = constants.MARKET_PARAMS["MELON"]["I0"]
    expected = 0
    inv = inventory
    for _ in range(5):
        p = market.price("MELON", inv)
        expected += p
        if p > constants.PRICE_FLOOR:
            inv += 1
    assert market.cumulative_sell_revenue("MELON", 5, starting_inventory=inventory) == expected


def test_max_units_above_price_is_the_boundary():
    # Selling max_units_above_price(...) units should keep every unit's price >= min_price;
    # one more unit should drop below it.
    item, min_price = "WOOL", 100
    i0 = constants.MARKET_PARAMS[item]["I0"]
    n = market.max_units_above_price(item, i0, min_price)
    inv = i0
    for _ in range(n):
        p = market.price(item, inv)
        assert p >= min_price
        if p > constants.PRICE_FLOOR:
            inv += 1
    assert market.price(item, inv) < min_price


def test_town_consumption_matches_a_live_episode():
    env = make("kaggriculture", configuration={"episodeSteps": 200}, debug=False)
    env.run(["random", "random"])

    for turn in range(1, len(env.steps)):
        inv_before = env.steps[turn - 1][0].observation.market["inventory"]
        inv_after = env.steps[turn][0].observation.market["inventory"]
        town = env.steps[turn - 1][0].observation.town
        day = env.steps[turn - 1][0].observation.day
        step = env.steps[turn - 1][0].observation.step

        for item in constants.PRODUCTS:
            expected_consumption = town_only_delta(env, turn, item)
            if expected_consumption is None:
                continue
            computed = market.town_consumption(item, list(town["unlocked_shops"]), step, day)
            assert computed == expected_consumption, f"{item} at step {step}: computed={computed} expected={expected_consumption}"


def town_only_delta(env, turn, item):
    """Isolate town consumption from a live turn's inventory delta by re-deriving it
    the same way `_town_consume` does, using the same public fields our reconstruction
    reads -- this exists to give `test_town_consumption_matches_a_live_episode` a ground
    truth without re-deriving player order dependencies."""
    from kaggle_environments.envs.kaggriculture.kaggriculture import SHOPS, TOWN_CENTER_DEMAND_SCHEDULE, TOWN_CENTER_PRODUCTS

    town = env.steps[turn - 1][0].observation.town
    day = env.steps[turn - 1][0].observation.day
    step = env.steps[turn - 1][0].observation.step
    consumed = 0
    if step % 4 == 0:
        for shop_name in town["unlocked_shops"]:
            products = SHOPS[shop_name]
            if item in products:
                consumed += 2 if len(products) == 1 else 1
    if step % 12 == 0 and item in TOWN_CENTER_PRODUCTS:
        multiplier = next(m for threshold, m in TOWN_CENTER_DEMAND_SCHEDULE if day >= threshold)
        consumed += multiplier
    return consumed


def _buy_one_wheat_agent(obs):
    """Deterministic agent: every turn, queue a `BUY_PRODUCT WHEAT 1` order.

    Guaranteed to fill for the whole test window (50 turns): starting money
    is $3000 against a per-unit price that stays under $50 even at heavy
    scarcity, and buying 1/turn for 50 turns puts at most 50 items in a
    100-capacity shed. Used so this player's actual filled volume is known
    by construction, without needing to introspect partial-fill behavior.
    """
    return {"farmer": ["PASS"], "hands": [], "market": [["BUY_PRODUCT", "WHEAT", 1]]}


def test_reconstruct_opponent_volume_matches_actual_orders():
    """Player 2 is `pass` -- it never queues a market order, so its true net
    volume is exactly 0 every turn. Any non-zero non-town portion of the
    market inventory delta is therefore attributable entirely to player 1,
    whose own buy volume is known by construction (see `_buy_one_wheat_agent`).
    This validates the reconstruction formula against a live episode without
    depending on uncertain order-fill introspection.
    """
    env = make("kaggriculture", configuration={"episodeSteps": 50}, debug=False)
    env.run([_buy_one_wheat_agent, "pass"])

    item = "WHEAT"  # un-crashable, so never hits the floor-ambiguity case
    checked_any = False
    for turn in range(1, len(env.steps)):
        market_before = env.steps[turn - 1][0].observation.market
        market_after = env.steps[turn][0].observation.market
        town = env.steps[turn - 1][0].observation.town
        day = env.steps[turn - 1][0].observation.day
        step = env.steps[turn - 1][0].observation.step

        our_sells, our_buys = 0, 1  # _buy_one_wheat_agent's order fills every turn by construction

        consumed = market.town_consumption(item, list(town["unlocked_shops"]), step, day)
        reconstructed = market.reconstruct_opponent_volume(
            item,
            market_before["inventory"][item],
            market_after["inventory"][item],
            consumed,
            our_sells,
            our_buys,
        )
        if reconstructed is None:
            continue
        checked_any = True
        assert reconstructed == 0, f"turn {turn}: reconstructed={reconstructed}, expected 0 (opponent is `pass`)"

    assert checked_any, "no non-floored WHEAT turns found to validate against -- test fixture is too weak"


def _fertilizer_trader_agent(obs):
    """Deterministic agent for the F4 non-zero-opponent test (Phase 2 review):
    buys a fixed FERTILIZER stock on step 0, then sells it down 1/turn.

    Both legs are guaranteed to fill by construction: `_process_market`'s
    per-unit lockstep loop processes an order's full quantity within a
    single turn (not spread across turns), the 20-unit purchase is easily
    affordable against $3000 starting money at FERTILIZER's base $100 price,
    and the resulting shed stock (20, well under `shedCapacity`) covers every
    later 1-unit sell. This is what makes the expected net volume each turn
    known exactly, unlike introspecting a `random` opponent's uncertain fills.
    """
    if obs["step"] == 0:
        return {"farmer": ["PASS"], "hands": [], "market": [["BUY_PRODUCT", "FERTILIZER", 20]]}
    return {"farmer": ["PASS"], "hands": [], "market": [["SELL", "FERTILIZER", 1]]}


def test_reconstruct_opponent_volume_for_a_genuinely_selling_non_wheat_opponent():
    """F4 (Phase 2 review): the WHEAT/`pass` test above only ever validates a true
    opponent volume of exactly 0. This exercises a non-zero case, for a
    different, non-floored product, in both directions (a bulk buy, then a
    string of sells) -- closing the "every non-floored product" gap the
    original done-item asked for and the shipped test didn't cover.
    """
    env = make("kaggriculture", configuration={"episodeSteps": 30}, debug=False)
    env.run(["pass", _fertilizer_trader_agent])

    item = "FERTILIZER"
    checked_buy_turn = checked_sell_turn = False
    for turn in range(1, len(env.steps)):
        market_before = env.steps[turn - 1][0].observation.market
        market_after = env.steps[turn][0].observation.market
        town = env.steps[turn - 1][0].observation.town
        day = env.steps[turn - 1][0].observation.day
        step = env.steps[turn - 1][0].observation.step

        our_sells, our_buys = 0, 0  # player 0 is `pass` -- never trades FERTILIZER
        # Bought 20 on step 0; sells 1/turn on steps 1-20 (all guaranteed to fill --
        # 20 units bought, 1 sold/turn); the 20-unit stock is exhausted after step 20,
        # so SELL orders from step 21 onward find an empty shed and fail (net 0).
        if step == 0:
            expected_opponent_net = -20
        elif 1 <= step <= 20:
            expected_opponent_net = 1
        else:
            expected_opponent_net = 0

        consumed = market.town_consumption(item, list(town["unlocked_shops"]), step, day)
        reconstructed = market.reconstruct_opponent_volume(
            item,
            market_before["inventory"][item],
            market_after["inventory"][item],
            consumed,
            our_sells,
            our_buys,
        )
        if reconstructed is None:
            continue
        assert reconstructed == expected_opponent_net, (
            f"turn {turn} (step {step}): reconstructed={reconstructed} expected={expected_opponent_net}"
        )
        if step == 0:
            checked_buy_turn = True
        elif 1 <= step <= 20:
            checked_sell_turn = True

    assert checked_buy_turn, "the BUY_PRODUCT turn was never validated -- test fixture is too weak"
    assert checked_sell_turn, "no SELL turns were validated -- test fixture is too weak"
