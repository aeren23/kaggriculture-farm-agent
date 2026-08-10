"""Phase 4 design questions: herd-growth pacing x melon second-cycle policy.

**Research tooling, not production code.** Nothing in `agent/` imports it, and it
is not collected by pytest (`sim_*.py` does not match `test_*.py`).

Unlike `sim_harness.py` -- whose prototype router is now superseded, see its header --
this script drives the **real, shipped Layer B**: every candidate calls
`agent.routing.route_turn`, and the only thing that varies between candidates is the
`DayIntent` handed to it.

That matters twice over:
  1. Validity. Measuring pacing against `sim_harness.py`'s prototype would measure a
     router missing the DELIVER tier and carrying three stale constants -- i.e. a
     Layer B that is not shipping.
  2. Transferability. `DayIntent` is Layer A's real output type, so a candidate here
     is literally a `(day, farm, private, market) -> DayIntent` function -- the
     `agent/portfolio.py` signature. The winner is the implementation spec, not a
     throwaway prototype.

Run:
    uv run python docs/research/sim_phase4_portfolio.py            # full 4x4 grid
    uv run python docs/research/sim_phase4_portfolio.py --quick    # 3 seeds, pass only
"""

from __future__ import annotations

import os
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Callable

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402

from agent import constants, market, routing, state, telemetry  # noqa: E402
from agent.routing import DayIntent  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

# Policy-independent measurement helpers only -- see sim_harness.py's header for
# why nothing else from that module may be reused.
from sim_harness import asset_counts, coverage, self_check  # noqa: E402

SEASON_DAYS = 30
SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
LIQUIDATION_DAY = 25  # section 2.5
STEADY_STATE_DAY = 15  # section 6.5 hands off to the section 1.6 portfolio here

# Held identical across every candidate so they cannot become an accidental
# differentiator (validity control 3). Section 6.5 / 1.6 resolved values.
SHARED_SELL_FLOOR = {"MELON": 120, "WOOL": 100, "FERTILIZER": 40, "MILK": 80}
FIRST_MELON_TILES = 15  # section 1.7's resolved first-cycle size -- NOT under test
CARROT_OPENING_TILES = 14  # section 6.5's resolved opening
PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


# --------------------------------------------------------------------------
# Board reading (kept local and tiny; anything shared comes from sim_harness)
# --------------------------------------------------------------------------

def _herd(farm: dict[str, Any]) -> int:
    return sum(
        1 for row in farm["tiles"] for tile in row
        if isinstance(tile, dict) and tile.get("animal")
    )


def _planted(farm: dict[str, Any], crop: str) -> int:
    return sum(
        1 for row in farm["tiles"] for tile in row
        if isinstance(tile, dict) and tile.get("kind") == "PLANT" and tile.get("crop") == crop
    )


def _melon_headroom(market_state: dict[str, Any]) -> int:
    """Units of melon still sellable above section 1.7's $120 floor.

    Reads live market inventory, which is *shared with the opponent* -- this is the
    whole point of the M3 candidate and the reason mirror self-play is run at all.
    """
    return market.max_units_above_price("MELON", market_state["inventory"]["MELON"], 120)


# --------------------------------------------------------------------------
# Pacing candidates (question 1) -- each returns the goose target for the day
# --------------------------------------------------------------------------

# CANDIDATE BUG, found and fixed before any result was trusted (see the results doc).
# The first versions of P1 and P3 keyed their goose target off *standing* wheat
# tiles (`_planted(farm, "WHEAT") >= 16`, and `planted - 6`). Wheat is a one-time
# crop: harvesting clears the tile, so the standing count sawtooths hard -- a live
# trace showed 16 -> 10 -> 6 -> 16 -> 13 -> 3 on consecutive days. The goose target
# therefore flickered 0 <-> 20 day to day, which is not a coherent policy and, worse,
# interacted with routing.py's sell logic: on every day the target read 0,
# `wants_more_animals` went False, the wheat sell-reserve collapsed to
# `_PICKUP_BATCH` (1 unit), and the shed was drained of exactly the wheat the feed
# gate needed. P1 -- the candidate committing the *most* wheat -- ended with the
# *smallest* herd because of it. Both are now monotone: a target that has been
# reached never falls back.

@dataclass
class Pacing:
    label: str
    note: str
    wheat_target: Callable[[int, dict, dict], int]
    geese_target: Callable[[int, dict, dict], int]


def _p1_wheat_first_wheat(day: int, farm: dict, private: dict) -> int:
    return 10 if day < 2 else 26


def _p1_wheat_first_geese(day: int, farm: dict, private: dict) -> int:
    """No goose until a real wheat base has been established -- but latched on day,
    not on the sawtoothing standing count, so the target never falls back."""
    return 0 if day < 8 else 20


def _p2_gated_ramp_wheat(day: int, farm: dict, private: dict) -> int:
    return 16


def _p2_gated_ramp_geese(day: int, farm: dict, private: dict) -> int:
    """Ask for the full section 1.6 herd from day 4 and let `feedable_herd_growth`
    be the only brake. This is ~ the shipped `default_intent`: the control."""
    return 0 if day < 4 else 20


def _p3_hybrid_wheat(day: int, farm: dict, private: dict) -> int:
    return 12 if day < 2 else 22


def _p3_hybrid_geese(day: int, farm: dict, private: dict) -> int:
    """Monotone day-paced ramp: two more geese wanted per day from day 4, to 20."""
    if day < 4:
        return 0
    return min(20, 2 * (day - 3))


def _p4_capped_wheat(day: int, farm: dict, private: dict) -> int:
    return 18


def _p4_capped_geese(day: int, farm: dict, private: dict) -> int:
    """Accept a smaller, comfortably-fed herd instead of chasing 20."""
    return 0 if day < 4 else 12


PACINGS = (
    Pacing("P1_wheat_first", "26 wheat tiles first; no goose until 16 standing",
           _p1_wheat_first_wheat, _p1_wheat_first_geese),
    Pacing("P2_gated_ramp", "target 20 from day 4; feed gate is the only brake (control)",
           _p2_gated_ramp_wheat, _p2_gated_ramp_geese),
    Pacing("P3_hybrid", "22 wheat; geese paced to standing wheat minus a 6-tile reserve",
           _p3_hybrid_wheat, _p3_hybrid_geese),
    Pacing("P4_capped_12", "18 wheat; accept a 12-goose steady state",
           _p4_capped_wheat, _p4_capped_geese),
)


# --------------------------------------------------------------------------
# Melon candidates (question 2) -- second-cycle behaviour only
#
# Section 1.7's FIRST cycle (15 tiles) is identical in all four and is not under
# test. Mechanically the whole question is one number: melon is a one-time crop,
# so harvesting clears the tile; holding the target high replants, dropping it to
# zero does not. `routing.planting_cutoff_passed` already enforces melon's day-18
# last-plantable day, so no candidate can cheat the deadline.
# --------------------------------------------------------------------------

@dataclass
class MelonPolicy:
    label: str
    note: str
    target: Callable[[int, dict, dict, dict], int]


# Any melon planted on or after this day is second-cycle. Derived from the crop
# table, not from a seed: melon's `first_yield_day` is 10, so nothing planted on
# day 0 can be harvested before day 10, and the crew reliably has the full
# first-cycle target in the ground well before then (11 of 15 tiles by day 8, in
# the trace that found the bug below). Day-based rather than state-based on
# purpose -- see the note.
SECOND_CYCLE_FROM_DAY = 11

# HARNESS BUG, found and fixed before any result was trusted (see the results doc).
# The first version tested "first cycle done" as
# `day >= 13 and _planted(farm, "MELON") == 0`. That never fired: melon is a
# one-time crop, so the whole first cycle clears its tiles in a single harvest
# around day 11 -- *before* the `day >= 13` test -- and by day 12 the router had
# already replanted, because the target was still 15. Melon standing therefore
# never read 0 on or after day 13, `_first_cycle_done` was permanently False, and
# all four melon policies silently collapsed to "always replant" and returned
# byte-identical results across the whole grid. A day-based boundary cannot be
# skipped by a transient tile count.


def _second_cycle(day: int) -> bool:
    return day >= SECOND_CYCLE_FROM_DAY


def _m1_never(day: int, farm: dict, private: dict, market_state: dict) -> int:
    return 0 if _second_cycle(day) else FIRST_MELON_TILES


def _m2_always(day: int, farm: dict, private: dict, market_state: dict) -> int:
    return FIRST_MELON_TILES


def _m3_headroom_gated(day: int, farm: dict, private: dict, market_state: dict) -> int:
    """Replant only while the shared market still has room above the $120 floor."""
    if not _second_cycle(day):
        return FIRST_MELON_TILES
    return FIRST_MELON_TILES if _melon_headroom(market_state) >= 60 else 0


def _m4_smaller(day: int, farm: dict, private: dict, market_state: dict) -> int:
    return FIRST_MELON_TILES // 2 if _second_cycle(day) else FIRST_MELON_TILES


MELONS = (
    MelonPolicy("M1_never", "drop melon target to 0 once the first cycle is harvested", _m1_never),
    MelonPolicy("M2_always", "hold 15 tiles for a full second cycle", _m2_always),
    MelonPolicy("M3_headroom", "replant 15 only if >=60 units still sell above $120", _m3_headroom_gated),
    MelonPolicy("M4_smaller", "replant a half-size (7 tile) second position", _m4_smaller),
)


# --------------------------------------------------------------------------
# Candidate = pacing x melon, expressed as a DayIntent policy
# --------------------------------------------------------------------------

def build_intent(pacing: Pacing, melon: MelonPolicy):
    """Return a `(day, farm, private, market) -> DayIntent` -- Layer A's signature."""

    def intent_for(day: int, farm: dict, private: dict, market_state: dict) -> DayIntent:
        crop_targets: dict[str, int] = {}
        # Wheat first in the ordered mapping: it is feed, and `_plant_crop` breaks
        # ties by largest deficit, so ordering only matters when deficits are equal.
        crop_targets["WHEAT"] = pacing.wheat_target(day, farm, private)
        if day < STEADY_STATE_DAY:
            crop_targets["CARROT"] = CARROT_OPENING_TILES
        melon_target = melon.target(day, farm, private, market_state)
        if melon_target > 0:
            crop_targets["MELON"] = melon_target
        return DayIntent(
            hire_hands=10,                       # section 2.4, identical everywhere
            land_target=3,                       # section 6.5's resolved opening
            geese_target=pacing.geese_target(day, farm, private),
            sheep_target=0 if day < STEADY_STATE_DAY else 2,   # section 1.6
            crop_targets=crop_targets,
            sell_floor={} if day < STEADY_STATE_DAY else dict(SHARED_SELL_FLOOR),
        )

    return intent_for


# --------------------------------------------------------------------------
# Episode driver
# --------------------------------------------------------------------------

@dataclass
class Result:
    pacing: str
    melon: str
    seed: int
    opponent: str
    money: float
    opponent_money: float
    peak_herd: int
    final_herd: int
    steady_herd: float          # mean herd over days 15-29
    animals_lost_early: int     # died before day 25
    animals_lost_late: int      # died on/after day 25
    plants_lost: int
    melon_sold: int
    fert_sold: int
    egg_sold: int
    coverage_mean: float
    postcondition_failures: int
    shed_discards: int

    @property
    def animals_lost(self) -> int:
        return self.animals_lost_early + self.animals_lost_late

    @property
    def healthy(self) -> bool:
        """Validity control 2: nonzero here measures a bug, not a policy difference."""
        return self.postcondition_failures == 0 and self.shed_discards == 0


def _sold_units(env: Any, player: int, item: str) -> int:
    """Units of `item` this player actually sold, counted from submitted SELL orders
    clamped by what the shed held -- an upper bound that is exact when orders fill."""
    total = 0
    for turn in range(1, len(env.steps)):
        action = env.steps[turn][player]["action"]
        if not isinstance(action, dict):
            continue
        for order in action.get("market", []) or []:
            if order and order[0] == "SELL" and len(order) >= 3 and order[1] == item:
                before = env.steps[turn - 1][player].observation.private["shed"].get(item, 0)
                after = env.steps[turn][player].observation.private["shed"].get(item, 0)
                total += max(0, before - after)
    return total


def run_episode(pacing: Pacing, melon: MelonPolicy, seed: int, opponent: str) -> Result:
    """One full 30-day season driving the real `routing.route_turn`.

    `opponent` is "pass" (zero contention) or "mirror" (the same candidate on the
    other board, so melon/fertilizer headroom is genuinely contested).
    """
    intent_for = build_intent(pacing, melon)
    env = make("kaggriculture", configuration={"episodeSteps": SEASON_DAYS * 24, "seed": seed}, debug=False)
    env.reset(2)

    rs0, rs1 = routing.RouterState(), routing.RouterState()
    m0 = EpisodeMetrics(strategy_tag=f"{pacing.label}|{melon.label}", opponent=opponent, player_index=0)
    m1 = EpisodeMetrics(strategy_tag="mirror", opponent="mirror", player_index=1)

    herd_samples: list[int] = []
    coverage_samples: list[float] = []

    while not env.done:
        obs0 = env.state[0].observation
        parsed0 = state.parse_observation(obs0)
        action0, rs0 = routing.route_turn(
            parsed0, intent_for(parsed0.day, parsed0.my_farm, parsed0.private, parsed0.market), m0, rs0
        )
        if opponent == "mirror":
            parsed1 = state.parse_observation(env.state[1].observation)
            action1, rs1 = routing.route_turn(
                parsed1, intent_for(parsed1.day, parsed1.my_farm, parsed1.private, parsed1.market), m1, rs1
            )
        else:
            action1 = PASS_ACTION

        if parsed0.hour == 23:
            herd_samples.append((parsed0.day, _herd(parsed0.my_farm)))
            coverage_samples.append(coverage(parsed0.my_farm))
        env.step([action0, action1])

    collected = telemetry.collect_episode_metrics(env, 0, pacing.label, opponent)

    # Split losses by day so the Phase 3 hypothesis (residual is day-25+ starvation
    # that better pacing should reduce) is testable rather than assumed.
    early = late = 0
    board = len(env.steps[0][0].observation.farms[0]["tiles"])
    for turn in range(1, len(env.steps)):
        before = env.steps[turn - 1][0].observation.farms[0]
        after = env.steps[turn][0].observation.farms[0]
        for y in range(board):
            for x in range(board):
                b, a = before["tiles"][y][x], after["tiles"][y][x]
                if isinstance(b, dict) and b.get("animal") and isinstance(a, dict) and not a.get("animal"):
                    if (turn - 1) // 24 >= LIQUIDATION_DAY:
                        late += 1
                    else:
                        early += 1

    steady = [h for d, h in herd_samples if d >= STEADY_STATE_DAY]
    final_farm = env.steps[-1][0].observation.farms[0]
    return Result(
        pacing=pacing.label, melon=melon.label, seed=seed, opponent=opponent,
        money=env.state[0].reward, opponent_money=env.state[1].reward,
        peak_herd=max((h for _, h in herd_samples), default=0),
        final_herd=asset_counts(final_farm)["geese"] + asset_counts(final_farm)["sheep"],
        steady_herd=sum(steady) / len(steady) if steady else 0.0,
        animals_lost_early=early, animals_lost_late=late,
        plants_lost=collected.plants_lost_unwatered,
        melon_sold=_sold_units(env, 0, "MELON"),
        fert_sold=_sold_units(env, 0, "FERTILIZER"),
        egg_sold=_sold_units(env, 0, "EGG"),
        coverage_mean=sum(coverage_samples) / len(coverage_samples) if coverage_samples else 0.0,
        postcondition_failures=collected.postcondition_failures,
        shed_discards=collected.shed_discard_events,
    )


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------

def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _spread(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    mu = _mean(values)
    return (sum((v - mu) ** 2 for v in values) / (len(values) - 1)) ** 0.5


def report_cells(results: list[Result], opponent: str) -> None:
    print(f"\n### Opponent: {opponent}")
    print(f"{'pacing':<16}{'melon':<13}{'money':>9}{'sd':>8}{'herd_ss':>8}{'peak':>6}"
          f"{'lost<25':>8}{'lost>=25':>9}{'plants':>7}{'melon_u':>8}{'fert_u':>7}{'egg_u':>7}{'cov':>6}")
    for pacing in PACINGS:
        for melon in MELONS:
            cell = [r for r in results
                    if r.opponent == opponent and r.pacing == pacing.label and r.melon == melon.label]
            if not cell:
                continue
            monies = [r.money for r in cell]
            print(f"{pacing.label:<16}{melon.label:<13}{_mean(monies):>9,.0f}{_spread(monies):>8,.0f}"
                  f"{_mean([r.steady_herd for r in cell]):>8.1f}{_mean([float(r.peak_herd) for r in cell]):>6.1f}"
                  f"{_mean([float(r.animals_lost_early) for r in cell]):>8.2f}"
                  f"{_mean([float(r.animals_lost_late) for r in cell]):>9.2f}"
                  f"{_mean([float(r.plants_lost) for r in cell]):>7.2f}"
                  f"{_mean([float(r.melon_sold) for r in cell]):>8.1f}"
                  f"{_mean([float(r.fert_sold) for r in cell]):>7.1f}"
                  f"{_mean([float(r.egg_sold) for r in cell]):>7.1f}"
                  f"{_mean([r.coverage_mean for r in cell]):>6.2f}")


def report_margins(results: list[Result], opponent: str) -> None:
    subset = [r for r in results if r.opponent == opponent]
    print(f"\n  Pacing main effect ({opponent}) -- mean money over all melon policies:")
    for pacing in PACINGS:
        rows = [r for r in subset if r.pacing == pacing.label]
        print(f"    {pacing.label:<16} {_mean([r.money for r in rows]):>9,.0f}"
              f"  (sd {_spread([r.money for r in rows]):>7,.0f})  herd_ss "
              f"{_mean([r.steady_herd for r in rows]):>4.1f}   {pacing.note}")
    print(f"\n  Melon main effect ({opponent}) -- mean money over all pacings:")
    for melon in MELONS:
        rows = [r for r in subset if r.melon == melon.label]
        print(f"    {melon.label:<13} {_mean([r.money for r in rows]):>9,.0f}"
              f"  (sd {_spread([r.money for r in rows]):>7,.0f})  melon_units "
              f"{_mean([float(r.melon_sold) for r in rows]):>5.1f}   {melon.note}")


def main() -> None:
    quick = "--quick" in sys.argv
    seeds = SEEDS[:3] if quick else SEEDS
    opponents = ("pass",) if quick else ("pass", "mirror")

    print("=" * 78)
    print("Phase 4 -- herd pacing x melon second cycle, driving the REAL agent/routing.py")
    print("=" * 78)
    print("\nValidity control 1 -- ground-truth self-check")
    if not self_check(verbose=True):
        print("\nABORTING: harness disagrees with section 1.4's measured goose yields.")
        sys.exit(1)
    print(f"\nGrid: {len(PACINGS)} pacings x {len(MELONS)} melon policies x "
          f"{len(seeds)} seeds x {len(opponents)} opponents = "
          f"{len(PACINGS) * len(MELONS) * len(seeds) * len(opponents)} episodes")

    results: list[Result] = []
    started = time.perf_counter()
    for opponent in opponents:
        for pacing in PACINGS:
            for melon in MELONS:
                for seed in seeds:
                    results.append(run_episode(pacing, melon, seed, opponent))
            print(f"  {opponent:<7} {pacing.label:<16} done  "
                  f"({time.perf_counter() - started:.0f}s elapsed)")

    print("\nValidity control 2 -- health gate")
    unhealthy = [r for r in results if not r.healthy]
    if unhealthy:
        print(f"  {len(unhealthy)}/{len(results)} episodes FLAGGED (postcondition or shed-discard "
              "nonzero -- these measure a bug, not a policy):")
        for r in unhealthy[:10]:
            print(f"    {r.pacing}|{r.melon} seed={r.seed} vs {r.opponent}: "
                  f"postcond={r.postcondition_failures} discards={r.shed_discards}")
    else:
        print(f"  all {len(results)} episodes clean (postcondition_failures=0, shed_discards=0)")

    for opponent in opponents:
        report_cells(results, opponent)
        report_margins(results, opponent)

    print(f"\nTotal wall-clock: {time.perf_counter() - started:.0f}s")


if __name__ == "__main__":
    main()
