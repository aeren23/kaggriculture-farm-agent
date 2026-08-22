"""W-2a: sub-classifies `bench_idle_audit.py`'s B_TASK_STARVED bucket by its real cause.

W-1 (`docs/plans/contested-market-benchmark.md` §3) found 91-100% of our PASS actions are
"task starved": tasks exist in `scan_tasks`'s output, but the unit ends the turn with no
assignment. **That framing was too coarse to act on, and one of its readings was wrong.**

`scan_tasks` appends every `None` tile to BOTH `tasks["PLANT"]` and `tasks["BUILD"]`
(`agent/routing.py:331-333`). So while any tile on the board is empty, `total_tasks > 0`
unconditionally -- which is why W-1's `A_NOTHING_TO_DO` bucket read exactly zero in all
three seeds. That is an artifact of the scan's shape, not evidence that real work always
exists. The tiles counted may be gated off by `_can_plant`/`_can_build` and therefore not
assignable to anyone.

This script closes that gap by instrumenting the actual decision points rather than their
aggregate output. It patches, as module attributes (the standing override rule):

  * `routing._pick_task`  -- records, on every `None` return, which tiers still had
                             UNCLAIMED candidates and which of those were disallowed.
  * `routing._can_plant`  -- records which of its four early-returns fired, so a
                             PLANT-gated starvation can be attributed to the specific
                             gate (hour cutoff / crop-tile cap / water-flow cap / seeds).

Buckets (mutually exclusive, evaluated in this order):

    P_PLANT_GATED    unclaimed PLANT candidates existed, `can_plant` was False
    P_BUILD_GATED    unclaimed BUILD candidates existed, `can_build` was False
    P_FEED_CAPPED    unclaimed FEED candidates existed, `feeders < feeders_allowed` False
    P_ALL_CLAIMED    every tier's candidates were already taken by other units -- the
                     genuine "more crew than work" case
    P_NO_CANDIDATES  no tier had any candidate at all (true idle board)

Analysis only -- changes no agent code.

    uv run python docs/research/bench_starvation_breakdown.py 3000,3001,3002
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import routing  # noqa: E402

REASONS: "collections.Counter[str]" = collections.Counter()
REASON_BY_HOUR: dict[str, "collections.Counter[int]"] = collections.defaultdict(collections.Counter)
PLANT_GATE: "collections.Counter[str]" = collections.Counter()
CURRENT_HOUR = [0]

_orig_pick_task = routing._pick_task
_orig_can_plant = routing._can_plant
_orig_refresh = routing.refresh_assignments


def _can_plant_probe(farm, private, day, hour, n_units, plantings_this_turn=0):
    """Mirrors `_can_plant`'s branch order exactly, recording which gate fires first."""
    if hour > routing._LAST_PLANTING_HOUR:
        PLANT_GATE["1_hour_cutoff"] += 1
        return False
    growing_weight = sum(
        routing.constants.CROP_WATERING_WEIGHTS.get(tile.get("crop"), 1.0)
        for row in farm["tiles"] for tile in row
        if routing._is_plant(tile)
    )
    if growing_weight >= n_units * routing._CROP_TILES_PER_UNIT:
        PLANT_GATE["2_crop_tile_cap"] += 1
        return False
    unwatered = sum(
        1 for row in farm["tiles"] for tile in row
        if routing._is_plant(tile) and not tile.get("watered_today")
    )
    if unwatered + plantings_this_turn > n_units * routing.constants.WATER_FLOW_CAP_PER_UNIT:
        PLANT_GATE["3_water_flow_cap"] += 1
        return False
    if not any(
        n > 0 and not routing.planting_cutoff_passed(crop, day)
        for crop, n in private["seeds"].items()
    ):
        PLANT_GATE["4_no_usable_seeds"] += 1
        return False
    PLANT_GATE["0_allowed"] += 1
    return True


def _refresh_probe(router_state, farm, private, tasks, positions, day, hour):
    CURRENT_HOUR[0] = hour
    return _orig_refresh(router_state, farm, private, tasks, positions, day, hour)


def _pick_task_probe(position, tasks, taken, can_feed, can_plant, can_build,
                     deliver_target, tier_order, farm):
    result = _orig_pick_task(position, tasks, taken, can_feed, can_plant, can_build,
                             deliver_target, tier_order, farm)
    if result is not None:
        return result

    def unclaimed(tier: str) -> int:
        return sum(1 for xy in tasks.get(tier, []) if xy not in taken)

    hour = CURRENT_HOUR[0]
    if unclaimed("PLANT") and not can_plant:
        reason = "P_PLANT_GATED"
    elif unclaimed("BUILD") and not can_build:
        reason = "P_BUILD_GATED"
    elif unclaimed("FEED") and not can_feed:
        reason = "P_FEED_CAPPED"
    elif any(unclaimed(t) for t in tier_order if t != "DELIVER"):
        reason = "P_ALL_CLAIMED"      # unreachable by construction; kept as a tripwire
    else:
        reason = "P_NO_CANDIDATES"
    REASONS[reason] += 1
    REASON_BY_HOUR[reason][hour] += 1
    return None


def run(seed: int, opponent: str = "pass") -> tuple[float, float]:
    REASONS.clear()
    REASON_BY_HOUR.clear()
    PLANT_GATE.clear()
    routing._pick_task = _pick_task_probe
    routing._can_plant = _can_plant_probe
    routing.refresh_assignments = _refresh_probe
    try:
        env = make(
            "kaggriculture",
            configuration={"episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24},
            debug=False,
        )
        env.run(["main.py", opponent])
        return env.state[0].reward, env.state[1].reward
    finally:
        routing._pick_task = _orig_pick_task
        routing._can_plant = _orig_can_plant
        routing.refresh_assignments = _orig_refresh


if __name__ == "__main__":
    seeds = [int(s) for s in (sys.argv[1].split(",") if len(sys.argv) > 1 else ["3000", "3001", "3002"])]
    opponent = sys.argv[2] if len(sys.argv) > 2 else "pass"
    for seed in seeds:
        our_reward, opp_reward = run(seed, opponent)
        total = sum(REASONS.values())
        print(f"\n=== seed {seed} vs {opponent}: us=${our_reward:,.0f}  "
              f"unassigned-unit-turns={total} ===")
        for reason, n in REASONS.most_common():
            print(f"  {reason:18s} {n:>6}  ({100*n/max(total,1):5.1f}%)")
        print("  _can_plant gate that fired first (all calls, not only starved ones):")
        gate_total = sum(PLANT_GATE.values())
        for gate, n in sorted(PLANT_GATE.items()):
            print(f"    {gate:20s} {n:>6}  ({100*n/max(gate_total,1):5.1f}%)")
        print("  dominant reason by hour-of-day:")
        for reason, _ in REASONS.most_common(3):
            row = " ".join(f"{REASON_BY_HOUR[reason].get(h,0):>4}" for h in range(24))
            print(f"    {reason:16s} {row}")
