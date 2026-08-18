"""Traces `_seed_purchase_capacity`'s components (empty tiles, seeds held, growing
weight, crew headroom, resulting capacity) day-by-day for baseline seed 1, pass arm, to
find why the tile-count term alone regresses D1 pass from $68,221 to $62,240
(sim_priority2_w2e_ablation.py).

    uv run python docs/research/sim_priority2_w2e_capacity_trace.py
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

SEED = 2
SEASON_DAYS = 30
TPD = 24
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def main() -> None:
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": SEED, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_state = RouterState()
    metrics = EpisodeMetrics(strategy_tag="t", opponent="pass", player_index=0)

    last_day = None
    while not env.done:
        obs0 = env.state[0].observation
        day, hour = obs0.day, obs0.hour
        parsed = state.parse_observation(obs0)
        intent = portfolio.decide(parsed)

        if hour == 1 and day != last_day:
            farm = parsed.my_farm
            private = parsed.private
            n_units = 1 + len(farm["hands"])
            empty = routing._empty_tile_count(farm)
            held = sum(private["seeds"].values())
            growing = routing._growing_tile_weight(farm)
            crew_headroom = n_units * routing._CROP_TILES_PER_UNIT - growing
            cap = routing._seed_purchase_capacity(farm, private, intent, n_units)
            planted = {c: routing._planted_tile_count(farm, c) for c in intent.crop_targets}
            targets = dict(intent.crop_targets)
            herd = sum(1 for row in farm["tiles"] for t in row if routing._is_animal(t))
            shed_wheat = private["shed"].get("WHEAT", 0)
            farm_tiles = routing._farm_tile_count(farm)
            committed = sum(
                routing._planted_tile_count(farm, c) + private["seeds"].get(c, 0)
                for c in intent.crop_targets
            )
            print(f"herd={herd:2d} shedW={shed_wheat:3d} farm_tiles={farm_tiles:3d} "
                  f"committed={committed:3d} cow_target={intent.cow_target}")
            print(f"day={day:2d} n_units={n_units:2d} empty_tiles={empty:3d} seeds_held={held:3d} "
                  f"growing_wt={growing:5.1f} crew_headroom={crew_headroom:5.1f} -> CAP={cap:3d} | "
                  f"planted={planted} held_by_crop={dict(private['seeds'])} targets={targets}")
            last_day = day

        action, router_state = routing.route_turn(parsed, intent, metrics, router_state)
        env.step([action, _PASS_ACTION])

    collected = telemetry.collect_episode_metrics(env, 0, "t", "pass")
    print(f"\nFINAL: money=${env.state[0].reward:.0f} plost={collected.plants_lost_unwatered} "
          f"alost={collected.animals_lost_unfed}")


if __name__ == "__main__":
    main()
