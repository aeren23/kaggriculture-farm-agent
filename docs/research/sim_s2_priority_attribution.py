"""S-2b: why the proportional planting-priority rule wins even at straw=0.

S-2 found `proportional` beats shipped `absolute` on the UNCHANGED shipped portfolio
(wheat=16, straw=0) in both arms: mirror $47,128 -> $51,579, `pass` $65,558 -> $69,119,
sd falling in both. That is a health-clean, both-arms-positive move that never touches
strawberry at all -- a candidate discovered as a side effect of S-2's design, not its
target.

Traces per-day planted tile counts for WHEAT, CARROT and MELON under both rules, same
seed, shipped crop targets (WHEAT=16, CARROT=14 pre-day-15, MELON~15), to see which crop's
interleaving actually changes.

    uv run python docs/research/sim_s2_priority_attribution.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import actions, portfolio, routing, state  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

_orig_plant_crop = routing._plant_crop


def _plant_crop_proportional(metrics, farm, private, position, target, tile, day, intent, plant_reserved):
    seeds = private["seeds"]
    best_crop, best_deficit = None, 0.0
    for crop, target_count in intent.crop_targets.items():
        if routing.planting_cutoff_passed(crop, day):
            continue
        remaining = seeds.get(crop, 0) - plant_reserved.get(crop, 0)
        if remaining <= 0:
            continue
        planted = routing._planted_tile_count(farm, crop)
        deficit = (target_count - planted) / max(target_count, 1)
        if deficit > best_deficit:
            best_crop, best_deficit = crop, deficit
    if best_crop is None:
        return ["PASS"]
    plant_reserved[best_crop] = plant_reserved.get(best_crop, 0) + 1
    return actions.guarded_plant(metrics, position, target, tile, seeds, best_crop)


def trace(seed: int, rule_name: str, rule_fn) -> None:
    routing._plant_crop = rule_fn
    env = make("kaggriculture", configuration={
        "episodeSteps": 30 * 24, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    rs = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="s2b", opponent="x", player_index=i) for i in (0, 1)}
    print(f"\n=== seed {seed}, rule={rule_name} ===")
    print(f"{'day':>3} {'money':>7} {'wheat':>5} {'carrot':>6} {'melon':>5} {'herd':>4}")
    prev_day = -1
    while not env.done:
        obs0 = env.state[0].observation
        day = obs0.day
        if day != prev_day:
            farm = obs0.farms[0]
            tiles = [t for row in farm["tiles"] for t in row]
            counts = {c: sum(1 for t in tiles if routing._is_plant(t) and t.get("crop") == c)
                      for c in ("WHEAT", "CARROT", "MELON")}
            herd = sum(1 for t in tiles if routing._is_animal(t))
            print(f"{day:>3} {farm['money']:>7.0f} {counts['WHEAT']:>5} {counts['CARROT']:>6} "
                  f"{counts['MELON']:>5} {herd:>4}")
            prev_day = day
            if day > 16:
                break
        payloads = {}
        for i in (0, 1):
            parsed = state.parse_observation(env.state[i].observation)
            a, rs[i] = routing.route_turn(parsed, portfolio.decide(parsed), metrics[i], rs[i])
            payloads[i] = a
        env.step([payloads[0], payloads[1]])
    routing._plant_crop = _orig_plant_crop


if __name__ == "__main__":
    for rule_name, rule_fn in (("absolute (SHIPPED)", _orig_plant_crop),
                               ("proportional", _plant_crop_proportional)):
        trace(1, rule_name, rule_fn)
