"""Priority 3 scoping: is the second quadrant actually used?

`LAND_TARGET_QUADRANTS = 2` was swept against **3** (constants.py's evidence block: 3
loses $900-$10,205 depending on configuration, and breaks the health gate vs. mirror), but
never against **1**. The constant's own comment argues "more land is more watering
obligation with no more hands" -- that reasoning points downward as well as upward, and the
downward direction has never been measured.

This measures *utilization* rather than money: how many of the 50 unlocked tiles the
shipped agent actually has in productive use (growing crops + animal structures) at peak
and on average. If peak usage fits inside a single 25-tile quadrant, the second quadrant is
$1,000 of opening capital buying tiles the crew never reaches -- which is exactly Priority
3's stated premise ("a quadrant our crew can't fill, 30 tiles empty daily"), and would make
a 2-vs-1 sweep the real content of that priority.

    uv run python docs/research/sim_priority3_land_utilization.py
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3)
SEASON_DAYS = 30
TPD = 24
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def _is_structure(tile):
    return isinstance(tile, dict) and tile.get("kind") in ("PASTURE", "COOP")


def run_one(seed: int, mirror: bool) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="p3", opponent="x", player_index=i) for i in (0, 1)}

    used_per_day, empty_per_day, unlocked_per_day = [], [], []
    while not env.done:
        obs0 = env.state[0].observation
        payloads = {}
        for index in (0, 1):
            if index == 1 and not mirror:
                payloads[index] = _PASS_ACTION
                continue
            parsed = state.parse_observation(env.state[index].observation)
            action, router_states[index] = routing.route_turn(
                parsed, portfolio.decide(parsed), metrics[index], router_states[index]
            )
            payloads[index] = action

        if obs0.hour == 12:  # midday sample -- after the morning planting window
            farm = obs0.farms[0]
            unlocked = sum(1 for row in farm["tiles"] for t in row if t != "LOCKED")
            plants = sum(1 for row in farm["tiles"] for t in row if routing._is_plant(t))
            structures = sum(1 for row in farm["tiles"] for t in row if _is_structure(t))
            empty = sum(1 for row in farm["tiles"] for t in row if t is None)
            used_per_day.append(plants + structures)
            empty_per_day.append(empty)
            unlocked_per_day.append(unlocked)

        env.step([payloads[0], payloads[1]])

    return {
        "money": env.state[0].reward,
        "peak_used": max(used_per_day),
        "mean_used": statistics.mean(used_per_day),
        "mean_empty": statistics.mean(empty_per_day),
        "unlocked": max(unlocked_per_day),
    }


if __name__ == "__main__":
    print("Shipped baseline (portfolio.decide), midday sample, LAND_TARGET_QUADRANTS=2")
    print("A 'quadrant' is 25 tiles. If peak_used fits well inside 25, quadrant 2 is idle capital.\n")
    for arm, mirror in (("mirror", True), ("pass", False)):
        rows = [run_one(s, mirror) for s in SEEDS]
        print(f"=== {arm} ===")
        for s, r in zip(SEEDS, rows):
            print(f"  seed={s} money=${r['money']:>8.0f} unlocked={r['unlocked']:3d} "
                  f"peak_used={r['peak_used']:3d} mean_used={r['mean_used']:5.1f} "
                  f"mean_empty={r['mean_empty']:5.1f}")
        print(f"  -> peak_used across seeds: {[r['peak_used'] for r in rows]}, "
              f"mean_used {statistics.mean(r['mean_used'] for r in rows):.1f} "
              f"of {rows[0]['unlocked']} unlocked\n")
