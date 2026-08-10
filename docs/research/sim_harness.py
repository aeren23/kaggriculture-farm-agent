"""Shared simulation harness for resolving Phase 3's open design questions.

=============================================================================
SUPERSEDED FOR NEW WORK (2026-08-09). Read this before reusing anything here.
=============================================================================

The router in this file (`SimPolicy`, `scan_tasks`, `_pick_task`, `assign_zones`,
`task_still_valid`, `run_episode`) is a Phase 3 *prototype*, written before
`agent/routing.py` existed. It has since diverged from the shipped Layer B on
every point Phase 3's review found and fixed:

    constant / structure     here    shipped in agent/routing.py
    ---------------------    ----    ---------------------------
    _PICKUP_BATCH               6    1
    _FEED_DAYS_BUFFER           2    3
    _LAST_PLANTING_HOUR        18    9
    _TIER_ORDER          no DELIVER  has DELIVER (section 2.2 step 5)

The missing DELIVER tier was blocker B2: harvested goods stranded in unit
inventories while animals starved beside them. Measuring a new policy question
against this router would measure a Layer B that is not shipping -- a worse
validity failure than the 88/100 invalid grid documented in
`simulation-results.md`.

**New experiments must drive `agent.routing.route_turn` directly**, varying the
`DayIntent` handed to it. See `sim_phase4_portfolio.py` for that pattern; it is
also strictly more useful, because `DayIntent` is Layer A's real output type, so
a winning candidate transfers straight into `agent/portfolio.py`.

Still safe to reuse from this file -- all policy-independent measurement:
    self_check() / _goose_units_over_season()   section 1.4 ground truth (27 / 56)
    asset_counts(farm)                          board census
    coverage(farm)                              fraction of care obligations met

This file is kept unchanged below so Phase 3's recorded results stay reproducible.
=============================================================================

**This is research tooling, not production code.** It lives under `docs/research/`
deliberately: nothing in `agent/` imports it, and it is not collected by pytest
(`sim_*.py` does not match `test_*.py`). The routers here are throwaway prototypes
built to *measure* a design decision -- `agent/routing.py` is a separate, later
deliverable that may reuse the findings without reusing this code.

It drives the real `kaggle_environments` kaggriculture engine and emits unit actions
through `agent/actions.py`'s real guards, so the simulation exercises actual guard
behaviour and counts actual guard trips rather than an idealised model.

Run the experiments, not this file:
    uv run python docs/research/sim_opening_build_order.py
    uv run python docs/research/sim_routing_layout.py

Two policy properties are *shared correctness floors*, deliberately identical across
every opening candidate so they can't become an accidental differentiator:
  - feed safety: keep >= 2 days of goose wheat in the shed, buying from market if
    own production is short. Without this, candidates die of animal starvation and
    the comparison measures nothing.
  - one unit per task, with persistent assignments across turns. Without this every
    unit stampedes the same task and ~2/3 of all actions are spent walking.
"""

from __future__ import annotations

import os
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Callable

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture.kaggriculture import (  # noqa: E402
    _apply_unit_action, _daily_refresh_animals, _new_animal, _new_farm, _new_private,
    _shed_access_tiles,
)

from agent import actions, constants, market  # noqa: E402
from agent.telemetry import EpisodeMetrics, _count_animals_lost, _count_plants_lost  # noqa: E402

_MOVES = {"NORTH": (0, -1), "SOUTH": (0, 1), "EAST": (1, 0), "WEST": (-1, 0)}

# WHEAT/EGG/CARROT glut curves are flat enough to dump without sizing (section 1.3).
_UNCAPPED_SELL = {"EGG", "WHEAT", "CARROT"}
# Steep above_target goods: sized against a price floor instead of dumped.
_CAPPED_SELL_FLOOR = {"MELON": 120, "WOOL": 100, "FERTILIZER": 40, "MILK": 80}

_SEASON_DAYS = 30
_DELIVERY_BUFFER_DAYS = 2
_LAST_PLANTING_HOUR = 18   # section 2.2: never plant a tile the unit cannot also water today
_LIQUIDATION_DAY = 25      # section 2.5: front-run the opponent's forced dump
_FEED_DAYS_BUFFER = 2
_PICKUP_BATCH = 6

# Priority order from agent-design.md section 2.2. Loss-avoidance outranks value capture.
# PLANT is a *first-class assignable tier*, not a fallback: when it was only reachable
# after every care task was exhausted, daily animal chores starved it completely and
# the board sat at 88 empty tiles with 66 unused seeds by day 18.
_TIER_ORDER = ("FEED", "WATER", "CARE", "HARVEST", "COLLECT_FERTILIZER", "DIG", "BUILD", "PLANT")

# A fraction of the crew works growth first. Without this reservation, ~20 geese
# generate ~70 chores/day which saturate 11 units until roughly hour 18, planting
# never gets assigned at all, and the farm freezes at "animals and bare dirt" --
# measured: PLANT fired 0 times across a whole season. Animal care is still never
# skipped; growers just pick it up only after growth work is exhausted.
_GROWER_TIER_ORDER = ("WATER", "BUILD", "PLANT", "HARVEST", "DIG", "FEED", "CARE", "COLLECT_FERTILIZER")
_GROWER_SHARE = 0.35

# Cap on simultaneously growing crop tiles, so planting never outruns the crew's
# ability to water it -- an unwatered plant is a dead plant, not a delayed one.
_CROP_TILES_PER_UNIT = 4


# --------------------------------------------------------------------------
# Board reading helpers
# --------------------------------------------------------------------------

def _tiles(farm: dict) -> list[list[Any]]:
    return farm["tiles"]


def _unit_positions(farm: dict) -> list[list[int]]:
    return [list(farm["farmer"])] + [list(p) for p in farm["hands"]]


def _manhattan(a: Any, b: Any) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _step_toward(pos: list[int], target: Any, board_size: int) -> list[str] | None:
    dx, dy = target[0] - pos[0], target[1] - pos[1]
    if dx == 0 and dy == 0:
        return None
    if abs(dx) >= abs(dy) and dx != 0:
        op = "EAST" if dx > 0 else "WEST"
    else:
        op = "SOUTH" if dy > 0 else "NORTH"
    delta = _MOVES[op]
    nx, ny = pos[0] + delta[0], pos[1] + delta[1]
    if not (0 <= nx < board_size and 0 <= ny < board_size):
        return None
    return [op]


def _is_animal(tile: Any) -> bool:
    return isinstance(tile, dict) and bool(tile.get("animal"))


def _is_plant(tile: Any) -> bool:
    return isinstance(tile, dict) and tile.get("kind") == "PLANT"


def _tile_at(farm: dict, xy: Any) -> Any:
    return _tiles(farm)[xy[1]][xy[0]]


def scan_tasks(farm: dict, day: int) -> dict[str, list[tuple[int, int]]]:
    """Bucket every tile needing attention into its priority tier.

    Computed once per turn and shared by every unit -- with 11 units and 100
    tiles, rescanning per unit would be ~1,100 inspections instead of ~100.
    """
    tasks: dict[str, list[tuple[int, int]]] = {tier: [] for tier in _TIER_ORDER}
    board_size = len(_tiles(farm))
    centre = _shed_centre(board_size)
    for y, row in enumerate(_tiles(farm)):
        for x, tile in enumerate(row):
            xy = (x, y)
            if tile is None:
                tasks["PLANT"].append(xy)
                tasks["BUILD"].append(xy)
            elif tile == "LOCKED":
                continue
            elif tile.get("kind") == "WEED":
                tasks["DIG"].append(xy)
            elif _is_plant(tile):
                if not tile.get("watered_today"):
                    tasks["WATER"].append(xy)
                if tile.get("yield_units", 0) > 0 and actions.is_mature_plant(tile, day):
                    tasks["HARVEST"].append(xy)
            elif _is_animal(tile):
                if not tile.get("fed_today"):
                    tasks["FEED"].append(xy)
                if not tile.get("cared_today"):
                    tasks["CARE"].append(xy)
                if tile.get("yield_units", 0) > 0:
                    tasks["HARVEST"].append(xy)
                if tile.get("fertilizer_available"):
                    tasks["COLLECT_FERTILIZER"].append(xy)
    # Structures go closest-to-shed first: every feed/care/harvest visit starts from
    # the shed side of the board, and wheat pickups must round-trip there. Crops fill
    # outward from whatever is left. Experiment 2 tests whether this is actually right.
    tasks["BUILD"].sort(key=lambda xy: _manhattan(xy, centre))
    return tasks


def _shed_centre(board_size: int) -> tuple[int, int]:
    half = board_size // 2
    return (half - 1, half - 1)


def task_still_valid(farm: dict, op: str, xy: Any, day: int) -> bool:
    """Whether a previously-assigned task still needs doing. Drives assignment persistence."""
    tile = _tile_at(farm, xy)
    if op == "FEED":
        return _is_animal(tile) and not tile.get("fed_today")
    if op == "CARE":
        return _is_animal(tile) and not tile.get("cared_today")
    if op == "COLLECT_FERTILIZER":
        return _is_animal(tile) and bool(tile.get("fertilizer_available"))
    if op == "WATER":
        return _is_plant(tile) and not tile.get("watered_today")
    if op == "HARVEST":
        if not isinstance(tile, dict) or tile.get("yield_units", 0) <= 0:
            return False
        return actions.is_mature_plant(tile, day) if _is_plant(tile) else _is_animal(tile)
    if op == "DIG":
        return isinstance(tile, dict) and tile.get("kind") == "WEED"
    if op in ("PLANT", "BUILD"):
        return tile is None
    return False


# --------------------------------------------------------------------------
# Routers
# --------------------------------------------------------------------------

def assign_zones(unit_positions: list[list[int]], tasks: dict[str, list[tuple[int, int]]]) -> list[set]:
    """Partition task tiles among units by proximity, once per day (router option 2).

    Each unit then works only its own zone, which stops two units crossing the
    board past each other -- greedy-nearest's characteristic failure when several
    units re-decide independently.
    """
    zones: list[set] = [set() for _ in unit_positions]
    if not unit_positions:
        return zones
    for tier in _TIER_ORDER:
        for xy in tasks.get(tier, []):
            distances = [_manhattan(xy, up) for up in unit_positions]
            zones[distances.index(min(distances))].add(xy)
    return zones


def _pick_task(
    pos: list[int],
    tasks: dict[str, list[tuple[int, int]]],
    taken: set,
    can_feed: bool,
    can_plant: bool,
    can_build: bool,
    zone: set | None,
    tier_order: tuple[str, ...] = _TIER_ORDER,
) -> tuple[str, tuple[int, int]] | None:
    """Nearest unclaimed task in the highest non-empty priority tier.

    `zone` restricts the search when the zone router is active; it falls back to
    the global board once the unit's own zone is exhausted, so a unit never idles
    while work remains elsewhere. `BUILD` is the one tier not chosen by proximity
    to the unit -- its list is pre-sorted shed-outward so structures cluster.
    """
    allowed = {"FEED": can_feed, "PLANT": can_plant, "BUILD": can_build}
    for restrict in (True, False):
        if restrict and zone is None:
            continue
        for tier in tier_order:
            if not allowed.get(tier, True):
                continue
            candidates = tasks.get(tier, [])
            if tier == "BUILD":
                for xy in candidates:
                    if xy not in taken:
                        return tier, xy
                continue
            best, best_d = None, None
            for xy in candidates:
                if xy in taken:
                    continue
                if restrict and zone is not None and xy not in zone:
                    continue
                d = _manhattan(pos, xy)
                if best_d is None or d < best_d:
                    best, best_d = xy, d
            if best is not None:
                return tier, best
        if zone is None:
            break
    return None


# --------------------------------------------------------------------------
# Opening plans
# --------------------------------------------------------------------------

@dataclass
class OpeningPlan:
    """A candidate Day 0-14 opening.

    `buy_schedule` maps day -> market orders attempted once on that day.
    `crop_mix` is the planting preference order while filling empty tiles.
    """

    name: str
    description: str
    buy_schedule: dict[int, list[tuple[str, str, int]]]
    crop_mix: list[str]


def _geese(n: int) -> list[tuple[str, str, int]]:
    return [("BUY_ANIMAL", "GOOSE", n)]


def _seed(crop: str, n: int) -> list[tuple[str, str, int]]:
    return [("BUY_SEED", crop, n)]


OPENING_CANDIDATES: dict[str, OpeningPlan] = {
    "A_goose_rush": OpeningPlan(
        name="A: Goose rush",
        description="8 geese on day 0 ($2,400); remainder to wheat seed. Max early egg compounding.",
        buy_schedule={
            0: _geese(8) + _seed("WHEAT", 14),
            2: _seed("WHEAT", 8),
            4: _seed("WHEAT", 6) + _seed("MELON", 6),
            6: _geese(2) + _seed("MELON", 6),
            8: _geese(2),
            10: _geese(3),
            12: _geese(3),
        },
        crop_mix=["WHEAT", "MELON"],
    ),
    "B_cash_crop_first": OpeningPlan(
        name="B: Cash-crop first",
        description="25 carrot/wheat seeds day 0; geese funded from crop revenue from ~day 4.",
        buy_schedule={
            0: _seed("CARROT", 18) + _seed("WHEAT", 10),
            2: _seed("CARROT", 12) + _seed("WHEAT", 10),
            4: _geese(3) + _seed("WHEAT", 8),
            6: _geese(3) + _seed("MELON", 6),
            8: _geese(4) + _seed("MELON", 6),
            10: _geese(4),
            12: _geese(4),
        },
        crop_mix=["CARROT", "WHEAT", "MELON"],
    ),
    "C_land_first": OpeningPlan(
        name="C: Land first",
        description="BUY_LAND day 0 ($1,000) for 50 tiles, then cash-crop the bigger board.",
        buy_schedule={
            0: [("BUY_LAND", "", 1)] + _seed("CARROT", 14) + _seed("WHEAT", 12),
            2: _seed("WHEAT", 12) + _seed("CARROT", 8),
            4: _geese(3) + _seed("MELON", 6),
            6: _geese(3) + _seed("MELON", 6),
            8: _geese(4),
            10: _geese(4) + [("BUY_LAND", "", 1)],
            12: _geese(4),
        },
        crop_mix=["WHEAT", "CARROT", "MELON"],
    ),
    "D_balanced": OpeningPlan(
        name="D: Balanced hybrid",
        description="4 geese + wheat feed + carrot cash on day 0, scaling geese as wheat lands.",
        buy_schedule={
            0: _geese(4) + _seed("WHEAT", 12) + _seed("CARROT", 8),
            2: _geese(2) + _seed("WHEAT", 8),
            4: _geese(2) + _seed("MELON", 6) + _seed("WHEAT", 6),
            6: _geese(3) + _seed("MELON", 6),
            8: _geese(3),
            10: _geese(3),
            12: _geese(3),
        },
        crop_mix=["WHEAT", "MELON", "CARROT"],
    ),
    "E_melon_first": OpeningPlan(
        name="E: Melon first",
        description="15 melon seeds day 0 ($1,200) to win the 10-day lead-time race; geese after.",
        buy_schedule={
            0: _seed("MELON", 15) + _geese(4) + _seed("WHEAT", 10),
            2: _seed("WHEAT", 10),
            4: _geese(2) + _seed("WHEAT", 6),
            6: _geese(3),
            8: _geese(3),
            10: _geese(3),
            12: _geese(4),
        },
        crop_mix=["MELON", "WHEAT", "CARROT"],
    ),
}


# --------------------------------------------------------------------------
# Stats
# --------------------------------------------------------------------------

@dataclass
class SimStats:
    walk_actions: int = 0
    work_actions: int = 0
    idle_actions: int = 0
    router_seconds: float = 0.0
    router_calls: int = 0
    coverage_samples: list[float] = field(default_factory=list)

    def _total(self) -> int:
        return self.walk_actions + self.work_actions + self.idle_actions

    def walk_fraction(self) -> float:
        return self.walk_actions / self._total() if self._total() else 0.0

    def idle_fraction(self) -> float:
        return self.idle_actions / self._total() if self._total() else 0.0

    def router_ms_per_turn(self) -> float:
        return (self.router_seconds / self.router_calls * 1000) if self.router_calls else 0.0

    def mean_coverage(self) -> float:
        return sum(self.coverage_samples) / len(self.coverage_samples) if self.coverage_samples else 1.0


# --------------------------------------------------------------------------
# Policy
# --------------------------------------------------------------------------

class SimPolicy:
    """Opening plan (days 0-14) + a shared steady-state policy (day 15+), one router.

    The steady-state half is identical across every opening candidate, so any
    difference in final banked money is attributable to the opening alone.
    """

    def __init__(self, opening: OpeningPlan | None, router: str = "greedy", n_hands: int = 10):
        self.opening = opening
        self.router = router
        self.n_hands = n_hands
        self.metrics = EpisodeMetrics(
            strategy_tag=opening.name if opening else "steady", opponent="?", player_index=0
        )
        self.stats = SimStats()
        self._bought_days: set[int] = set()
        self._assignments: dict[int, tuple[str, tuple[int, int]]] = {}
        self._zones: list[set] = []
        self._zone_day = -1

    # -- market side ----------------------------------------------------

    def _hire_orders(self, farm: dict, hour: int) -> list[list[str]]:
        if hour != 0:
            return []
        want = max(0, self.n_hands - farm.get("hires_today", 0))
        return [["HIRE"] for _ in range(min(want, constants.MAX_MARKET_ORDERS_PER_TURN))]

    def _feed_safety_orders(self, obs: Any, farm: dict, shed: dict) -> list[list[str]]:
        """Shared correctness floor: never let animals starve for want of shed wheat.

        Identical for every candidate on purpose -- animal starvation is a harness
        failure, not a strategy, and letting it vary would make the comparison
        measure feed luck instead of the opening.
        """
        animals = sum(1 for row in _tiles(farm) for t in row if _is_animal(t))
        if animals == 0:
            return []
        needed = animals * _FEED_DAYS_BUFFER
        have = shed.get("WHEAT", 0)
        if have >= needed:
            return []
        unit_price = market.price("WHEAT", obs["market"]["inventory"]["WHEAT"])
        guarded = actions.guarded_buy_shed_item(
            self.metrics, "BUY_PRODUCT", "WHEAT", needed - have, shed,
            constants.SHED_CAPACITY, farm["money"], unit_price,
        )
        return [guarded] if guarded != ["PASS"] else []

    def _sell_orders(self, obs: Any, shed: dict, budget: int) -> list[list[str]]:
        orders: list[list[str]] = []
        inventory = obs["market"]["inventory"]
        day = obs["day"]
        animals = 0
        for item, held in sorted(shed.items(), key=lambda kv: -kv[1]):
            if budget <= 0:
                break
            if held <= 0 or item in constants.ANIMALS:
                continue
            if item == "WHEAT":
                # Keep the feed buffer back; only surplus is sellable.
                reserve = self._wheat_reserve(obs)
                qty = max(0, held - reserve)
            elif item in _UNCAPPED_SELL:
                qty = held
            elif item in _CAPPED_SELL_FLOOR:
                floor = 1 if day >= _LIQUIDATION_DAY else _CAPPED_SELL_FLOOR[item]
                qty = min(held, max(0, market.max_units_above_price(item, inventory[item], floor)))
            else:
                qty = held
            if qty > 0:
                orders.append(["SELL", item, str(qty)])
                budget -= 1
        del animals
        return orders

    def _wheat_reserve(self, obs: Any) -> int:
        farm = obs["farms"][obs["player"]]
        animals = sum(1 for row in _tiles(farm) for t in row if _is_animal(t))
        return animals * _FEED_DAYS_BUFFER

    def _opening_buy_orders(self, obs: Any, farm: dict, shed: dict, budget: int) -> list[list[str]]:
        day = obs["day"]
        if self.opening is None or obs["hour"] != 1:
            return []
        if day in self._bought_days or day not in self.opening.buy_schedule:
            return []
        self._bought_days.add(day)
        return self._emit_buys(self.opening.buy_schedule[day], obs, farm, shed, budget)

    def _emit_buys(
        self, plan: list[tuple[str, str, int]], obs: Any, farm: dict, shed: dict, budget: int
    ) -> list[list[str]]:
        orders: list[list[str]] = []
        for op, item, qty in plan:
            if budget <= 0:
                break
            order = self._one_buy(op, item, qty, obs, farm, shed)
            if order is not None:
                orders.append(order)
                budget -= 1
        return orders

    def _one_buy(self, op: str, item: str, qty: int, obs: Any, farm: dict, shed: dict) -> list[str] | None:
        if op == "BUY_LAND":
            return ["BUY_LAND"] if farm["money"] >= constants.LAND_PRICES[0] else None
        if op == "BUY_SEED":
            return ["BUY_SEED", item, str(qty)] if farm["money"] >= constants.CROPS[item]["seed"] else None
        if op == "BUY_ANIMAL":
            qty = self._affordable_herd_growth(farm, shed, qty)
            if qty <= 0:
                return None
        unit_price = (
            constants.ANIMALS[item]["cost"] if op == "BUY_ANIMAL"
            else market.price(item, obs["market"]["inventory"][item])
        )
        guarded = actions.guarded_buy_shed_item(
            self.metrics, op, item, qty, shed, constants.SHED_CAPACITY, farm["money"], unit_price
        )
        return guarded if guarded != ["PASS"] else None

    def _affordable_herd_growth(self, farm: dict, shed: dict, wanted: int) -> int:
        """Never buy an animal the farm cannot feed.

        The single largest source of invalid runs: geese were bought faster than
        wheat supply supported, and once the shed emptied the whole herd starved
        (88 of 100 episodes failed the health gate before this gate existed).
        Feed capacity = shed wheat + what standing wheat tiles will yield, against
        2 days of consumption per animal.
        """
        counts = asset_counts(farm)
        herd = counts["geese"] + counts["sheep"] + counts["cows"]
        standing_wheat_yield = counts["wheat"] * constants.CROPS["WHEAT"]["max_yield"]
        capacity = shed.get("WHEAT", 0) + standing_wheat_yield
        affordable = capacity // _FEED_DAYS_BUFFER - herd
        return max(0, min(wanted, affordable))

    def _steady_buy_orders(self, obs: Any, farm: dict, shed: dict, budget: int) -> list[list[str]]:
        """Shared day-15+ purchasing. Identical for every opening candidate."""
        if obs["hour"] != 1 or budget <= 0:
            return []
        day, money = obs["day"], farm["money"]
        counts = asset_counts(farm)
        seeds = private_seeds(obs)
        plan: list[tuple[str, str, int]] = []
        # Seeds first: growing wheat costs ~$850/season against ~$19,958 to buy the
        # same 500 units from market (section 1.5). Running out of seed is the most
        # expensive stockout in the game.
        for crop, target in (("WHEAT", 20), ("MELON", 14)):
            if _plant_cutoff_passed(crop, day):
                continue
            if counts[crop.lower()] + seeds.get(crop, 0) < target and money > 400:
                plan.append(("BUY_SEED", crop, target))
        if money > 6000 and len(farm["unlocked_quadrants"]) < 4:
            plan.append(("BUY_LAND", "", 1))
        if counts["geese"] < 20 and money > 1500:
            plan.append(("BUY_ANIMAL", "GOOSE", 3))
        if counts["sheep"] < 2 and money > 2500:
            plan.append(("BUY_ANIMAL", "SHEEP", 1))
        return self._emit_buys(plan, obs, farm, shed, budget)

    # -- unit side ------------------------------------------------------

    def _refresh_assignments(
        self, farm: dict, private: dict, tasks: dict[str, list[tuple[int, int]]],
        positions: list[list[int]], day: int, hour: int,
    ) -> None:
        """Persist assignments across turns; reassign only what became invalid.

        This is what stops thrashing: without persistence every unit re-picks the
        globally-nearest task each turn, several converge on the same tile, and
        roughly two thirds of all actions become walking.
        """
        self._assignments = {
            idx: (op, xy)
            for idx, (op, xy) in self._assignments.items()
            if idx < len(positions) and task_still_valid(farm, op, xy, day)
        }
        taken = {xy for _, xy in self._assignments.values()}
        feeders = sum(1 for op, _ in self._assignments.values() if op == "FEED")
        feeders_allowed = len(tasks["FEED"])
        can_plant = self._can_plant(farm, private, day, hour, len(positions))
        can_build = self._can_build(private)

        n_growers = max(1, int(len(positions) * _GROWER_SHARE)) if len(positions) > 2 else 0
        for idx, pos in enumerate(positions):
            if idx in self._assignments:
                continue
            zone = self._zones[idx] if (self.router == "zone" and idx < len(self._zones)) else None
            order = _GROWER_TIER_ORDER if idx < n_growers else _TIER_ORDER
            picked = _pick_task(
                pos, tasks, taken, feeders < feeders_allowed, can_plant, can_build, zone, order
            )
            if picked is None:
                continue
            op, xy = picked
            if op == "FEED":
                feeders += 1
            self._assignments[idx] = (op, xy)
            taken.add(xy)

    def _can_plant(self, farm: dict, private: dict, day: int, hour: int, n_units: int) -> bool:
        """Whether planting/building is worth assigning a unit to right now.

        Gated on three things: the day still has time to water whatever gets
        planted, the crew can actually keep the resulting crop tiles alive, and
        there is something to put down (a seed, or an animal awaiting a structure).
        """
        if hour > _LAST_PLANTING_HOUR:
            return False
        counts = asset_counts(farm)
        growing = counts["wheat"] + counts["melon"] + counts["carrot"]
        if growing >= n_units * _CROP_TILES_PER_UNIT:
            return False
        return any(
            n > 0 and not _plant_cutoff_passed(crop, day)
            for crop, n in private["seeds"].items()
        )

    def _can_build(self, private: dict) -> bool:
        """An animal sitting in the shed earns nothing -- a structure for it outranks a crop."""
        shed = private["shed"]
        return shed.get("GOOSE", 0) > 0 or shed.get("SHEEP", 0) > 0

    def _unit_action(
        self, obs: Any, farm: dict, private: dict, idx: int, pos: list[int], board_size: int
    ) -> list[str]:
        day = obs["day"]
        inv = private["inventories"][idx] if idx < len(private["inventories"]) else {}
        shed_tiles = _shed_access_tiles(board_size)
        shed_adjacent = (pos[0], pos[1]) in set(shed_tiles)

        placed = self._animal_logistics(farm, private, idx, pos, inv, board_size, shed_adjacent)
        if placed is not None:
            return placed

        assignment = self._assignments.get(idx)
        if assignment is None:
            return self._fallback_action(farm, idx, pos, inv, board_size, shed_adjacent)

        op, xy = assignment
        # FEED needs wheat in this unit's own inventory -- restock first, but only
        # this unit, not every unit on the board.
        if op == "FEED" and inv.get("WHEAT", 0) <= 0:
            if private["shed"].get("WHEAT", 0) <= 0:
                del self._assignments[idx]
                return ["PASS"]
            if shed_adjacent:
                return ["PICKUP", "WHEAT", str(min(_PICKUP_BATCH, private["shed"]["WHEAT"]))]
            move = _step_toward(pos, shed_tiles[0], board_size)
            return move if move else ["PASS"]

        if not actions.unit_is_at(pos, list(xy)):
            move = _step_toward(pos, xy, board_size)
            return move if move else ["PASS"]
        del self._assignments[idx]
        return self._guarded_op(op, farm, private, pos, xy, day, inv)

    def _guarded_op(
        self, op: str, farm: dict, private: dict, pos: list[int], xy: Any, day: int, inv: dict
    ) -> list[str]:
        tile = _tile_at(farm, xy)
        target = list(xy)
        if op == "FEED":
            return actions.guarded_feed(self.metrics, pos, target, tile, inv)
        if op == "WATER":
            return actions.guarded_water(self.metrics, pos, target, tile)
        if op == "HARVEST":
            return actions.guarded_harvest(self.metrics, pos, target, tile, day)
        if op == "CARE":
            return ["CARE"] if _is_animal(tile) and not tile.get("cared_today") else ["PASS"]
        if op == "COLLECT_FERTILIZER":
            return ["COLLECT_FERTILIZER"] if _is_animal(tile) and tile.get("fertilizer_available") else ["PASS"]
        if op == "DIG":
            return ["DIG"] if isinstance(tile, dict) and tile.get("kind") == "WEED" else ["PASS"]
        if op == "PLANT":
            return self._plant_crop(private, pos, target, tile, day)
        if op == "BUILD":
            kind = "BUILD_COOP" if private["shed"].get("GOOSE", 0) > 0 else "BUILD_PASTURE"
            return actions.guarded_build_structure(self.metrics, pos, target, tile, kind)
        return ["PASS"]

    def _plant_crop(
        self, private: dict, pos: list[int], target: list[int], tile: Any, day: int
    ) -> list[str]:
        seeds = private["seeds"]
        crop_mix = self.opening.crop_mix if (self.opening and day < 15) else ["WHEAT", "MELON", "CARROT"]
        for crop in crop_mix:
            if not _plant_cutoff_passed(crop, day) and actions.has_seed(seeds, crop):
                return actions.guarded_plant(self.metrics, pos, target, tile, seeds, crop)
        return ["PASS"]

    def _animal_logistics(
        self, farm: dict, private: dict, idx: int, pos: list[int], inv: dict,
        board_size: int, shed_adjacent: bool,
    ) -> list[str] | None:
        """Animals bought from market land in the SHED -- fetch, carry, and place them.

        Restricted to unit 0 for fetching so the whole crew doesn't detour to the shed.
        """
        for animal in ("GOOSE", "SHEEP"):
            if inv.get(animal, 0) > 0:
                structure = constants.ANIMALS[animal]["structure"]
                spot = _find_empty_structure(farm, structure)
                if spot is None:
                    return None
                if not actions.unit_is_at(pos, spot):
                    return _step_toward(pos, spot, board_size)
                tile = _tile_at(farm, spot)
                return actions.guarded_place_animal(self.metrics, pos, spot, tile, structure, inv, animal)
        if idx != 0:
            return None
        for animal in ("GOOSE", "SHEEP"):
            if private["shed"].get(animal, 0) <= 0:
                continue
            if _find_empty_structure(farm, constants.ANIMALS[animal]["structure"]) is None:
                return None  # need a structure built first; handled by the build fallback
            if shed_adjacent:
                return ["PICKUP", animal, "1"]
            return _step_toward(pos, _shed_access_tiles(board_size)[0], board_size)
        return None

    def _fallback_action(
        self, farm: dict, idx: int, pos: list[int], inv: dict, board_size: int, shed_adjacent: bool
    ) -> list[str]:
        """Nothing assigned: bank whatever this unit is carrying, else idle.

        Wheat is deliberately *not* delivered while animals still need feeding --
        dropping the feed a unit is carrying and re-fetching it next turn produced
        478 PICKUPs for 331 FEEDs before this exclusion existed.
        """
        carried = {item: n for item, n in inv.items() if n > 0}
        feed_still_needed = any(
            _is_animal(t) and not t.get("fed_today") for row in _tiles(farm) for t in row
        )
        if feed_still_needed:
            carried.pop("WHEAT", None)
        if not carried:
            return ["PASS"]
        if shed_adjacent:
            item, qty = next(iter(carried.items()))
            return ["PLACE", item, str(qty)]
        shed_tiles = _shed_access_tiles(board_size)
        move = _step_toward(pos, shed_tiles[idx % len(shed_tiles)], board_size)
        return move if move else ["PASS"]

    # -- entry point ----------------------------------------------------

    def __call__(self, obs: Any, config: Any = None) -> dict:
        player = obs["player"]
        farm = obs["farms"][player]
        private = obs["private"]
        board_size = len(_tiles(farm))
        day, hour = obs["day"], obs["hour"]

        start = time.perf_counter()
        tasks = scan_tasks(farm, day)
        positions = _unit_positions(farm)
        if self.router == "zone" and self._zone_day != day:
            self._zones = assign_zones(positions, tasks)
            self._zone_day = day
        self._refresh_assignments(farm, private, tasks, positions, day, hour)

        unit_actions = [
            self._unit_action(obs, farm, private, idx, pos, board_size) or ["PASS"]
            for idx, pos in enumerate(positions)
        ]
        self.stats.router_seconds += time.perf_counter() - start
        self.stats.router_calls += 1

        for act in unit_actions:
            if act[0] in _MOVES:
                self.stats.walk_actions += 1
            elif act[0] == "PASS":
                self.stats.idle_actions += 1
            else:
                self.stats.work_actions += 1
        if hour == 23:
            self.stats.coverage_samples.append(coverage(farm))

        budget = constants.MAX_MARKET_ORDERS_PER_TURN
        orders = self._hire_orders(farm, hour)
        budget -= len(orders)
        if hour == 1:
            feed = self._feed_safety_orders(obs, farm, private["shed"])
            orders += feed
            budget -= len(feed)
        buys = (
            self._opening_buy_orders(obs, farm, private["shed"], budget)
            if (self.opening is not None and day < 15)
            else self._steady_buy_orders(obs, farm, private["shed"], budget)
        )
        orders += buys
        budget -= len(buys)
        orders += self._sell_orders(obs, private["shed"], budget)

        return {
            "farmer": unit_actions[0],
            "hands": unit_actions[1:],
            "market": actions.truncate_market_orders(
                self.metrics, orders, constants.MAX_MARKET_ORDERS_PER_TURN
            ),
        }


# --------------------------------------------------------------------------
# Board statistics
# --------------------------------------------------------------------------

def asset_counts(farm: dict) -> dict[str, int]:
    counts = {
        "geese": 0, "sheep": 0, "cows": 0, "wheat": 0, "melon": 0, "carrot": 0,
        "tomato": 0, "strawberry": 0,
        "empty_coops": 0, "empty_pastures": 0, "empty_tiles": 0, "weeds": 0,
    }
    for row in _tiles(farm):
        for tile in row:
            if tile is None:
                counts["empty_tiles"] += 1
            elif tile == "LOCKED":
                continue
            elif tile.get("kind") == "WEED":
                counts["weeds"] += 1
            elif _is_plant(tile):
                counts[tile["crop"].lower()] += 1
            elif _is_animal(tile):
                counts[{"GOOSE": "geese", "SHEEP": "sheep", "COW": "cows"}[tile["animal"]]] += 1
            elif tile.get("kind") == "COOP":
                counts["empty_coops"] += 1
            elif tile.get("kind") == "PASTURE":
                counts["empty_pastures"] += 1
    return counts


def private_seeds(obs: Any) -> dict[str, int]:
    return obs["private"]["seeds"]


def _find_empty_structure(farm: dict, structure_kind: str) -> list[int] | None:
    """The empty structure closest to the shed, not the first one found scanning from (0,0).

    Scanning order previously placed every animal in the far NW corner -- the
    maximum possible distance from the shed the crew round-trips to for wheat.
    """
    centre = _shed_centre(len(_tiles(farm)))
    best, best_d = None, None
    for y, row in enumerate(_tiles(farm)):
        for x, tile in enumerate(row):
            if isinstance(tile, dict) and tile.get("kind") == structure_kind and not tile.get("animal"):
                d = _manhattan((x, y), centre)
                if best_d is None or d < best_d:
                    best, best_d = [x, y], d
    return best


def coverage(farm: dict) -> float:
    """Fraction of the day's care obligations actually met, sampled at hour 23.

    Sampled before the end-of-day refresh clears the flags, so it reflects what
    the day's routing achieved. This is the metric that matters most: a missed
    watering is an unrecoverable loss, not a delayed one.
    """
    needed = serviced = 0
    for row in _tiles(farm):
        for tile in row:
            if _is_plant(tile):
                needed += 1
                serviced += 1 if tile.get("watered_today") else 0
            elif _is_animal(tile):
                needed += 2  # fed and cared are separate obligations
                serviced += 1 if tile.get("fed_today") else 0
                serviced += 1 if tile.get("cared_today") else 0
    return serviced / needed if needed else 1.0


def _plant_cutoff_passed(crop: str, day: int) -> bool:
    """Section 2.5: stop planting a crop once it cannot mature and sell before the end."""
    return day > _SEASON_DAYS - constants.CROPS[crop]["first_yield_day"] - _DELIVERY_BUFFER_DAYS


# --------------------------------------------------------------------------
# Ground-truth self-check (validity control 1)
# --------------------------------------------------------------------------

def _goose_units_over_season(cared: bool, days: int = 30) -> int:
    """Total EGG units from one goose, fed daily, optionally cared for daily."""
    farm, private = _new_farm(constants.BOARD_SIZE, constants.STARTING_MONEY), _new_private()
    farm["tiles"][2][2] = _new_animal("GOOSE", 0)
    farm["farmer"] = [2, 2]
    private["inventories"][0]["WHEAT"] = 10_000
    total = 0
    for day in range(days):
        tile = farm["tiles"][2][2]
        if not _is_animal(tile):
            break
        _apply_unit_action(farm, private, 0, ["FEED"], constants.BOARD_SIZE, day, constants.TURNS_PER_DAY, 100)
        if cared:
            _apply_unit_action(farm, private, 0, ["CARE"], constants.BOARD_SIZE, day, constants.TURNS_PER_DAY, 100)
        held = tile.get("yield_units", 0)
        if held > 0:
            _apply_unit_action(farm, private, 0, ["HARVEST"], constants.BOARD_SIZE, day, constants.TURNS_PER_DAY, 100)
            total += held
        _daily_refresh_animals(farm, day)
    tile = farm["tiles"][2][2]
    return total + (tile.get("yield_units", 0) if isinstance(tile, dict) else 0)


def self_check(verbose: bool = True) -> bool:
    """Reproduce agent-design.md section 1.4's measured goose yields exactly.

    If this fails, the harness is wrong and no result from it should be trusted --
    section 1.4's 27 / 56 figures were measured against the engine directly.
    """
    fed_only, fed_and_cared = _goose_units_over_season(False), _goose_units_over_season(True)
    ok = (fed_only, fed_and_cared) == (27, 56)
    if verbose:
        print("Ground-truth self-check (validity control 1) -- section 1.4 expects 27 / 56")
        print(f"  goose fed only      : {fed_only:3d} units / 30 days  {'OK' if fed_only == 27 else 'MISMATCH'}")
        print(f"  goose fed + CARE    : {fed_and_cared:3d} units / 30 days  {'OK' if fed_and_cared == 56 else 'MISMATCH'}")
        print(f"  => {'PASS' if ok else 'FAIL -- do not trust any result below'}")
    return ok


# --------------------------------------------------------------------------
# Episode driver
# --------------------------------------------------------------------------

@dataclass
class EpisodeResult:
    label: str
    seed: int
    opponent: str
    final_money: float
    opponent_money: float
    day10_money: float
    day15_money: float
    day10_assets: dict[str, int]
    day15_assets: dict[str, int]
    final_assets: dict[str, int]
    stats: SimStats
    guard_trips: int
    plants_lost: int
    animals_lost: int

    def meets_phase3_bar(self) -> bool:
        """Phase 3's own acceptance criterion (project_plan.md): zero avoidable losses.

        This prototype router is not expected to clear it -- that is what Phase 3's
        real `routing.py` is for. Reported so the gap is visible, not hidden.
        """
        return self.animals_lost == 0 and self.plants_lost == 0

    def comparison_valid(self) -> bool:
        """Whether losses are small enough that they don't dominate the comparison.

        A run that starves its herd isn't measuring its opening, it's measuring a
        starvation cascade -- 88 of the first 100 episodes were invalid this way
        before the feed-security gate was added.
        """
        return self.animals_lost <= 3 and self.plants_lost <= 20


def run_episode(
    policy_factory: Callable[[], SimPolicy],
    seed: int,
    opponent: str = "pass",
    days: int = _SEASON_DAYS,
    label: str = "",
) -> EpisodeResult:
    """Drive one full episode, stepping the real engine turn by turn.

    `opponent` is "pass" (zero market contention -- clean baseline) or "mirror"
    (an independent instance of the same policy -- realistic contention on
    melon/wool/fertilizer, whose headroom is shared between players).
    """
    steps = days * constants.TURNS_PER_DAY
    env = make("kaggriculture", configuration={"episodeSteps": steps, "seed": seed}, debug=False)
    env.reset(2)

    me = policy_factory()
    foe = policy_factory() if opponent == "mirror" else None
    snapshots: dict[int, tuple[float, dict[str, int]]] = {}
    plants_lost = animals_lost = 0

    while not env.done:
        obs0, obs1 = env.state[0].observation, env.state[1].observation
        # Snapshot tiles, not just counts: a raw weed-count delta also picks up
        # natural `weedSpawnChance` spawns on EMPTY tiles (~7/season), which are
        # not a routing failure. Telemetry's counters check the actual
        # PLANT -> WEED and animal -> empty-structure transitions.
        farm_before = [list(row) for row in _tiles(obs0["farms"][0])]
        a0 = me(obs0, env.configuration)
        a1 = foe(obs1, env.configuration) if foe else {"farmer": ["PASS"], "hands": [], "market": []}
        env.step([a0, a1])
        farm_after = env.state[0].observation["farms"][0]
        plants_lost += _count_plants_lost({"tiles": farm_before}, farm_after)
        animals_lost += _count_animals_lost({"tiles": farm_before}, farm_after)
        obs = env.state[0].observation
        if obs["hour"] == 0 and obs["day"] in (10, 15):
            snapshots[obs["day"]] = (obs["farms"][0]["money"], asset_counts(obs["farms"][0]))

    final_farm = env.state[0].observation["farms"][0]
    return EpisodeResult(
        label=label,
        seed=seed,
        opponent=opponent,
        final_money=env.state[0].reward,
        opponent_money=env.state[1].reward,
        day10_money=snapshots.get(10, (0.0, {}))[0],
        day15_money=snapshots.get(15, (0.0, {}))[0],
        day10_assets=snapshots.get(10, (0.0, {}))[1],
        day15_assets=snapshots.get(15, (0.0, {}))[1],
        final_assets=asset_counts(final_farm),
        stats=me.stats,
        guard_trips=me.metrics.guard_trips,
        plants_lost=plants_lost,
        animals_lost=animals_lost,
    )
