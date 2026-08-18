"""Episode telemetry: metrics collection, the no-op detector, and the board inspector.

Populated in Phase 1 of `docs/project_plan.md`. Nothing in this module depends
on agent decision logic, so it is validated against the built-in `pass` and
`random` agents before any of that logic exists.

The `run_log.jsonl` schema (one JSON object per episode, written by
`EpisodeMetrics.write_row`):

    timestamp               ISO 8601 UTC
    strategy_tag            free-text version/strategy label
    opponent                name of the opponent agent
    result                  "win" | "loss" | "tie", from this player's perspective
    final_money             {"player0": float, "player1": float}
    silent_no_ops           guard_trips + postcondition_failures (see below)
    guard_trips             count of actions rejected by agent/actions.py guards
                             (0 until Phase 2 exists; the counter API is ready now)
    postcondition_failures  count of actions whose expected effect did not show
                             up in the next observation (see detect_no_ops)
    plants_lost_unwatered   plant tiles that turned into a WEED this episode
    animals_lost_unfed      animal structures whose animal escaped this episode
    shed_discard_events     turns where a BUY_PRODUCT/BUY_ANIMAL order was
                             attempted while the shed was already at capacity
    shed_peak_occupancy     max(sum(shed.values())) observed across the episode
    idle_turns              PASS actions issued, summed across farmer + hands
    turn_ms_p50/p95/max     wall-clock per `agent()` call, in milliseconds
    realized_price_by_product  {item: mean sell price} for items this player sold

Two independent no-op sources, by design (docs/project_plan.md Phase 1):
guard trips only count what a guard already knew was illegal, so they cannot
catch a no-op that a guard failed to anticipate. `detect_no_ops` below is a
generic, engine-only cross-check that needs no cooperation from Phase 2/3/4
code, which is what makes it possible to validate it against `random` today.
"""

from __future__ import annotations

import json
import statistics
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPLAYS_DIR = Path("replays")
RUN_LOG_PATH = REPLAYS_DIR / "run_log.jsonl"


@dataclass
class EpisodeMetrics:
    """Accumulates telemetry for one episode, from one player's perspective."""

    strategy_tag: str
    opponent: str
    player_index: int

    guard_trips: int = 0
    postcondition_failures: int = 0
    plants_lost_unwatered: int = 0
    animals_lost_unfed: int = 0
    shed_discard_events: int = 0
    shed_peak_occupancy: int = 0
    idle_turns: int = 0
    turn_durations_seconds: list[float] = field(default_factory=list)
    realized_sales: dict[str, list[int]] = field(default_factory=dict)

    result: str | None = None
    final_money: dict[str, float] | None = None

    def record_guard_trip(self, action_name: str) -> None:
        """Called by agent/actions.py (from Phase 2 onward) when a guard rejects an action.

        `action_name` is accepted for future per-action breakdowns but not yet
        aggregated separately -- see the module docstring's schema.
        """
        del action_name
        self.guard_trips += 1

    @property
    def silent_no_ops(self) -> int:
        """Total no-ops from both independent detection sources."""
        return self.guard_trips + self.postcondition_failures

    def turn_ms_percentile(self, percentile: float) -> float:
        """Wall-clock per `agent()` call, in milliseconds, at the given percentile (0-100)."""
        if not self.turn_durations_seconds:
            return 0.0
        ordered = sorted(self.turn_durations_seconds)
        index = min(len(ordered) - 1, int(round(percentile / 100 * (len(ordered) - 1))))
        return ordered[index] * 1000

    def turn_ms_max(self) -> float:
        """Peak wall-clock per `agent()` call, in milliseconds."""
        return max(self.turn_durations_seconds, default=0.0) * 1000

    def to_row(self) -> dict[str, Any]:
        """Build the JSON-serializable row this episode contributes to run_log.jsonl."""
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "strategy_tag": self.strategy_tag,
            "opponent": self.opponent,
            "result": self.result,
            "final_money": self.final_money,
            "silent_no_ops": self.silent_no_ops,
            "guard_trips": self.guard_trips,
            "postcondition_failures": self.postcondition_failures,
            "plants_lost_unwatered": self.plants_lost_unwatered,
            "animals_lost_unfed": self.animals_lost_unfed,
            "shed_discard_events": self.shed_discard_events,
            "shed_peak_occupancy": self.shed_peak_occupancy,
            "idle_turns": self.idle_turns,
            "turn_ms_p50": round(self.turn_ms_percentile(50), 3),
            "turn_ms_p95": round(self.turn_ms_percentile(95), 3),
            "turn_ms_max": round(self.turn_ms_max(), 3),
            "realized_price_by_product": {
                item: round(statistics.mean(prices), 2) for item, prices in self.realized_sales.items()
            },
        }

    def write_row(self, path: Path = RUN_LOG_PATH) -> None:
        """Append this episode's row to `path`, creating the parent directory if needed."""
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(self.to_row()) + "\n")


def _unit_positions(farm: dict[str, Any]) -> list[list[int]]:
    """Farmer position followed by each hired hand's position, index 0 = farmer."""
    return [farm["farmer"], *farm["hands"]]


def _tile_at(farm: dict[str, Any], position: list[int]) -> Any:
    x, y = position
    return farm["tiles"][y][x]


def _is_animal_tile(tile: Any) -> bool:
    return isinstance(tile, dict) and "animal" in tile and tile.get("animal")


def _watered(tile_before: Any, tile_after: Any, is_day_boundary: bool = False) -> bool:
    """`watered_today` is the direct signal, except on the turn that also triggers
    `_end_of_day`: the engine's `_daily_refresh_plants` resets `watered_today` (and
    recomputes `consecutive_unwatered`) in that same step transition, before this
    snapshot is taken, so a real same-turn WATER looks identical to never having
    watered at all. Confirmed via a live trace (turn a multiple of `turnsPerDay`,
    `watered_today` False on both sides despite a real WATER landing) -- not a
    routing.py bug, a Phase 1 telemetry blind spot. On that turn only, fall back to
    `consecutive_unwatered == 0`, the engine's own definitive proof of a same-day
    WATER (see the check below for why).
    """
    if not (isinstance(tile_before, dict) and tile_before.get("kind") == "PLANT"):
        return False
    if not isinstance(tile_after, dict):
        return False
    if tile_after.get("watered_today"):
        return True
    if is_day_boundary and tile_after.get("kind") == "PLANT":
        # `_daily_refresh_plants` sets `consecutive_unwatered` to exactly 0 when
        # `watered_today` was True, or to `before + 1` otherwise -- so "reset to
        # exactly 0" is definitive proof of a same-day WATER, unlike "decreased
        # from before", which misses the (common) case of a plant already on an
        # unbroken watering streak, where the counter was already 0 before this
        # turn too and so cannot visibly "drop" any further.
        return tile_after.get("consecutive_unwatered", 1) == 0
    return False


def _fed(tile_before: Any, tile_after: Any, is_day_boundary: bool = False) -> bool:
    """See `_watered` -- `_daily_refresh_animals` resets `fed_today` the same way."""
    if not _is_animal_tile(tile_before):
        return False
    if not isinstance(tile_after, dict):
        return False
    if tile_after.get("fed_today"):
        return True
    if is_day_boundary and tile_after.get("animal"):
        return tile_after.get("consecutive_unfed", 1) == 0
    return False


def _cared_for(tile_before: Any, tile_after: Any, is_day_boundary: bool = False) -> bool:
    """See `_watered`. `cared_today` is reset the same way, but the engine keeps no
    `consecutive_uncared` counter to fall back on -- the day-boundary turn is trusted
    outright (entity type still checked) rather than left as a permanent false positive.
    """
    if not _is_animal_tile(tile_before):
        return False
    if not isinstance(tile_after, dict):
        return False
    if tile_after.get("cared_today"):
        return True
    return bool(is_day_boundary and tile_after.get("animal"))


def _planted(tile_before: Any, tile_after: Any, args: list[str]) -> bool:
    if tile_before is not None:
        return False
    crop = args[0] if args else None
    return bool(isinstance(tile_after, dict) and tile_after.get("kind") == "PLANT" and tile_after.get("crop") == crop)


def _plant_harvested(tile_before: dict[str, Any], tile_after: Any, is_day_boundary: bool = False) -> bool:
    """See `_watered`. On a day-boundary turn, `_daily_refresh_plants` can
    regenerate an ongoing crop's `yield_units` (interval-based production) in
    the same step transition that a real HARVEST just zeroed it, so "units
    decreased" can read False even though a harvest genuinely happened --
    trust the day-boundary case once the entity/precondition shape still
    matches, the same tradeoff already made for `_cared_for`.
    """
    before_units = tile_before.get("yield_units", 0)
    if before_units <= 0:
        return False
    if not (isinstance(tile_after, dict) and tile_after.get("kind") == "PLANT"):
        return True  # plant removed after its final harvest
    if tile_after.get("yield_units", 0) < before_units:
        return True
    return is_day_boundary


def _animal_harvested(tile_before: dict[str, Any], tile_after: Any, is_day_boundary: bool = False) -> bool:
    """See `_plant_harvested` -- `_daily_refresh_animals` has the identical
    same-tick regeneration behavior for ongoing animal production."""
    before_units = tile_before.get("yield_units", 0)
    if before_units <= 0:
        return False
    if not isinstance(tile_after, dict):
        return False
    if tile_after.get("yield_units", 0) < before_units:
        return True
    return is_day_boundary


def _harvested(tile_before: Any, tile_after: Any, is_day_boundary: bool = False) -> bool:
    if isinstance(tile_before, dict) and tile_before.get("kind") == "PLANT":
        return _plant_harvested(tile_before, tile_after, is_day_boundary)
    if _is_animal_tile(tile_before):
        return _animal_harvested(tile_before, tile_after, is_day_boundary)
    return False


def _dug(tile_before: Any, tile_after: Any) -> bool:
    if tile_before is None or tile_before == "LOCKED":
        return False
    return tile_after is None


# One checker per op in `_CHECKED_UNIT_OPS`. Each returns whether the action's
# expected postcondition shows up in the next tile state -- the highest-stakes
# correctness surface per `docs/architecture/agent-design.md` section 2.2 (a
# missed WATER or FEED is an unrecoverable loss). Everything else is left to
# Phase 2's guards.
_POSTCONDITION_CHECKS = {
    "WATER": lambda tile_before, tile_after, args, is_day_boundary: _watered(tile_before, tile_after, is_day_boundary),
    "FEED": lambda tile_before, tile_after, args, is_day_boundary: _fed(tile_before, tile_after, is_day_boundary),
    "CARE": lambda tile_before, tile_after, args, is_day_boundary: _cared_for(tile_before, tile_after, is_day_boundary),
    "PLANT": lambda tile_before, tile_after, args, is_day_boundary: _planted(tile_before, tile_after, args),
    "HARVEST": lambda tile_before, tile_after, args, is_day_boundary: _harvested(tile_before, tile_after, is_day_boundary),
    "DIG": lambda tile_before, tile_after, args, is_day_boundary: _dug(tile_before, tile_after),
}

# Ops `detect_no_ops` knows how to verify. Anything not in this set is not
# checked here -- Phase 2's guards are the authoritative source for the rest.
_CHECKED_UNIT_OPS = frozenset(_POSTCONDITION_CHECKS)


def _unit_action_took_effect(
    op: str, args: list[str], tile_before: Any, tile_after: Any, is_day_boundary: bool
) -> bool:
    """Check whether a single unit action's expected postcondition shows up in the next tile state."""
    return _POSTCONDITION_CHECKS[op](tile_before, tile_after, args, is_day_boundary)


def _count_unit_no_ops(
    farm_before: dict[str, Any], farm_after: dict[str, Any], unit_actions: list[list[str]],
    is_day_boundary: bool = False,
) -> int:
    """Count unit actions (farmer + hands) whose postcondition check failed."""
    positions_before = _unit_positions(farm_before)
    failures = 0
    for unit_index, unit_action in enumerate(unit_actions):
        if unit_index >= len(positions_before) or not unit_action:
            continue
        op, *args = unit_action
        if op not in _CHECKED_UNIT_OPS:
            continue
        tile_before = _tile_at(farm_before, positions_before[unit_index])
        tile_after = _tile_at(farm_after, positions_before[unit_index])
        if not _unit_action_took_effect(op, args, tile_before, tile_after, is_day_boundary):
            failures += 1
    return failures


def detect_no_ops(
    action: dict[str, Any], farm_before: dict[str, Any], farm_after: dict[str, Any],
    is_day_boundary: bool = False,
) -> int:
    """Cross-check one player's submitted action against the resulting farm state.

    Works from public farm state alone (plus this player's own action dict),
    so it needs no cooperation from routing/portfolio code and is valid to
    run against the built-in `random` agent, which is what Phase 1's
    acceptance test relies on.

    `is_day_boundary` should be true when this transition also runs
    `_end_of_day` -- it resets `watered_today`/`fed_today`/`cared_today`
    before this snapshot is taken, so WATER/FEED/CARE postconditions need a
    same-turn-aware check on that turn specifically (see `_watered`).
    """
    unit_actions = [action.get("farmer", ["PASS"]), *action.get("hands", [])]
    return _count_unit_no_ops(farm_before, farm_after, unit_actions, is_day_boundary)


def _count_idle_turns(action: dict[str, Any]) -> int:
    unit_actions = [action.get("farmer", ["PASS"]), *action.get("hands", [])]
    return sum(1 for unit_action in unit_actions if unit_action and unit_action[0] == "PASS")


def _count_plants_lost(farm_before: dict[str, Any], farm_after: dict[str, Any], is_day_boundary: bool) -> int:
    """
    Counts plants that died of thirst (unwatered) between two steps.
    
    This function relies on a strict engine execution order assumption from kaggriculture.py:
    1. _decay_plants runs on every turn BEFORE _end_of_day. If a plant dies of old age, it is turned into a WEED here.
    2. _end_of_day calls _daily_refresh_plants, which ONLY processes tiles with kind == "PLANT".
    
    Because _decay_plants turns dead plants into WEEDs before _daily_refresh_plants runs, a plant dying of old age 
    on the day boundary step will NOT be processed by _daily_refresh_plants. Therefore, it is mathematically 
    impossible for a single plant to die of BOTH thirst and old age on the exact same step. 
    If the engine version changes and this execution order is reversed, this metric will overcount thirst deaths 
    by misidentifying old-age deaths that happen to occur at the day boundary on unwatered tiles.
    """
    board_size = len(farm_before["tiles"])
    lost = 0
    for y in range(board_size):
        for x in range(board_size):
            before_tile = farm_before["tiles"][y][x]
            after_tile = farm_after["tiles"][y][x]
            was_plant = isinstance(before_tile, dict) and before_tile.get("kind") == "PLANT"
            became_weed = isinstance(after_tile, dict) and after_tile.get("kind") == "WEED"
            if was_plant and became_weed:
                # Distinguish death by thirst from death by old age (overripeness)
                # If thirst, it MUST happen exactly at the day boundary where consecutive_unwatered is incremented/checked
                unwatered = before_tile.get("consecutive_unwatered", 0)
                watered = before_tile.get("watered_today", False)
                if is_day_boundary and unwatered >= 1 and not watered:
                    lost += 1
    return lost


def _count_animals_lost(farm_before: dict[str, Any], farm_after: dict[str, Any]) -> int:
    board_size = len(farm_before["tiles"])
    lost = 0
    for y in range(board_size):
        for x in range(board_size):
            before_tile = farm_before["tiles"][y][x]
            after_tile = farm_after["tiles"][y][x]
            if _is_animal_tile(before_tile) and isinstance(after_tile, dict) and not after_tile.get("animal"):
                lost += 1
    return lost


def _shed_total(private: dict[str, Any]) -> int:
    return sum(private["shed"].values())


def _count_shed_discard_events(action: dict[str, Any], shed_total_before: int, shed_capacity: int) -> int:
    """A BUY_PRODUCT/BUY_ANIMAL order submitted while the shed is already full always fails.

    This is the exact risk `docs/architecture/agent-design.md` section 2.2
    names: both ops fail outright at `shedCapacity`, silently.
    """
    if shed_total_before < shed_capacity:
        return 0
    market_orders = action.get("market", [])
    return sum(1 for order in market_orders if order and order[0] in ("BUY_PRODUCT", "BUY_ANIMAL"))


def _record_sales(metrics: EpisodeMetrics, action: dict[str, Any], farm_before: dict[str, Any], farm_after: dict[str, Any]) -> None:
    """Attribute this turn's money increase to the SELL orders that plausibly caused it.

    All queued SELL orders resolve together against one money delta, so a
    turn with multiple different items sold can't be split precisely -- this
    attributes the whole delta to every item mentioned, which is exact for
    the common case (one item per turn) and an acceptable overcount otherwise
    for a mean-price telemetry signal.
    """
    money_before, money_after = farm_before["money"], farm_after["money"]
    if money_after <= money_before:
        return
    sold_items = {order[1] for order in action.get("market", []) if order and order[0] == "SELL" and len(order) >= 2}
    for item in sold_items:
        metrics.realized_sales.setdefault(item, []).append(int(money_after - money_before))


def _accumulate_turn(
    metrics: EpisodeMetrics, env: Any, turn: int, player_index: int, shed_capacity: int, turns_per_day: int,
) -> None:
    """Fold one turn's worth of postcondition/loss/shed/sales signal into `metrics`."""
    action = env.steps[turn][player_index]["action"]
    farm_before = env.steps[turn - 1][player_index].observation.farms[player_index]
    farm_after = env.steps[turn][player_index].observation.farms[player_index]
    private_before = env.steps[turn - 1][player_index].observation.private

    is_day_boundary = turn % turns_per_day == 0
    metrics.postcondition_failures += detect_no_ops(action, farm_before, farm_after, is_day_boundary)
    metrics.idle_turns += _count_idle_turns(action)
    metrics.plants_lost_unwatered += _count_plants_lost(farm_before, farm_after, is_day_boundary)
    metrics.animals_lost_unfed += _count_animals_lost(farm_before, farm_after)

    shed_total_before = _shed_total(private_before)
    metrics.shed_discard_events += _count_shed_discard_events(action, shed_total_before, shed_capacity)
    metrics.shed_peak_occupancy = max(metrics.shed_peak_occupancy, shed_total_before)

    _record_sales(metrics, action, farm_before, farm_after)


def _finalize_result(metrics: EpisodeMetrics, env: Any, player_index: int) -> None:
    """Set `final_money` and `result` from the episode's terminal state."""
    final_state = env.steps[-1]
    metrics.final_money = {
        "player0": final_state[0].reward,
        "player1": final_state[1].reward,
    }
    my_reward = final_state[player_index].reward
    other_reward = final_state[1 - player_index].reward
    metrics.result = "win" if my_reward > other_reward else "loss" if my_reward < other_reward else "tie"


def collect_episode_metrics(
    env: Any,
    player_index: int,
    strategy_tag: str,
    opponent: str,
) -> EpisodeMetrics:
    """Walk a completed `env.run(...)` episode and build one player's `EpisodeMetrics`.

    Reads only `env.steps` (each entry is `[state_for_player_0, state_for_player_1]`);
    `env.logs`'s per-step alignment is not needed here because wall-clock
    stats only need the *set* of durations, not which turn each one belongs
    to -- see `_collect_turn_durations`.
    """
    metrics = EpisodeMetrics(strategy_tag=strategy_tag, opponent=opponent, player_index=player_index)
    shed_capacity = env.configuration.get("shedCapacity", 100)
    turns_per_day = env.configuration.get("turnsPerDay", 24)

    for turn in range(1, len(env.steps)):
        _accumulate_turn(metrics, env, turn, player_index, shed_capacity, turns_per_day)

    metrics.turn_durations_seconds = _collect_turn_durations(env, player_index)
    _finalize_result(metrics, env, player_index)
    return metrics


def _collect_turn_durations(env: Any, player_index: int) -> list[float]:
    """Every real per-turn `agent()` wall-clock duration for one player, in seconds.

    `env.logs` contains leading empty-list placeholder entries before real
    per-turn logging starts; filtering on truthiness sidesteps needing to
    know exactly how many placeholders there are or which env.steps index
    each real entry aligns to -- percentile/max statistics don't need order.
    """
    return [entry[player_index]["duration"] for entry in env.logs if entry]


_EMPTY_CELL = ". "
_LOCKED_CELL = "# "
_WEED_CELL = "w "


def _render_plant_cell(tile: dict[str, Any]) -> str:
    symbol = tile["crop"][0].upper()
    risk_marker = "." if tile.get("watered_today") else "!"
    return symbol + risk_marker


def _render_animal_structure_cell(tile: dict[str, Any]) -> str:
    if not tile.get("animal"):
        symbol = "c" if tile["kind"] == "COOP" else "p"
        return symbol + "."
    symbol = tile["animal"][0].upper()
    if not tile.get("fed_today"):
        return symbol + "!"
    return symbol + ("+" if tile.get("cared_today") else ".")


def _render_cell(tile: Any) -> str:
    if tile is None:
        return _EMPTY_CELL
    if tile == "LOCKED":
        return _LOCKED_CELL
    if tile.get("kind") == "WEED":
        return _WEED_CELL
    if tile.get("kind") == "PLANT":
        return _render_plant_cell(tile)
    if tile.get("kind") in ("COOP", "PASTURE"):
        return _render_animal_structure_cell(tile)
    return "? "


def render_board(farm: dict[str, Any]) -> str:
    """Render one farm's tile grid as a plain-text character map.

    Each cell is two characters: a kind symbol, then a risk/status marker.
    `.` empty, `#` locked, `w` weed, crop/animal initial with `!` meaning
    "not watered/fed today" (at risk) and `+` meaning "cared for today"
    (animals only). No GUI, no image rendering -- a printable grid is
    sufficient for the debugging this exists for
    (docs/project_plan.md Phase 1).
    """
    rows = ["".join(_render_cell(tile) for tile in row) for row in farm["tiles"]]
    return "\n".join(rows)


_DAY_SUMMARY_FIELDS = (
    "empty", "locked", "weeds", "plants_total", "plants_watered",
    "coops_total", "coops_occupied", "pastures_total", "pastures_occupied",
    "animals_fed", "animals_cared",
)


def _tally_animal_structure_tile(counts: dict[str, int], tile: dict[str, Any]) -> None:
    key_prefix = "coops" if tile["kind"] == "COOP" else "pastures"
    counts[f"{key_prefix}_total"] += 1
    if not tile.get("animal"):
        return
    counts[f"{key_prefix}_occupied"] += 1
    if tile.get("fed_today"):
        counts["animals_fed"] += 1
    if tile.get("cared_today"):
        counts["animals_cared"] += 1


def _tally_tile(counts: dict[str, int], tile: Any) -> None:
    if tile is None:
        counts["empty"] += 1
    elif tile == "LOCKED":
        counts["locked"] += 1
    elif tile.get("kind") == "WEED":
        counts["weeds"] += 1
    elif tile.get("kind") == "PLANT":
        counts["plants_total"] += 1
        if tile.get("watered_today"):
            counts["plants_watered"] += 1
    elif tile.get("kind") in ("COOP", "PASTURE"):
        _tally_animal_structure_tile(counts, tile)


def summarize_day(farm: dict[str, Any]) -> dict[str, int]:
    """Per-day tile-state counts: planted, watered, weeded, coops/pastures, animals fed."""
    counts = dict.fromkeys(_DAY_SUMMARY_FIELDS, 0)
    for row in farm["tiles"]:
        for tile in row:
            _tally_tile(counts, tile)
    return counts


def save_html_replay(env: Any, path: Path) -> None:
    """Save an HTML replay via `env.render(mode="html")`. Call at milestones only -- large file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    html = env.render(mode="html")
    path.write_text(html, encoding="utf-8")


def save_json_replay(env: Any, path: Path) -> None:
    """Save the raw episode JSON via `env.toJSON()`, for offline analysis or the visualizer."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(env.toJSON(), handle)
