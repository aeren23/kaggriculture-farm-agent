"""Every hand-transcribed value in `agent/constants.py`, checked against the engine.

This is the permanent regression guard for F2 (Phase 2 review). It exists
because `agent/constants.py` is transcribed by hand from
`kaggle_environments/envs/kaggriculture/kaggriculture.py`, and a wrong value
there propagates silently into every later phase's economics.

**Every assertion imports the engine's own object and compares to it** -- no
expected values are copy-pasted into this file, because a copy-pasted
expectation would reproduce a transcription error rather than catch it. The
one exception is the runtime-configuration block, whose defaults live in
`kaggriculture.json`'s schema rather than as module constants; that test
reads the JSON spec directly for the same reason.

Run with `uv run pytest tests/test_constants.py -v` from the repository root.
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from kaggle_environments.envs.kaggriculture import kaggriculture as engine

from agent import constants


# --- Crop / animal / product tables --------------------------------------

def test_crops_match_engine_exactly():
    assert constants.CROPS == engine.CROPS


@pytest.mark.parametrize("crop", ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON"])
@pytest.mark.parametrize("field", ["seed", "first_yield_day", "max_yield_day", "interval", "max_yield", "ongoing"])
def test_each_crop_field_matches_engine(crop, field):
    """Per-field parametrization so a failure names the exact crop and field,
    rather than dumping two whole dicts."""
    assert constants.CROPS[crop][field] == engine.CROPS[crop][field]


def test_crops_has_no_extra_or_missing_entries():
    assert set(constants.CROPS) == set(engine.CROPS)


def test_animals_match_engine_exactly():
    assert constants.ANIMALS == engine.ANIMALS


@pytest.mark.parametrize("animal", ["GOOSE", "COW", "SHEEP"])
@pytest.mark.parametrize("field", ["cost", "structure", "first_yield_day", "interval", "max_held", "product"])
def test_each_animal_field_matches_engine(animal, field):
    assert constants.ANIMALS[animal][field] == engine.ANIMALS[animal][field]


def test_animals_has_no_extra_or_missing_entries():
    assert set(constants.ANIMALS) == set(engine.ANIMALS)


def test_products_match_engine_exactly_including_order():
    # Order matters: PRODUCTS drives TOWN_CENTER_PRODUCTS and market iteration.
    assert constants.PRODUCTS == engine.PRODUCTS


# --- Market ---------------------------------------------------------------

def test_market_params_match_engine_exactly():
    assert constants.MARKET_PARAMS == engine.MARKET_PARAMS


@pytest.mark.parametrize("item", engine.PRODUCTS)
@pytest.mark.parametrize(
    "field", ["base", "I0", "T", "below_func", "below_target", "above_func", "above_target"]
)
def test_each_market_param_field_matches_engine(item, field):
    assert constants.MARKET_PARAMS[item][field] == engine.MARKET_PARAMS[item][field]


def test_market_i0_and_price_floor_match_engine():
    assert constants.MARKET_I0 == engine.MARKET_I0
    assert constants.PRICE_FLOOR == engine.PRICE_FLOOR


def test_hinge_gain_matches_engine():
    """Engine 1.32.7's `hinge` scarcity curve (CARROT/TOMATO/EGG) -- see
    docs/architecture/engine-version-migration-1.32.6-to-1.32.7.md."""
    assert constants.HINGE_GAIN == engine.HINGE_GAIN


# --- Town ------------------------------------------------------------------

def test_shops_match_engine_exactly():
    assert constants.SHOPS == engine.SHOPS


@pytest.mark.parametrize("shop", list(engine.SHOPS))
def test_each_shop_demand_list_matches_engine(shop):
    assert constants.SHOPS[shop] == engine.SHOPS[shop]


def test_single_product_shops_are_the_ones_the_docs_call_2x():
    """The 2x multiplier isn't a stored constant -- `_town_consume` derives it as
    `2 if len(products) == 1 else 1`. This pins which shops that actually
    selects, so a change to a demand list that silently gains or loses a 2x
    is caught here rather than only showing up as a demand-model drift."""
    single_product_shops = {name for name, products in engine.SHOPS.items() if len(products) == 1}
    assert {name for name, products in constants.SHOPS.items() if len(products) == 1} == single_product_shops


def test_town_center_products_match_engine_exactly():
    assert constants.TOWN_CENTER_PRODUCTS == engine.TOWN_CENTER_PRODUCTS


def test_town_center_products_excludes_fertilizer():
    # agent-design.md section 1.6a leans on this: nothing ever drains FERTILIZER
    # market inventory, which is what makes it a permanent-glut bounded prize.
    assert "FERTILIZER" not in constants.TOWN_CENTER_PRODUCTS


def test_max_shop_instances_matches_engine_exactly():
    """1.32.6 replaced TOWN_CENTER_DEMAND_SCHEDULE with MAX_SHOP_INSTANCES.
    Shops are now drawn with replacement up to this cap."""
    assert constants.MAX_SHOP_INSTANCES == engine.MAX_SHOP_INSTANCES


def test_town_center_drains_flat_one():
    """1.32.6 deleted the escalating schedule; the town centre now drains
    a flat 1 per product per interval.  Verify that `town_consumption`
    (our mirror of `_town_consume`) returns 1 for a town-centre-only
    product at an interval step, regardless of the day."""
    from agent import market
    for day in (0, 9, 10, 19, 20, 29):
        assert market.town_consumption(
            "MELON", [], step=0, day=day,
            center_sell_interval=1,
        ) == 1, f"day {day}: expected flat 1"


# --- Land and hiring --------------------------------------------------------

def test_land_prices_match_engine_exactly_including_order():
    assert constants.LAND_PRICES == engine.LAND_PRICES


def test_land_order_matches_engine_exactly():
    # Order determines WHICH quadrant each successive BUY_LAND unlocks.
    assert constants.LAND_ORDER == engine.LAND_ORDER


def test_farm_hand_cost_mult_matches_engine():
    assert constants.FARM_HAND_COST_MULT == engine.FARM_HAND_COST_MULT


def test_hire_cost_sequence_matches_engine_fib():
    """agent-design.md section 2.4's hiring table is built on this sequence.
    Compare against the engine's own `_hire_cost`, not a copy-pasted list."""
    engine_costs = [engine._hire_cost(n) for n in range(15)]
    assert engine_costs == [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610]

    cumulative_at_10 = sum(engine._hire_cost(n) for n in range(10))
    assert cumulative_at_10 == 143, "agent-design.md section 2.4 quotes $143/day for 10 hands"


# --- Runtime configuration defaults -----------------------------------------
# These are not module constants in the engine -- they're schema defaults in
# kaggriculture.json, read via `get(cfg, "<name>", <inline default>)`. Read the
# spec file directly rather than re-asserting literals.

def _engine_config_defaults() -> dict:
    spec_path = Path(engine.__file__).parent / "kaggriculture.json"
    with spec_path.open(encoding="utf-8") as handle:
        spec = json.load(handle)
    return {
        name: field["default"]
        for name, field in spec["configuration"].items()
        if isinstance(field, dict) and "default" in field
    }


@pytest.mark.parametrize(
    "constant_name,config_key",
    [
        ("SHED_CAPACITY", "shedCapacity"),
        ("MAX_MARKET_ORDERS_PER_TURN", "maxMarketOrdersPerTurn"),
        ("TURNS_PER_DAY", "turnsPerDay"),
        ("BOARD_SIZE", "boardSize"),
        ("STARTING_MONEY", "startingMoney"),
        ("WEED_SPAWN_CHANCE", "weedSpawnChance"),
        ("TOWN_SHOP_UNLOCK_INTERVAL", "townShopUnlockInterval"),
        ("TOWN_SHOP_SELL_INTERVAL", "townShopSellInterval"),
        ("TOWN_CENTER_SELL_INTERVAL", "townCenterSellInterval"),
    ],
)
def test_runtime_config_default_matches_engine_spec(constant_name, config_key):
    defaults = _engine_config_defaults()
    assert config_key in defaults, f"{config_key} is no longer a schema default -- constants.py may be stale"
    assert getattr(constants, constant_name) == defaults[config_key]


def test_farm_hand_cost_mult_also_matches_the_config_default():
    """FARM_HAND_COST_MULT exists both as a module constant and a config default;
    both must agree, or the hiring economics differ between them."""
    assert constants.FARM_HAND_COST_MULT == _engine_config_defaults()["farmHandCostMult"]


# --- Project policy thresholds (not engine mirrors) --------------------------
#
# These cannot be checked against engine source -- they are decisions this project
# made. They are verified two ways instead: the shipped value is pinned here (so a
# change has to be deliberate and has to restate its evidence), and each is asserted
# to have exactly ONE definition, since duplicating them across `portfolio.py` and
# `routing.py` is what CLAUDE.md rule 4 exists to prevent and is what Phase 4's
# housekeeping pass had to undo.

def test_policy_thresholds_hold_their_measured_values():
    """Pins the shipped values. Changing one should require changing this test, which
    is the prompt to restate the rule 7 evidence at the constant's definition."""
    assert constants.LIQUIDATION_DAY == 25            # section 2.5
    assert constants.LIQUIDATION_PRICE_FLOOR == 1     # unsold inventory scores zero
    assert constants.STEADY_STATE_DAY == 15           # section 6.5
    assert constants.LAND_TARGET_QUADRANTS == 2       # section 2.4b, measured
    assert constants.SELL_PRICE_FLOORS == {
        "MELON": 120, "WOOL": 100, "FERTILIZER": 40, "MILK": 80,
    }
    assert constants.COW_TARGET == 16                 # section 1.6, corrected 2026-08-11
    assert constants.ANIMAL_FETCHERS == 2             # priority 1 experiment default
    assert constants.CROP_WATERING_WEIGHTS == {
        "WHEAT": 1.0, "CARROT": 1.0, "TOMATO": 0.5, "STRAWBERRY": 0.5, "MELON": 1.0
    } # W2b weighting
    assert constants.WATER_FLOW_CAP_PER_UNIT == 1.5   # W2b same-day water-flow cap
    assert constants.FEED_CRITICAL_DAYS_BUFFER == 2   # W1 feed-reserve throttle
    assert constants.LAND_DEFER_DAY == 7              # W2d opening cash-crater fix


def test_policy_thresholds_are_floored_products_only():
    """WHEAT and EGG must never gain a floor: `above_func: log` makes their glut curves
    near-flat, so holding them back protects nothing and just risks an unsold shed."""
    for item in constants.SELL_PRICE_FLOORS:
        assert item in constants.PRODUCTS, f"{item} is not a tradeable product"
    assert "WHEAT" not in constants.SELL_PRICE_FLOORS
    assert "EGG" not in constants.SELL_PRICE_FLOORS


def test_policy_thresholds_are_defined_once_not_duplicated_per_module():
    """CLAUDE.md rule 4. Before Phase 4's housekeeping pass, `_LIQUIDATION_DAY`,
    `_LAND_TARGET_QUADRANTS` and the sell-floor dict were each written out twice --
    once in `portfolio.py` and once in `routing.py` -- so Layer A's copy could drift
    from the one `routing.default_intent` reads. This fails if a literal copy comes
    back, while still allowing a module-local alias that reads from `constants`.
    """
    import ast

    agent_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent")
    banned_literals = {25, 15, 2, 120, 100, 40, 80}
    aliased_names = {
        "_LIQUIDATION_DAY", "_LIQUIDATION_FLOOR", "_STEADY_STATE_DAY",
        "_LAND_TARGET_QUADRANTS", "_SELL_FLOOR",
    }
    for module in ("portfolio.py", "routing.py"):
        path = os.path.join(agent_dir, module)
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=module)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign):
                continue
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if not any(name in aliased_names for name in names):
                continue
            assert not (isinstance(node.value, ast.Constant)
                        and node.value.value in banned_literals), (
                f"{module}: {names} is a literal again -- read it from agent.constants"
            )
            assert not isinstance(node.value, ast.Dict), (
                f"{module}: {names} is an inline dict again -- "
                f"read it from agent.constants.SELL_PRICE_FLOORS"
            )


# --- Guard against silent drift ---------------------------------------------

def test_no_constants_module_value_is_unverified():
    """Fails if `agent/constants.py` grows a new public value that no test above
    covers -- the whole point of F2 was that unverified constants accumulate
    silently. Add the new value to the right list *and* give it a real assertion.

    Two lists, because the two kinds are verified differently: engine mirrors are
    diffed against engine source, project policy values are pinned by
    `test_policy_thresholds_hold_their_measured_values`.
    """
    verified_against_engine = {
        "CROPS", "ANIMALS", "PRODUCTS", "MARKET_I0", "PRICE_FLOOR", "MARKET_PARAMS",
        "HINGE_GAIN",
        "SHOPS", "TOWN_CENTER_PRODUCTS", "MAX_SHOP_INSTANCES",
        "LAND_ORDER", "LAND_PRICES", "FARM_HAND_COST_MULT",
        "SHED_CAPACITY", "MAX_MARKET_ORDERS_PER_TURN", "TURNS_PER_DAY", "BOARD_SIZE",
        "STARTING_MONEY", "WEED_SPAWN_CHANCE", "TOWN_SHOP_UNLOCK_INTERVAL",
        "TOWN_SHOP_SELL_INTERVAL", "TOWN_CENTER_SELL_INTERVAL",
    }
    project_policy = {
        "LIQUIDATION_DAY", "LIQUIDATION_PRICE_FLOOR", "STEADY_STATE_DAY",
        "SELL_PRICE_FLOORS", "LAND_TARGET_QUADRANTS", "COW_TARGET",
        "ANIMAL_FETCHERS", "CROP_WATERING_WEIGHTS",
        "WATER_FLOW_CAP_PER_UNIT", "FEED_CRITICAL_DAYS_BUFFER", "LAND_DEFER_DAY",
    }
    verified = verified_against_engine | project_policy
    public = {
        name for name in vars(constants)
        if not name.startswith("_") and name.isupper()
    }
    assert public == verified, (
        f"unverified constants: {public - verified}; "
        f"stale entries in this test's list: {verified - public}"
    )
