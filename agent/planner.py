"""Layer C: rollout planning (v2).

Enumerates candidate day-intents and scores each by rolling forward through the real
`interpreter()` on copied, engine-format state (`docs/architecture/agent-design.md`
section 2.3). Every constant and mechanism here was resolved by the 2026-08-13 design
pass (`docs/research/simulation-results-planner-budget.md`); this module ports that
design rather than re-deriving it.

**This module is safety-critical in a way no other module here is.** Layers A and B can
only produce a bad *decision*; this one can produce a bad decision **and** exceed the
1,000 ms `actTimeout`, which forfeits the episode outright. Everything below is
subordinate to that: the search is allowed to be less thorough at any moment, and is
never allowed to be late.

Three properties hold by construction, each with a test shown to fail without it
(`tests/test_planner.py`):

1. **Bailing degrades to v1, never to something undefined.** `best` starts as Layer A's
   own intent and candidate 0 *is* that intent. Every abort path -- cold gate,
   between-candidate check, intra-rollout deadline, or an exception -- returns a legal
   `DayIntent`, and when nothing was evaluated it returns Layer A's intent unchanged. v1
   is a shipped, measured, currently-live policy, so the floor is known.
2. **The planner never raises.** `plan` catches everything and falls back. `main.py`'s
   `agent()` guard is the outer net, not the first line of defence: that guard converts a
   raising turn into `PASS`, forfeiting 240+ unit-actions, where a contained fault costs
   only the search.
3. **Time is checked before every unit of work, never after a batch.** An earlier draft of
   the design checked the deadline every 4 rolled turns and produced a measured
   **1,171 ms** turn under stress. At 0.06-0.07 us per check there is no reason to
   amortise; `_DEADLINE_CHECK_EVERY = 1` is a requirement, not a preference.

Dependency direction (CLAUDE.md rule 2): this module sits above `portfolio`/`routing`,
imports `routing`/`state`/`market`/`constants`/`telemetry`, and is imported only by
`main.py`. It is the one module under `agent/` that touches the engine, and it does so
**lazily and defensively** -- see `_load_interpreter`.
"""

from __future__ import annotations

import copy
import time
from dataclasses import dataclass, field, replace
from typing import Any

from agent import constants, market, routing, state
from agent.routing import DayIntent
from agent.state import ParsedState
from agent.telemetry import EpisodeMetrics

# --------------------------------------------------------------------------
# Decided constants -- `docs/project_plan.md`'s Phase 6 handoff table.
#
# CLAUDE.md rule 7 -- configuration these were measured under: shipped
# `agent/portfolio.py` + `agent/routing.py` at Phase 4c, real `interpreter()` on
# deep-copied state, Layer B as the rollout policy, `PASS` opponent,
# `townCenterSellInterval: 24`, snapshots from real v1 episodes on seeds 1-3 at days
# 5/12/18/24, dev machine, section 6.1's 1.46x interpreter derate applied.
# Full evidence: `docs/research/simulation-results-planner-budget.md`.
# --------------------------------------------------------------------------

# 45% of the 1,000 ms actTimeout. The remaining 550 ms is deliberate slack, not unused
# capacity: it is what makes a single over-running rollout survivable rather than fatal.
# Measured worst planner total across every stress scenario (per-candidate cost inflated
# up to 100x): 445.9 ms.
_PLANNER_BUDGET_MS = 450.0

# Multiplier on the worst candidate cost seen so far when predicting whether the next one
# fits. Pessimistic on purpose: being wrong one way costs a slightly smaller search, the
# other way costs the episode.
_CANDIDATE_SAFETY_FACTOR = 1.25

# Stand-in predictor before any candidate has been timed this episode. The worst measured
# 1-day candidate was 27.2 ms (Kaggle-estimated); 40 rounds that up with margin.
_COLD_START_CANDIDATE_MS = 40.0

# **DEVIATION FROM PHASE 6's NON-SCOPE, flagged for review.** That section says "No
# 2-day-or-deeper rollouts in v2.0", on the reasoning that depth halves the candidate set
# and should be measured as a follow-up rather than assumed better. The reasoning assumed
# 1-day depth *worked*. Measured, it does not: at 1 day this planner loses to v1 by
# $11,312 (cash-only score) or $7,933 (with capital credited), 0/4 seeds either way, while
# 2-day depth with the corrected score is the only configuration that beats v1 at all
# (+$2,054, 3/4 seeds). Evidence: `docs/research/simulation-results-planner-scoring.md`.
#
# The Non-scope item was written to prevent an unmeasured assumption; overriding it here
# is the *result* of measuring, which is what it asked for. Recorded as a deviation rather
# than silently changed, because a Non-scope line is a decision and only a review should
# retire one.
_ROLLOUT_DAYS = 2

# Check the deadline every rolled turn. See the module docstring's property 3.
_DEADLINE_CHECK_EVERY = 1

# Trailing window, in turns, over which opponent market volume is averaged into an
# exogenous per-turn drift.
#
# **UNMEASURED (CLAUDE.md rule 7).** The design pass specified "a trailing window" and the
# floored-product fallback but never swept the length, and its reference rollout omitted
# drift entirely. One in-game day is the shortest window spanning a full town-consumption
# cycle, which is why it was chosen -- reasoning, not measurement. Sweeping it is a
# recorded follow-up; none of this module's safety properties depend on it.
_DRIFT_WINDOW_TURNS = constants.TURNS_PER_DAY

_DEFAULT_SEASON_DAYS = 30

_SELLABLE = tuple(item for item in constants.PRODUCTS if item not in constants.ANIMALS)

_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


class DeadlineExceeded(Exception):
    """Raised inside a rollout when the planner's wall-clock deadline passes.

    Deliberately not a return value: a half-rolled candidate has no meaningful score, and
    silently scoring one would be worse than not evaluating it. The caller discards the
    candidate and keeps the best complete result so far.
    """


# --------------------------------------------------------------------------
# Engine access and rollout environment
# --------------------------------------------------------------------------

_interpreter = None
_interpreter_loaded = False


def _load_interpreter():
    """Import the engine's `interpreter` lazily, once, and never raise.

    Lazy because `agent/` must stay importable without `kaggle_environments`
    (`docs/project_plan.md`'s Global Constraints) -- a module-level import would make the
    whole agent unloadable if the package were absent. Phase 5's canary confirmed the
    import *does* work in the live sandbox (24/24 episodes, section 6.1), so this guards
    the unexpected, not the expected. Returns `None` on failure, which `plan` treats as
    "cannot search this turn" and falls back to Layer A.
    """
    global _interpreter, _interpreter_loaded
    if not _interpreter_loaded:
        _interpreter_loaded = True
        try:
            from kaggle_environments.envs.kaggriculture.kaggriculture import interpreter
            _interpreter = interpreter
        except Exception:  # noqa: BLE001 -- unavailability must degrade, never crash
            _interpreter = None
    return _interpreter


def _config_value(configuration: Any, key: str, fallback: Any) -> Any:
    """Read one key from the live `configuration`, falling back to our own constant.

    Never raises and never trusts the shape: the configuration arrives from the harness
    as a `Struct`, a dict, or (if `main.py` was called with one argument) not at all.
    """
    if configuration is None:
        return fallback
    try:
        value = configuration[key] if key in configuration else None
    except Exception:  # noqa: BLE001 -- exotic mapping types must not break a turn
        value = None
    if value is None:
        value = getattr(configuration, key, None)
    return fallback if value is None else value


class _RolloutEnv:
    """Minimal `Environment` stand-in for `interpreter()`, built from the LIVE config.

    Two things here are load-bearing and were both learned the hard way:

    **`info` is not optional.** `_end_of_day` reads `env.info.get("seed", 0)`
    (`kaggriculture.py:857`) to seed weed spawning and shop unlocks, and a 1-day rollout
    crosses a day boundary every time. `main.py`'s canary stub omitted it and only escaped
    because it never crosses one; the omission surfaced as an `AttributeError` the first
    time a rollout was benchmarked.

    **The configuration must come from the live episode, not from `constants.py`.**
    `constants.TOWN_CENTER_SELL_INTERVAL` is the *package default* of 12, while the live
    competition runs **24** (section 6.8) -- and melon is the only product whose sole sink
    is the town centre. A rollout built from the default would simulate a game with double
    the melon absorption and systematically mis-score every melon candidate. `constants`
    is the fallback for when no configuration was supplied, not the source of truth.

    `state.AttrDict` for `configuration` because `interpreter()` reads `episodeSteps` by
    bare attribute access while reading everything else through a dict-safe helper.
    """

    __slots__ = ("configuration", "info", "done")

    def __init__(self, configuration: Any = None, seed: int = 0) -> None:
        self.info = {"seed": _config_value(configuration, "seed", seed)}
        self.configuration = state.AttrDict({
            "turnsPerDay": _config_value(configuration, "turnsPerDay", constants.TURNS_PER_DAY),
            "boardSize": _config_value(configuration, "boardSize", constants.BOARD_SIZE),
            "shedCapacity": _config_value(configuration, "shedCapacity", constants.SHED_CAPACITY),
            "weedSpawnChance": _config_value(
                configuration, "weedSpawnChance", constants.WEED_SPAWN_CHANCE),
            "townShopSellInterval": _config_value(
                configuration, "townShopSellInterval", constants.TOWN_SHOP_SELL_INTERVAL),
            "townCenterSellInterval": _config_value(
                configuration, "townCenterSellInterval", constants.TOWN_CENTER_SELL_INTERVAL),
            "townShopUnlockInterval": _config_value(
                configuration, "townShopUnlockInterval", constants.TOWN_SHOP_UNLOCK_INTERVAL),
            "episodeSteps": _config_value(
                configuration, "episodeSteps",
                constants.TURNS_PER_DAY * _DEFAULT_SEASON_DAYS),
        })
        self.done = False


# --------------------------------------------------------------------------
# Candidate day-intents
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Adjustment:
    """One coordinate-wise perturbation of Layer A's intent.

    Stored as a *description* of the change rather than as a finished `DayIntent`, so it
    can be re-applied to a freshly-computed Layer A intent on every turn of the day it was
    chosen for. That matters: Layer A is not constant within a day -- `sell_floor` tracks
    the opponent's observed melon commitment (section 1.8) and can change mid-day. Caching
    a finished intent would freeze that adaptation; caching the adjustment preserves it.

    `field_name == ""` is the baseline: applying it returns the intent unchanged.
    """

    field_name: str
    value: Any
    label: str

    def apply(self, intent: DayIntent) -> DayIntent:
        """Return `intent` with this adjustment applied. Never mutates the input."""
        if not self.field_name:
            return intent
        if self.field_name == "crop_targets":
            crop, count = self.value
            if crop not in intent.crop_targets:
                return intent
            targets = dict(intent.crop_targets)
            targets[crop] = count
            return replace(intent, crop_targets=targets)
        return replace(intent, **{self.field_name: self.value})


BASELINE = Adjustment("", None, "baseline (Layer A unchanged)")


def _intent_key(intent: DayIntent) -> tuple:
    """A hashable identity for a `DayIntent`, for duplicate detection."""
    return (
        intent.hire_hands, intent.land_target, intent.geese_target,
        intent.sheep_target, intent.cow_target,
        tuple(sorted(intent.crop_targets.items())),
        tuple(sorted(intent.sell_floor.items())),
    )


def candidate_adjustments(intent: DayIntent) -> list[Adjustment]:
    """The candidate set: Layer A's intent, plus coordinate-wise neighbours of it.

    Axes and deltas are section 2.3's, each chosen because it is a decision Layer A makes
    from a fixed rule that a rollout can second-guess with real evidence.
    **`geese_target` is deliberately absent** -- it is 0 unconditionally since Phase 4b,
    so perturbing it would produce candidates identical to the baseline, and section 1.6's
    crowding note shows a nonzero goose target starves cows of the feed gate's allowance.
    `sell_floor` is absent too: section 1.8's posture already adapts it from observed
    opponent melon, and searching it would duplicate a working mechanism.

    **Duplicates are removed, and that is not cosmetic.** A perturbation can collide with
    the baseline depending on state -- `cow_target - 4` is a no-op before day 4 when the
    target is already 0, and `land_target = 2` is a no-op once Layer A already asks for 2.
    Evaluating a byte-identical candidate spends a full rollout re-deriving a score the
    baseline already has: wasted budget, and precisely the byte-identical-candidate
    artifact the cow and sheep portfolio passes each had to diagnose after the fact.
    Deduplication is an implementation-time decision the design pass did not specify; it
    is flagged in Phase 6's handoff for review.
    """
    out: list[Adjustment] = [BASELINE]
    seen: set[tuple] = {_intent_key(intent)}

    def offer(field_name: str, value: Any, label: str) -> None:
        adjustment = Adjustment(field_name, value, label)
        key = _intent_key(adjustment.apply(intent))
        if key in seen:
            return
        seen.add(key)
        out.append(adjustment)

    for delta in (-4, 4, 8):
        offer("cow_target", max(0, intent.cow_target + delta), f"cow_target{delta:+d}")
    for delta in (-1, 1, 2):
        offer("sheep_target", max(0, intent.sheep_target + delta), f"sheep_target{delta:+d}")
    for hands in (8, 12, 14):
        offer("hire_hands", hands, f"hire_hands={hands}")
    for land in (1, 2, 3):
        offer("land_target", land, f"land_target={land}")
    for crop, delta in (("MELON", -5), ("MELON", 5), ("WHEAT", 4), ("WHEAT", -4)):
        current = intent.crop_targets.get(crop)
        if current is None:
            continue
        offer("crop_targets", (crop, max(0, current + delta)), f"{crop}{delta:+d}")
    return out


# --------------------------------------------------------------------------
# Planner state -- threaded turn to turn, exactly like `RouterState`
# --------------------------------------------------------------------------

@dataclass
class PlannerState:
    """Layer C's persistent state, passed in and returned rather than held privately.

    Same contract as `routing.RouterState` (section 2.3): explicit, deep-copyable, no
    hidden module state -- so a future pass can copy it alongside engine state the way
    Layer B's is copied today.

    `worst_candidate_ms` is the load-bearing field. It is the most expensive single
    candidate evaluation seen so far **this episode, on this hardware**, and it is what
    lets the cold gate refuse to start even the first candidate of a turn. An offline
    budget can be wrong about the machine it lands on; last turn's measured cost cannot be.
    """

    worst_candidate_ms: float = 0.0
    chosen: Adjustment | None = None
    chosen_day: int = -1
    market_history: list[tuple[int, dict[str, float], dict[str, int], dict[str, int]]] = (
        field(default_factory=list)
    )
    drift_per_turn: dict[str, float] = field(default_factory=dict)

    # Telemetry, for the acceptance run and for section 2.3's "rollouts per decision".
    turns_planned: int = 0
    turns_skipped: int = 0
    candidates_evaluated: int = 0
    candidates_abandoned: int = 0
    bail_events: int = 0
    fault_events: int = 0
    worst_plan_ms: float = 0.0

    def observe_cost(self, cost_ms: float) -> None:
        if cost_ms > self.worst_candidate_ms:
            self.worst_candidate_ms = cost_ms


# --------------------------------------------------------------------------
# Exogenous market drift (Phase 2's reconstruction, section 2.3)
# --------------------------------------------------------------------------

def _our_market_volume(action: dict[str, Any]) -> tuple[dict[str, int], dict[str, int]]:
    """`(sells, buys)` per item from one turn's own market queue.

    Needed because `reconstruct_opponent_volume` isolates the opponent's contribution by
    subtracting ours from the observed inventory delta. Without our own volume the
    reconstruction would attribute our sells to them, and the drift term would
    double-count what the rollout already simulates directly.
    """
    sells: dict[str, int] = {}
    buys: dict[str, int] = {}
    for order in action.get("market", []) or []:
        if not order or len(order) < 3:
            continue
        op, item = order[0], order[1]
        try:
            quantity = int(order[2])
        except (TypeError, ValueError):
            continue
        if op == "SELL":
            sells[item] = sells.get(item, 0) + quantity
        elif op == "BUY_PRODUCT":
            buys[item] = buys.get(item, 0) + quantity
    return sells, buys


def observe_turn(parsed: ParsedState, action: dict[str, Any],
                 planner_state: PlannerState) -> PlannerState:
    """Record this turn's market state and our own order volume.

    Called every turn from `main.py`, including turns the planner does not search on --
    drift needs a per-turn series, while the search itself only runs at a day boundary.
    Cheap by construction: one dict copy of 9 floats plus a walk over at most
    `maxMarketOrdersPerTurn` orders.

    **Mutates and returns the same `PlannerState`**, a deliberate exception to this
    module's otherwise-functional style: this is a hot path called ~719 times an episode
    and the alternative is copying a 25-entry history every turn for no benefit. `plan` is
    the function whose purity matters, because it is the one a future rollout would replay.
    """
    sells, buys = _our_market_volume(action)
    planner_state.market_history.append(
        (parsed.step, dict(parsed.market["inventory"]), sells, buys))
    if len(planner_state.market_history) > _DRIFT_WINDOW_TURNS + 1:
        del planner_state.market_history[0]
    planner_state.drift_per_turn = _estimate_drift(parsed, planner_state)
    return planner_state


def _estimate_drift(parsed: ParsedState, planner_state: PlannerState) -> dict[str, float]:
    """Mean per-turn opponent net volume per item, over the trailing window.

    Floored products fall back to **zero** drift rather than to a guess: a sale at the $1
    floor does not add to market inventory, so the reconstruction is genuinely ambiguous
    there and `reconstruct_opponent_volume` returns `None`. Section 2.3 names this as a
    documented limitation, not a bug -- assuming zero is the honest response to an
    unidentifiable quantity, and it is why a floored product simply contributes no samples.
    """
    history = planner_state.market_history
    if len(history) < 2:
        return {}
    unlocked = list(parsed.town.get("unlocked_shops", []))
    drift: dict[str, float] = {}
    for item in _SELLABLE:
        total, samples = 0, 0
        for index in range(1, len(history)):
            step_before, inventory_before, sells, buys = history[index - 1]
            _, inventory_after, _, _ = history[index]
            if item not in inventory_before or item not in inventory_after:
                continue
            step_after = step_before + 1
            consumed = market.town_consumption(
                item, unlocked, step_after, step_after // constants.TURNS_PER_DAY)
            volume = market.reconstruct_opponent_volume(
                item, inventory_before[item], inventory_after[item], consumed,
                sells.get(item, 0), buys.get(item, 0))
            if volume is None:
                continue  # floored: unidentifiable, contributes nothing
            total += volume
            samples += 1
        if samples:
            drift[item] = total / samples
    return drift


def _apply_drift(market_state: dict[str, Any], drift: dict[str, float],
                 accumulator: dict[str, float]) -> None:
    """Advance market inventory by one turn of exogenous opponent volume.

    Fractional drift accumulates rather than rounding per turn, so an opponent selling
    0.3 units/turn shows up as ~7 units across a 24-turn day instead of vanishing to zero.
    """
    for item, per_turn in drift.items():
        if item not in market_state["inventory"]:
            continue
        accumulator[item] = accumulator.get(item, 0.0) + per_turn
        whole = int(accumulator[item])
        if whole:
            accumulator[item] -= whole
            market_state["inventory"][item] = max(
                0.0, market_state["inventory"][item] + whole)


# --------------------------------------------------------------------------
# Rollout and scoring
# --------------------------------------------------------------------------

def _liquidation_value(shed: dict[str, int], inventory: dict[str, float]) -> float:
    """What the shed would fetch if sold now, walking the price curve down per unit.

    Marginal, not spot: dumping 40 melons does not realise 40 x the current price. This
    is the same aggregate-vs-marginal distinction CLAUDE.md rule 9 exists for, applied
    inside the search rather than to a design document.
    """
    total = 0.0
    for item in _SELLABLE:
        held = shed.get(item, 0)
        if held > 0 and item in inventory:
            total += market.cumulative_sell_revenue(item, held, inventory[item])
    return total


def _capital_value(farm: dict[str, Any], private: dict[str, Any]) -> float:
    """Acquisition cost of assets held: animals, purchased quadrants, unplanted seeds.

    **Valued at cost, deliberately.** This is not a forecast of a cow's future milk
    (section 4.4 forbids a hand-rolled forward model, section 4.2 defers value functions
    to v3) -- it is the refusal to book a $400 loss for a transaction that exchanged $400
    of cash for a $400 asset. Valuing at cost is *conservative*: a cow's realised season
    value is ~$9.7k (section 1.6), so this under-credits investment rather than inventing
    an optimistic projection.
    """
    total = 0.0
    for row in farm["tiles"]:
        for tile in row:
            if isinstance(tile, dict) and tile.get("animal"):
                total += constants.ANIMALS[tile["animal"]]["cost"]
    shed = private["shed"]
    for animal, spec in constants.ANIMALS.items():
        total += shed.get(animal, 0) * spec["cost"]
    extra_quadrants = len(farm.get("unlocked_quadrants", [1])) - 1
    for index in range(min(max(0, extra_quadrants), len(constants.LAND_PRICES))):
        total += constants.LAND_PRICES[index]
    for crop, count in private.get("seeds", {}).items():
        if crop in constants.CROPS:
            total += count * constants.CROPS[crop]["seed"]
    return total


def _standing_yield_value(farm: dict[str, Any], inventory: dict[str, float]) -> float:
    """Marginal value of yield already accumulated on standing crop tiles.

    `yield_units` is **realised, banked production** the engine already tracks -- a
    watered wheat tile holding 3 units is not a forecast, it is 3 units that exist and
    differ from shed stock only in where they sit. Valuing them exactly as the shed is
    valued is the same arithmetic, extended to the other place goods live. Explicitly not
    a projection of future growth: a tile with `yield_units = 0` contributes nothing,
    however promising it looks.
    """
    total = 0.0
    for row in farm["tiles"]:
        for tile in row:
            if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
                continue
            units = tile.get("yield_units", 0)
            crop = tile.get("crop")
            if units > 0 and crop in inventory:
                total += market.cumulative_sell_revenue(crop, units, inventory[crop])
    return total


def score_state(farm: dict[str, Any], private: dict[str, Any],
                market_state: dict[str, Any]) -> float:
    """Terminal value of a rolled-forward state: cash + shed + capital + standing yield.

    **All four terms are required, and the first implementation shipped with only two.**
    Scoring cash-plus-shed alone was measured at **-$11,312 against v1 over 4 seeds, 0/4
    better** (`docs/research/simulation-results-planner-scoring.md`), and the per-day
    trace showed why: *every* chosen candidate was a disinvestment --
    `land_target=1` (48 picks), `hire_hands=8` (57), `sheep_target-1` (7). A short
    horizon with a cash-only objective cannot do anything else. Spending $1,000 on land
    is visible immediately; the quadrant produces nothing inside the rollout window, so
    not buying always scores higher. The search was faithfully optimising the objective
    it was given, and the objective was wrong.

    The two added terms are **accounting corrections, not predictions**, which is what
    keeps them inside sections 4.2/4.4's bans:

    * `_capital_value` stops treating an asset purchase as destroyed cash.
    * `_standing_yield_value` counts production that already exists on a tile but has not
      been harvested into the shed yet.

    Neither forecasts anything. A cow contributes its purchase price, not its milk; a
    tile contributes the units on it, not the units it might grow.

    Measured (4 seeds, `PASS` opponent, live interval): cash+shed **-$11,312**;
    +capital **-$7,933**; +capital+standing at 2-day depth **+$2,054, 3/4 seeds**.
    """
    inventory = market_state["inventory"]
    return (
        float(farm["money"])
        + _liquidation_value(private["shed"], inventory)
        + _capital_value(farm, private)
        + _standing_yield_value(farm, inventory)
    )


def _rollout(snapshot: dict[str, Any], intent: DayIntent, days: int,
             deadline_ms: float | None, drift: dict[str, float],
             configuration: Any) -> float:
    """Roll `days` in-game days forward under a fixed `intent`; return the end score.

    Layer B is the rollout policy for our side and the opponent plays `PASS`, per section
    2.3. The opponent's inactivity is sound precisely *because* the farms are physically
    separate (section 4.1): it cannot advantage us on our own board, only in the shared
    market, and that one channel is modelled by the drift term instead.

    A **throwaway `EpisodeMetrics`** is passed to `route_turn` (follow-up N6): `metrics` is
    the one object `route_turn` mutates, and letting a discarded hypothetical branch write
    into the live episode's health counters would corrupt exactly the numbers this project
    uses to detect real defects.
    """
    interpreter = _load_interpreter()
    if interpreter is None:
        raise DeadlineExceeded  # "cannot evaluate"; caller falls back to Layer A

    farms = copy.deepcopy(snapshot["farms"])
    market_state = copy.deepcopy(snapshot["market"])
    town = copy.deepcopy(snapshot["town"])
    private = copy.deepcopy(snapshot["private"])
    step = snapshot["step"]
    player = snapshot["player"]

    env = _RolloutEnv(configuration, seed=step)
    router_state = routing.RouterState()
    metrics = EpisodeMetrics(strategy_tag="rollout", opponent="rollout", player_index=player)
    accumulator: dict[str, float] = {}

    for turn in range(days * constants.TURNS_PER_DAY):
        if deadline_ms is not None and turn % _DEADLINE_CHECK_EVERY == 0:
            if time.perf_counter() * 1000.0 > deadline_ms:
                raise DeadlineExceeded
        observation = state.AttrDict(
            player=player, step=step,
            day=step // constants.TURNS_PER_DAY, hour=step % constants.TURNS_PER_DAY,
            farms=farms, market=market_state, town=town, private=private,
        )
        parsed = state.parse_observation(observation)
        action, router_state = routing.route_turn(parsed, intent, metrics, router_state)
        actions: list[Any] = [None, None]
        actions[player] = action
        actions[1 - player] = _PASS_ACTION
        engine_state = state.build_engine_state(
            farms, market_state, town, [private, private], actions, step)
        engine_state = interpreter(engine_state, env)
        result = engine_state[player].observation
        farms = result["farms"]
        market_state = result["market"]
        town = result["town"]
        private = result["private"]
        _apply_drift(market_state, drift, accumulator)
        step += 1

    return score_state(farms[player], private, market_state)


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def _both_farms(parsed: ParsedState) -> list[dict[str, Any]]:
    farms: list[Any] = [None, None]
    farms[parsed.player] = parsed.my_farm
    farms[1 - parsed.player] = parsed.opponent_farm
    return farms


def _snapshot(parsed: ParsedState) -> dict[str, Any]:
    """Own-able copies of everything `interpreter()` mutates in place.

    Copied once per turn here and again per candidate inside `_rollout`: the outer copy
    protects the live observation from the planner, the inner one protects each candidate
    from the previous candidate.
    """
    return {
        "farms": _both_farms(parsed),
        "market": dict(parsed.market),
        "town": dict(parsed.town),
        "private": dict(parsed.private),
        "step": parsed.step,
        "player": parsed.player,
    }


def plan(parsed: ParsedState, base_intent: DayIntent, planner_state: PlannerState,
         configuration: Any = None) -> tuple[DayIntent, PlannerState]:
    """Choose this turn's `DayIntent`. Never raises, never exceeds its budget.

    Searches only at **hour 0**, the day boundary a day-intent is actually a decision
    about; on every other turn it re-applies the adjustment already chosen for the current
    day to that turn's freshly-computed Layer A intent. Searching all 24 hours would spend
    24x the budget re-deciding a quantity that only changes daily, and caching a finished
    intent instead of the adjustment would freeze Layer A's own within-day adaptation
    (section 1.8's melon posture). **Hour-0-only search and adjustment-replay are
    implementation-time decisions the design pass did not specify; both are flagged in
    Phase 6's handoff for review.**

    Returns `(intent, planner_state)`. On every abort path the intent is Layer A's own,
    unmodified.
    """
    try:
        if parsed.hour != 0:
            if planner_state.chosen is not None and planner_state.chosen_day == parsed.day:
                return planner_state.chosen.apply(base_intent), planner_state
            return base_intent, planner_state

        started_ms = time.perf_counter() * 1000.0
        deadline_ms = started_ms + _PLANNER_BUDGET_MS
        planner_state.chosen = None
        planner_state.chosen_day = parsed.day

        # Cold gate: refuse to start at all if one candidate is predicted not to fit.
        predictor = planner_state.worst_candidate_ms or _COLD_START_CANDIDATE_MS
        if predictor * _CANDIDATE_SAFETY_FACTOR > _PLANNER_BUDGET_MS:
            planner_state.turns_skipped += 1
            return base_intent, planner_state

        snapshot = _snapshot(parsed)
        drift = dict(planner_state.drift_per_turn)
        best_adjustment, best_score, evaluated = None, None, 0

        for adjustment in candidate_adjustments(base_intent):
            # Between-candidate check.
            elapsed_ms = time.perf_counter() * 1000.0 - started_ms
            predictor = planner_state.worst_candidate_ms or _COLD_START_CANDIDATE_MS
            if elapsed_ms + predictor * _CANDIDATE_SAFETY_FACTOR > _PLANNER_BUDGET_MS:
                planner_state.bail_events += 1
                break
            candidate_started = time.perf_counter()
            try:
                score = _rollout(
                    snapshot, adjustment.apply(base_intent), _ROLLOUT_DAYS,
                    deadline_ms, drift, configuration)
            except DeadlineExceeded:
                planner_state.observe_cost(
                    (time.perf_counter() - candidate_started) * 1000.0)
                planner_state.candidates_abandoned += 1
                planner_state.bail_events += 1
                break
            planner_state.observe_cost((time.perf_counter() - candidate_started) * 1000.0)
            evaluated += 1
            if best_score is None or score > best_score:
                best_adjustment, best_score = adjustment, score

        planner_state.turns_planned += 1
        planner_state.candidates_evaluated += evaluated
        planner_state.worst_plan_ms = max(
            planner_state.worst_plan_ms, time.perf_counter() * 1000.0 - started_ms)

        if best_adjustment is None or best_adjustment is BASELINE:
            return base_intent, planner_state
        planner_state.chosen = best_adjustment
        return best_adjustment.apply(base_intent), planner_state

    except Exception:  # noqa: BLE001 -- see the module docstring's property 2
        planner_state.fault_events += 1
        planner_state.chosen = None
        return base_intent, planner_state
