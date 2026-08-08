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
    result = actions.guarded_water(m, HERE, HERE, {"kind": "PLANT", "crop": "WHEAT", "watered_today": False})
    assert result == ["WATER"]
    assert m.guard_trips == 0


def test_water_rejects_non_plant_tile():
    m = _metrics()
    result = actions.guarded_water(m, HERE, HERE, {"kind": "WEED"})
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_water_rejects_unit_not_on_tile():
    m = _metrics()
    result = actions.guarded_water(m, ELSEWHERE, HERE, {"kind": "PLANT", "crop": "WHEAT", "watered_today": False})
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_water_rejects_already_watered_plant():
    """Merge-gate review finding: the engine's WATER branch returns silently on
    `if tile["watered_today"]`, so re-watering burns the turn. Watering is the
    highest-frequency action in the game, making this the costliest
    idempotence gate to miss."""
    m = _metrics()
    result = actions.guarded_water(m, HERE, HERE, {"kind": "PLANT", "crop": "WHEAT", "watered_today": True})
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- HARVEST -----------------------------------------------------------------

def test_harvest_succeeds_on_ripe_plant():
    m = _metrics()
    tile = {"kind": "PLANT", "crop": "WHEAT", "planted_day": 0, "yield_units": 3}
    result = actions.guarded_harvest(m, HERE, HERE, tile, day=5)  # WHEAT first_yield_day=2, mature by day 5
    assert result == ["HARVEST"]
    assert m.guard_trips == 0


def test_harvest_succeeds_on_ripe_animal():
    m = _metrics()
    result = actions.guarded_harvest(m, HERE, HERE, {"kind": "COOP", "animal": "GOOSE", "yield_units": 2}, day=5)
    assert result == ["HARVEST"]
    assert m.guard_trips == 0


def test_harvest_rejects_zero_yield():
    m = _metrics()
    tile = {"kind": "PLANT", "crop": "WHEAT", "planted_day": 0, "yield_units": 0}
    result = actions.guarded_harvest(m, HERE, HERE, tile, day=5)  # mature, but nothing to harvest
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_harvest_rejects_unoccupied_structure():
    m = _metrics()
    result = actions.guarded_harvest(m, HERE, HERE, {"kind": "COOP", "animal": None, "yield_units": 0}, day=5)
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_harvest_rejects_immature_one_time_crop_despite_positive_yield():
    """The Phase 2 review's F1 finding: `_new_plant` sets `yield_units = 1` for
    one-time crops on the planting day itself, so a yield-only check would
    approve harvesting a melon 10 days before it can actually produce
    anything -- a guaranteed silent no-op in the real engine."""
    m = _metrics()
    tile = {"kind": "PLANT", "crop": "MELON", "planted_day": 5, "yield_units": 1}
    result = actions.guarded_harvest(m, HERE, HERE, tile, day=5)  # planting day itself; first_yield_day=10
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_harvest_succeeds_on_one_time_crop_exactly_at_first_yield_day():
    m = _metrics()
    tile = {"kind": "PLANT", "crop": "MELON", "planted_day": 5, "yield_units": 1}
    result = actions.guarded_harvest(m, HERE, HERE, tile, day=15)  # planted_day + first_yield_day (10)
    assert result == ["HARVEST"]
    assert m.guard_trips == 0


def test_harvest_succeeds_on_immature_ongoing_crop_is_moot_because_yield_starts_at_zero():
    """Ongoing crops (tomato, strawberry) have no maturity gate of their own --
    `_daily_refresh_plants` only ever raises `yield_units` above 0 once the
    crop is genuinely producible, so `yield_units > 0` is already sufficient
    for them. This fixture documents that the guard doesn't need (and
    doesn't apply) the one-time-crop maturity check to ongoing crops."""
    m = _metrics()
    tile = {"kind": "PLANT", "crop": "TOMATO", "planted_day": 5, "yield_units": 1}
    result = actions.guarded_harvest(m, HERE, HERE, tile, day=5)  # same day as planting; TOMATO first_yield_day=8
    assert result == ["HARVEST"]
    assert m.guard_trips == 0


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
    tile = {"kind": "COOP", "animal": "GOOSE", "fed_today": False}
    result = actions.guarded_feed(m, HERE, HERE, tile, {"WHEAT": 1})
    assert result == ["FEED"]
    assert m.guard_trips == 0


def test_feed_rejects_wheat_in_shed_not_inventory():
    """agent-design.md section 2.2: FEED reads the acting unit's inventory only --
    shed wheat does not count, PICKUP first."""
    m = _metrics()
    tile = {"kind": "COOP", "animal": "GOOSE", "fed_today": False}
    result = actions.guarded_feed(m, HERE, HERE, tile, {})
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_feed_rejects_unoccupied_structure():
    m = _metrics()
    result = actions.guarded_feed(m, HERE, HERE, {"kind": "COOP", "animal": None}, {"WHEAT": 1})
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_feed_rejects_already_fed_animal():
    """Merge-gate review finding: the engine returns silently on
    `if tile["fed_today"]`, *before* it would consume the wheat -- so a
    redundant FEED burns the turn."""
    m = _metrics()
    tile = {"kind": "COOP", "animal": "GOOSE", "fed_today": True}
    result = actions.guarded_feed(m, HERE, HERE, tile, {"WHEAT": 1})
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

def test_buy_shed_item_succeeds_with_room_and_funds():
    m = _metrics()
    result = actions.guarded_buy_shed_item(
        m, "BUY_PRODUCT", "WHEAT", 5, {"WHEAT": 10}, shed_capacity=100, money=3000, unit_price=25
    )
    assert result == ["BUY_PRODUCT", "WHEAT", "5"]
    assert m.guard_trips == 0


def test_buy_shed_item_rejects_full_shed():
    """Both BUY_PRODUCT and BUY_ANIMAL fail outright at shedCapacity, silently --
    the exact risk agent-design.md section 2.2 names."""
    m = _metrics()
    result = actions.guarded_buy_shed_item(
        m, "BUY_ANIMAL", "GOOSE", 1, {"WHEAT": 100}, shed_capacity=100, money=3000, unit_price=300
    )
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_buy_shed_item_rejects_insufficient_funds():
    """Merge-gate review finding: `_commit_unit` checks `farm["money"] < price`
    before the shed check. Shed room alone doesn't make an order fillable."""
    m = _metrics()
    result = actions.guarded_buy_shed_item(
        m, "BUY_ANIMAL", "GOOSE", 1, {"WHEAT": 5}, shed_capacity=100, money=10, unit_price=300
    )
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


# --- G1: CARE -----------------------------------------------------------------

def test_guarded_care_succeeds_on_uncared_animal():
    m = _metrics()
    tile = {"kind": "COOP", "animal": "GOOSE", "cared_today": False}
    result = actions.guarded_care(m, HERE, HERE, tile)
    assert result == ["CARE"]
    assert m.guard_trips == 0


def test_guarded_care_rejects_already_cared_animal():
    m = _metrics()
    tile = {"kind": "COOP", "animal": "GOOSE", "cared_today": True}
    result = actions.guarded_care(m, HERE, HERE, tile)
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_guarded_care_rejects_unoccupied_structure():
    m = _metrics()
    tile = {"kind": "COOP", "animal": None, "cared_today": False}
    result = actions.guarded_care(m, HERE, HERE, tile)
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_guarded_care_rejects_unit_not_on_tile():
    m = _metrics()
    tile = {"kind": "COOP", "animal": "GOOSE", "cared_today": False}
    result = actions.guarded_care(m, ELSEWHERE, HERE, tile)
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- G2: COLLECT_FERTILIZER -----------------------------------------------------------------

def test_guarded_collect_fertilizer_succeeds_when_available():
    m = _metrics()
    tile = {"kind": "COOP", "animal": "GOOSE", "fertilizer_available": True}
    result = actions.guarded_collect_fertilizer(m, HERE, HERE, tile)
    assert result == ["COLLECT_FERTILIZER"]
    assert m.guard_trips == 0


def test_guarded_collect_fertilizer_rejects_when_unavailable():
    m = _metrics()
    tile = {"kind": "COOP", "animal": "GOOSE", "fertilizer_available": False}
    result = actions.guarded_collect_fertilizer(m, HERE, HERE, tile)
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_guarded_collect_fertilizer_rejects_unoccupied_structure():
    m = _metrics()
    tile = {"kind": "COOP", "animal": None, "fertilizer_available": True}
    result = actions.guarded_collect_fertilizer(m, HERE, HERE, tile)
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- G3: DIG -----------------------------------------------------------------

def test_guarded_dig_succeeds_on_weed():
    m = _metrics()
    result = actions.guarded_dig(m, HERE, HERE, {"kind": "WEED"})
    assert result == ["DIG"]
    assert m.guard_trips == 0


def test_guarded_dig_succeeds_on_plant():
    m = _metrics()
    result = actions.guarded_dig(m, HERE, HERE, {"kind": "PLANT", "crop": "WHEAT"})
    assert result == ["DIG"]
    assert m.guard_trips == 0


def test_guarded_dig_succeeds_on_empty_structure():
    m = _metrics()
    result = actions.guarded_dig(m, HERE, HERE, {"kind": "COOP", "animal": None})
    assert result == ["DIG"]
    assert m.guard_trips == 0


def test_guarded_dig_rejects_empty_tile():
    m = _metrics()
    result = actions.guarded_dig(m, HERE, HERE, None)
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_guarded_dig_rejects_occupied_animal_structure():
    """DIG cannot remove a placed animal -- only plants, weeds, and empty structures."""
    m = _metrics()
    result = actions.guarded_dig(m, HERE, HERE, {"kind": "COOP", "animal": "GOOSE"})
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_guarded_dig_rejects_locked_tile():
    """Merge-gate review finding: `tile is not None` alone does not exclude "LOCKED"
    (a non-None string), but the engine's shared pre-dispatch check rejects any
    non-movement action on a locked tile regardless of DIG's own logic."""
    m = _metrics()
    result = actions.guarded_dig(m, HERE, HERE, "LOCKED")
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_guarded_dig_rejects_unit_not_on_tile():
    m = _metrics()
    result = actions.guarded_dig(m, ELSEWHERE, HERE, {"kind": "WEED"})
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- G4: PICKUP -----------------------------------------------------------------

def test_guarded_pickup_succeeds_when_shed_adjacent_with_stock():
    m = _metrics()
    result = actions.guarded_pickup(m, None, True, "WHEAT", 6, {"WHEAT": 10})
    assert result == ["PICKUP", "WHEAT", "6"]
    assert m.guard_trips == 0


def test_guarded_pickup_rejects_not_shed_adjacent():
    m = _metrics()
    result = actions.guarded_pickup(m, None, False, "WHEAT", 6, {"WHEAT": 10})
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_guarded_pickup_rejects_empty_shed_slot():
    m = _metrics()
    result = actions.guarded_pickup(m, None, True, "WHEAT", 6, {"WHEAT": 0})
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_guarded_pickup_rejects_locked_standing_tile():
    """A hand can legally spawn on a locked shed-access tile (_spawn_hand places
    hands there regardless of quadrant lock state); PICKUP never inspects the
    standing tile itself, so this must be checked explicitly."""
    m = _metrics()
    result = actions.guarded_pickup(m, "LOCKED", True, "WHEAT", 6, {"WHEAT": 10})
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- G5a: DROP -----------------------------------------------------------------

def test_guarded_drop_succeeds_with_inventory_and_room():
    m = _metrics()
    result = actions.guarded_drop(m, None, True, {"EGG": 3}, {"WHEAT": 5}, shed_capacity=100)
    assert result == ["DROP"]
    assert m.guard_trips == 0


def test_guarded_drop_rejects_empty_inventory():
    m = _metrics()
    result = actions.guarded_drop(m, None, True, {}, {"WHEAT": 5}, shed_capacity=100)
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_guarded_drop_rejects_full_shed():
    """The costliest DROP guard: a full shed does not just no-op -- the engine
    unconditionally clears the acting unit's inventory regardless of how much
    room-limited take succeeded, so DROP into a full shed destroys held goods."""
    m = _metrics()
    result = actions.guarded_drop(m, None, True, {"EGG": 3}, {"WHEAT": 100}, shed_capacity=100)
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_guarded_drop_rejects_not_shed_adjacent():
    m = _metrics()
    result = actions.guarded_drop(m, None, False, {"EGG": 3}, {"WHEAT": 5}, shed_capacity=100)
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_guarded_drop_rejects_locked_standing_tile():
    m = _metrics()
    result = actions.guarded_drop(m, "LOCKED", True, {"EGG": 3}, {"WHEAT": 5}, shed_capacity=100)
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- G5b: PLACE (shed-drop mode) -----------------------------------------------------------------

def test_guarded_place_shed_drop_succeeds_with_item_and_room():
    m = _metrics()
    result = actions.guarded_place_shed_drop(m, None, True, "EGG", 3, {"EGG": 3}, {"WHEAT": 5}, shed_capacity=100)
    assert result == ["PLACE", "EGG", "3"]
    assert m.guard_trips == 0


def test_guarded_place_shed_drop_rejects_item_not_in_inventory():
    m = _metrics()
    result = actions.guarded_place_shed_drop(m, None, True, "EGG", 3, {}, {"WHEAT": 5}, shed_capacity=100)
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_guarded_place_shed_drop_rejects_full_shed():
    m = _metrics()
    result = actions.guarded_place_shed_drop(m, None, True, "EGG", 3, {"EGG": 3}, {"WHEAT": 100}, shed_capacity=100)
    assert result == ["PASS"]
    assert m.guard_trips == 1


def test_guarded_place_shed_drop_rejects_locked_standing_tile():
    m = _metrics()
    result = actions.guarded_place_shed_drop(m, "LOCKED", True, "EGG", 3, {"EGG": 3}, {"WHEAT": 5}, shed_capacity=100)
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- G6: SELL -----------------------------------------------------------------

def test_guarded_sell_succeeds_with_shed_stock():
    m = _metrics()
    result = actions.guarded_sell(m, "EGG", 10, {"EGG": 20})
    assert result == ["SELL", "EGG", "10"]
    assert m.guard_trips == 0


def test_guarded_sell_rejects_empty_shed_slot():
    """SELL reads the shed only -- unit inventory is irrelevant to this guard."""
    m = _metrics()
    result = actions.guarded_sell(m, "EGG", 10, {"EGG": 0})
    assert result == ["PASS"]
    assert m.guard_trips == 1


# --- G7: BUY_SEED -----------------------------------------------------------------

def test_guarded_buy_seed_succeeds_with_sufficient_money():
    m = _metrics()
    result = actions.guarded_buy_seed(m, "WHEAT", 6, money=100)
    assert result == ["BUY_SEED", "WHEAT", "6"]
    assert m.guard_trips == 0


def test_guarded_buy_seed_rejects_insufficient_money():
    """Fixed price from CROPS[item]['seed'], not market-quoted -- unlike
    BUY_PRODUCT/BUY_ANIMAL, no shed check applies; seeds bypass the shed."""
    m = _metrics()
    result = actions.guarded_buy_seed(m, "MELON", 1, money=1)
    assert result == ["PASS"]
    assert m.guard_trips == 1
