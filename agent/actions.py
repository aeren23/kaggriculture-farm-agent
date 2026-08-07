"""Layer B: defensive action guards.

Owns every precondition check in `docs/architecture/agent-design.md` section
2.2's guard table. Each `guarded_*` function either returns the requested
action or `["PASS"]` plus a recorded rejection on `metrics` -- CLAUDE.md
development rule 3: "if a precondition isn't met, return PASS, never a
guessed action." Every rejected action is a real, tracked event, not a
silent failure, which is the entire point: every illegal action inside the
real engine's `_apply_unit_action` is a bare `return` with no error and no
log.

Guards operate on already-extracted primitives (a tile dict, an inventory
dict, a position), never on raw `obs` -- `agent/state.py` is the only module
that touches that (CLAUDE.md rule 2). This keeps every guard here a pure,
independently testable function.

Scope is deliberately limited to the seven rows in the design doc's guard
table -- the highest-stakes correctness surface, not every op in the game.
"""

from __future__ import annotations

from typing import Any

from agent import constants
from agent.telemetry import EpisodeMetrics


def tile_is_plantable(tile: Any) -> bool:
    """A tile is plantable only when it is exactly `None`. A `WEED` tile is
    `{"kind": "WEED"}`, not `None` -- it must be `DIG`'d first."""
    return tile is None


def is_plant_tile(tile: Any) -> bool:
    return isinstance(tile, dict) and tile.get("kind") == "PLANT"


def is_occupied_animal_structure(tile: Any) -> bool:
    return isinstance(tile, dict) and bool(tile.get("animal"))


def is_mature_plant(tile: dict[str, Any], day: int) -> bool:
    """Whether a `PLANT` tile is past its `first_yield_day`.

    `_new_plant` sets `yield_units = 1` for one-time crops (wheat, carrot,
    melon) on the planting day itself, so `yield_units > 0` alone does not
    mean `HARVEST` will succeed -- the engine separately gates on
    `day - planted_day >= first_yield_day` and silently no-ops otherwise.
    For melon (`first_yield_day = 10`) that's a 10-day window where a
    yield-only check would approve a guaranteed no-op
    (`agent-design.md` section 2.2). Ongoing crops (tomato, strawberry) have
    no equivalent gate: they start at `yield_units = 0` and only accumulate
    once `_daily_refresh_plants` has already confirmed they're harvestable.
    """
    crop_data = constants.CROPS[tile["crop"]]
    if crop_data["ongoing"]:
        return True
    return day - tile["planted_day"] >= crop_data["first_yield_day"]


def is_unoccupied_structure(tile: Any, structure_kind: str) -> bool:
    return isinstance(tile, dict) and tile.get("kind") == structure_kind and not tile.get("animal")


def has_seed(seeds: dict[str, int], crop: str) -> bool:
    return seeds.get(crop, 0) > 0


def has_inventory_item(inventory: dict[str, int], item: str, n: int = 1) -> bool:
    return inventory.get(item, 0) >= n


def shed_has_room(shed: dict[str, int], shed_capacity: int) -> bool:
    return sum(shed.values()) < shed_capacity


def unit_is_at(unit_position: list[int], target_position: list[int]) -> bool:
    return list(unit_position) == list(target_position)


def _reject(metrics: EpisodeMetrics, op: str) -> list[str]:
    metrics.record_guard_trip(op)
    return ["PASS"]


def guarded_plant(
    metrics: EpisodeMetrics,
    unit_position: list[int],
    tile_position: list[int],
    tile: Any,
    seeds: dict[str, int],
    crop: str,
) -> list[str]:
    """`PLANT <crop>`. Does not check same-turn seed contention across units --
    that requires knowing the whole turn's plan and is Phase 3's `routing.py`
    responsibility (it mirrors the engine's own atomic per-crop check in
    `interpreter()`: if total requests for a crop exceed available seeds,
    every request for that crop is dropped, not just the excess).
    """
    if not unit_is_at(unit_position, tile_position):
        return _reject(metrics, "PLANT")
    if not tile_is_plantable(tile):
        return _reject(metrics, "PLANT")
    if not has_seed(seeds, crop):
        return _reject(metrics, "PLANT")
    return ["PLANT", crop]


def guarded_water(metrics: EpisodeMetrics, unit_position: list[int], tile_position: list[int], tile: Any) -> list[str]:
    """`WATER`.

    Rejects an already-watered plant: the engine's `WATER` branch returns
    silently on `if tile["watered_today"]`, so re-watering burns the turn.
    Watering is the highest-frequency action in the game, which makes this
    the costliest idempotence gate to miss.
    """
    if not unit_is_at(unit_position, tile_position):
        return _reject(metrics, "WATER")
    if not is_plant_tile(tile):
        return _reject(metrics, "WATER")
    if tile.get("watered_today"):
        return _reject(metrics, "WATER")
    return ["WATER"]


def guarded_harvest(metrics: EpisodeMetrics, unit_position: list[int], tile_position: list[int], tile: Any, day: int) -> list[str]:
    """`HARVEST`, for either a plant or an occupied animal structure.

    `day` is required to catch immature one-time crops -- see
    `is_mature_plant`. This is the fix for the Phase 2 review's F1 finding:
    the previous version checked only `yield_units > 0`, which approves a
    guaranteed silent no-op for up to 10 days on a freshly-planted melon.
    """
    if not unit_is_at(unit_position, tile_position):
        return _reject(metrics, "HARVEST")
    is_harvestable_kind = is_plant_tile(tile) or is_occupied_animal_structure(tile)
    if not is_harvestable_kind or tile.get("yield_units", 0) <= 0:
        return _reject(metrics, "HARVEST")
    if is_plant_tile(tile) and not is_mature_plant(tile, day):
        return _reject(metrics, "HARVEST")
    return ["HARVEST"]


def guarded_fertilize(
    metrics: EpisodeMetrics,
    unit_position: list[int],
    tile_position: list[int],
    tile: Any,
    inventory: dict[str, int],
) -> list[str]:
    """`FERTILIZE`. Consumes 1 FERTILIZER from the acting unit's own inventory."""
    if not unit_is_at(unit_position, tile_position):
        return _reject(metrics, "FERTILIZE")
    if not is_plant_tile(tile):
        return _reject(metrics, "FERTILIZE")
    if not has_inventory_item(inventory, "FERTILIZER", 1):
        return _reject(metrics, "FERTILIZE")
    return ["FERTILIZE"]


def guarded_feed(
    metrics: EpisodeMetrics,
    unit_position: list[int],
    tile_position: list[int],
    tile: Any,
    inventory: dict[str, int],
) -> list[str]:
    """`FEED`. Reads the acting unit's own inventory -- shed wheat does not count,
    `PICKUP` first (`agent-design.md` section 2.2).

    Rejects an already-fed animal: the engine returns silently on
    `if tile["fed_today"]`, *before* it would consume the wheat, so a
    redundant `FEED` burns the turn.
    """
    if not unit_is_at(unit_position, tile_position):
        return _reject(metrics, "FEED")
    if not is_occupied_animal_structure(tile):
        return _reject(metrics, "FEED")
    if tile.get("fed_today"):
        return _reject(metrics, "FEED")
    if not has_inventory_item(inventory, "WHEAT", 1):
        return _reject(metrics, "FEED")
    return ["FEED"]


def guarded_place_animal(
    metrics: EpisodeMetrics,
    unit_position: list[int],
    tile_position: list[int],
    tile: Any,
    structure_kind: str,
    inventory: dict[str, int],
    animal: str,
) -> list[str]:
    """`PLACE <animal>` onto a matching, unoccupied coop/pasture."""
    if not unit_is_at(unit_position, tile_position):
        return _reject(metrics, "PLACE")
    if not is_unoccupied_structure(tile, structure_kind):
        return _reject(metrics, "PLACE")
    if not has_inventory_item(inventory, animal, 1):
        return _reject(metrics, "PLACE")
    return ["PLACE", animal]


def guarded_build_structure(
    metrics: EpisodeMetrics,
    unit_position: list[int],
    tile_position: list[int],
    tile: Any,
    op: str,
) -> list[str]:
    """`BUILD_COOP` or `BUILD_PASTURE`."""
    if not unit_is_at(unit_position, tile_position):
        return _reject(metrics, op)
    if not tile_is_plantable(tile):  # same "tile is None" requirement as PLANT
        return _reject(metrics, op)
    return [op]


def guarded_buy_shed_item(
    metrics: EpisodeMetrics,
    op: str,
    item: str,
    n: int,
    shed: dict[str, int],
    shed_capacity: int,
    money: float,
    unit_price: float,
) -> list[str]:
    """`BUY_PRODUCT`/`BUY_ANIMAL` market order.

    Two engine preconditions, both in `_commit_unit`: the shed must have room
    (both ops fail outright at `shedCapacity`), and `money >= price` for the
    unit being bought. `unit_price` is the price of a *single* unit -- the
    engine commits one unit at a time and stops the order when funds run out,
    so this checks affordability of at least the first unit rather than the
    whole `n`.
    """
    if not shed_has_room(shed, shed_capacity):
        return _reject(metrics, op)
    if money < unit_price:
        return _reject(metrics, op)
    return [op, item, str(n)]


def truncate_market_orders(
    metrics: EpisodeMetrics,
    orders: list[list[str]],
    max_orders: int,
) -> list[list[str]]:
    """Enforce `maxMarketOrdersPerTurn` -- extras beyond the limit are silently
    dropped by the engine (`agent-design.md` section 2.2); record each drop
    as a guard trip instead of losing it silently on our end too."""
    if len(orders) <= max_orders:
        return orders
    for _ in orders[max_orders:]:
        metrics.record_guard_trip("MARKET_ORDER")
    return orders[:max_orders]
