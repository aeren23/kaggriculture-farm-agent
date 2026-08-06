"""Phase 2: every guard in agent-design.md section 2.2's table, passing and failing.

Run with `uv run pytest tests/test_actions.py -v` from the repository root.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import actions
from agent.telemetry import EpisodeMetrics

HERE = [3, 3]
ELSEWHERE = [5, 5]


def _metrics() -> EpisodeMetrics:
    return EpisodeMetrics(strategy_tag="test", opponent="test", player_index=0)


# --- PLANT ---------------------------------------------------------------

def test_plant_succeeds_on_empty_tile_with_seed_and_unit_present():
    m = _metrics()
    result = actions.guarded_plant(m, HERE, HERE, None, {"WHEAT": 1}, "WHEAT")
    assert result == ["PLANT", "WHEAT"]
    assert m.guard_trips == 0


def test_plant_rejects_non_empty_tile():
    m = _metrics()
    result = actions.guarded_plant(m, HERE, HERE, {"kind": "PLANT", "crop": "WHEAT"}, {"WHEAT": 1}, "WHEAT")
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_plant_rejects_weed_tile_even_though_not_none():
    """The exact gotcha agent-design.md section 2.2 names: a WEED tile is
    {"kind": "WEED"}, not None, and must not be read as plantable."""
    m = _metrics()
    result = actions.guarded_plant(m, HERE, HERE, {"kind": "WEED"}, {"WHEAT": 1}, "WHEAT")
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_plant_rejects_missing_seed():
    m = _metrics()
    result = actions.guarded_plant(m, HERE, HERE, None, {"WHEAT": 0}, "WHEAT")
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_plant_rejects_unit_not_on_tile():
    m = _metrics()
    result = actions.guarded_plant(m, ELSEWHERE, HERE, None, {"WHEAT": 1}, "WHEAT")
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- WATER -----------------------------------------------------------------

def test_water_succeeds_on_plant_tile():
    m = _metrics()
    result = actions.guarded_water(m, HERE, HERE, {"kind": "PLANT", "crop": "WHEAT"})
    assert result == ["WATER"]
    assert m.guard_trips == 0


def test_water_rejects_non_plant_tile():
    m = _metrics()
    result = actions.guarded_water(m, HERE, HERE, {"kind": "WEED"})
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_water_rejects_unit_not_on_tile():
    m = _metrics()
    result = actions.guarded_water(m, ELSEWHERE, HERE, {"kind": "PLANT", "crop": "WHEAT"})
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- HARVEST -----------------------------------------------------------------

def test_harvest_succeeds_on_ripe_plant():
    m = _metrics()
    result = actions.guarded_harvest(m, HERE, HERE, {"kind": "PLANT", "crop": "WHEAT", "yield_units": 3})
    assert result == ["HARVEST"]
    assert m.guard_trips == 0


def test_harvest_succeeds_on_ripe_animal():
    m = _metrics()
    result = actions.guarded_harvest(m, HERE, HERE, {"kind": "COOP", "animal": "GOOSE", "yield_units": 2})
    assert result == ["HARVEST"]
    assert m.guard_trips == 0


def test_harvest_rejects_zero_yield():
    m = _metrics()
    result = actions.guarded_harvest(m, HERE, HERE, {"kind": "PLANT", "crop": "WHEAT", "yield_units": 0})
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_harvest_rejects_unoccupied_structure():
    m = _metrics()
    result = actions.guarded_harvest(m, HERE, HERE, {"kind": "COOP", "animal": None, "yield_units": 0})
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- FERTILIZE -----------------------------------------------------------------

def test_fertilize_succeeds_with_inventory_and_plant_tile():
    m = _metrics()
    result = actions.guarded_fertilize(m, HERE, HERE, {"kind": "PLANT", "crop": "MELON"}, {"FERTILIZER": 1})
    assert result == ["FERTILIZE"]
    assert m.guard_trips == 0


def test_fertilize_rejects_missing_fertilizer_in_inventory():
    """Must read the acting unit's own inventory, not the shed."""
    m = _metrics()
    result = actions.guarded_fertilize(m, HERE, HERE, {"kind": "PLANT", "crop": "MELON"}, {})
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_fertilize_rejects_non_plant_tile():
    m = _metrics()
    result = actions.guarded_fertilize(m, HERE, HERE, {"kind": "COOP"}, {"FERTILIZER": 1})
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- FEED -----------------------------------------------------------------

def test_feed_succeeds_with_wheat_in_own_inventory():
    m = _metrics()
    result = actions.guarded_feed(m, HERE, HERE, {"kind": "COOP", "animal": "GOOSE"}, {"WHEAT": 1})
    assert result == ["FEED"]
    assert m.guard_trips == 0


def test_feed_rejects_wheat_in_shed_not_inventory():
    """agent-design.md section 2.2: FEED reads the acting unit's inventory only --
    shed wheat does not count, PICKUP first."""
    m = _metrics()
    result = actions.guarded_feed(m, HERE, HERE, {"kind": "COOP", "animal": "GOOSE"}, {})
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_feed_rejects_unoccupied_structure():
    m = _metrics()
    result = actions.guarded_feed(m, HERE, HERE, {"kind": "COOP", "animal": None}, {"WHEAT": 1})
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- PLACE (animal) -----------------------------------------------------------------

def test_place_animal_succeeds_on_unoccupied_matching_structure():
    m = _metrics()
    result = actions.guarded_place_animal(m, HERE, HERE, {"kind": "COOP", "animal": None}, "COOP", {"GOOSE": 1}, "GOOSE")
    assert result == ["PLACE", "GOOSE"]
    assert m.guard_trips == 0


def test_place_animal_rejects_occupied_structure():
    m = _metrics()
    tile = {"kind": "COOP", "animal": "GOOSE"}
    result = actions.guarded_place_animal(m, HERE, HERE, tile, "COOP", {"GOOSE": 1}, "GOOSE")
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_place_animal_rejects_missing_animal_in_inventory():
    m = _metrics()
    result = actions.guarded_place_animal(m, HERE, HERE, {"kind": "COOP", "animal": None}, "COOP", {}, "GOOSE")
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_place_animal_rejects_wrong_structure_kind():
    m = _metrics()
    result = actions.guarded_place_animal(m, HERE, HERE, {"kind": "PASTURE", "animal": None}, "COOP", {"GOOSE": 1}, "GOOSE")
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- BUILD_COOP / BUILD_PASTURE -----------------------------------------------------------------

def test_build_coop_succeeds_on_empty_tile():
    m = _metrics()
    result = actions.guarded_build_structure(m, HERE, HERE, None, "BUILD_COOP")
    assert result == ["BUILD_COOP"]
    assert m.guard_trips == 0


def test_build_pasture_rejects_non_empty_tile():
    m = _metrics()
    result = actions.guarded_build_structure(m, HERE, HERE, {"kind": "WEED"}, "BUILD_PASTURE")
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- BUY_PRODUCT / BUY_ANIMAL -----------------------------------------------------------------

def test_buy_shed_item_succeeds_with_room():
    m = _metrics()
    result = actions.guarded_buy_shed_item(m, "BUY_PRODUCT", "WHEAT", 5, {"WHEAT": 10}, shed_capacity=100)
    assert result == ["BUY_PRODUCT", "WHEAT", "5"]
    assert m.guard_trips == 0


def test_buy_shed_item_rejects_full_shed():
    """Both BUY_PRODUCT and BUY_ANIMAL fail outright at shedCapacity, silently --
    the exact risk agent-design.md section 2.2 names."""
    m = _metrics()
    result = actions.guarded_buy_shed_item(m, "BUY_ANIMAL", "GOOSE", 1, {"WHEAT": 100}, shed_capacity=100)
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- market order queue length -----------------------------------------------------------------

def test_truncate_market_orders_keeps_orders_within_limit():
    m = _metrics()
    orders = [["SELL", "WHEAT", "1"]] * 5
    result = actions.truncate_market_orders(m, orders, max_orders=10)
    assert result == orders
    assert m.guard_trips == 0


def test_truncate_market_orders_drops_and_records_excess():
    m = _metrics()
    orders = [["SELL", "WHEAT", "1"]] * 12
    result = actions.truncate_market_orders(m, orders, max_orders=10)
    assert len(result) == 10
    assert m.guard_trips == 2
