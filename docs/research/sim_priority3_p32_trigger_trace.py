"""Diagnoses why P3-2's spike trigger (_growing_tile_weight >= n_units * _CROP_TILES_PER_UNIT)
never fires on the shipped baseline, despite sim_priority3_land_utilization.py showing peak
tiles used (plants + structures) pinned at 37. Traces the plant-only weight, the structure
count, and n_units*_CROP_TILES_PER_UNIT side by side, baseline seed 1, pass arm.

    uv run python docs/research/sim_priority3_p32_trigger_trace.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEED = 1
SEASON_DAYS = 30
TPD = 24
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def _is_structure(tile):
    return isinstance(tile, dict) and tile.get("kind") in ("PASTURE", "COOP")


def main() -> None:
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": SEED, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_state = RouterState()
    metrics = EpisodeMetrics(strategy_tag="t", opponent="pass", player_index=0)

    max_gap = None
    last_day = None
    while not env.done:
        obs0 = env.state[0].observation
        day, hour = obs0.day, obs0.hour
        parsed = state.parse_observation(obs0)
        intent = portfolio.decide(parsed)

        if hour == 1:
            farm = parsed.my_farm
            n_units = 1 + len(farm["hands"])
            plant_weight = routing._growing_tile_weight(farm)
            structures = sum(1 for row in farm["tiles"] for t in row if _is_structure(t))
            unwatered = sum(
                1 for row in farm["tiles"] for t in row
                if routing._is_plant(t) and not t.get("watered_today")
            )
            ceiling = n_units * routing._CROP_TILES_PER_UNIT
            water_cap = n_units * __import__("agent.constants", fromlist=["constants"]).WATER_FLOW_CAP_PER_UNIT
            gap = ceiling - plant_weight
            if day != last_day:
                print(f"day={day:2d} n_units={n_units:2d} plant_weight={plant_weight:5.1f} "
                      f"structures={structures:3d} unwatered={unwatered:3d} "
                      f"crop_cap={ceiling:5.1f} water_cap={water_cap:5.1f} "
                      f"gap_to_crop_cap={gap:6.1f}")
                last_day = day
            if max_gap is None or gap < max_gap:
                max_gap = gap

        action, router_state = routing.route_turn(parsed, intent, metrics, router_state)
        env.step([action, _PASS_ACTION])

    print(f"\nTightest gap to crop-tile ceiling across the whole season: {max_gap:.1f}")
    print("(the trigger needs this to reach <= 0 at some hour==1 to ever fire)")


if __name__ == "__main__":
    main()
