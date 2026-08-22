"""W-4 side-finding (docs/plans/step3-adopt-public-agent.md): the mirror arm of the
clone-preemption benchmark surfaced 6 NEW plant losses (days 10-11) in 2 of 8 seeds --
tiles that do not fail in the pristine (unpatched) agent's own mirror match, and that
never appeared in any of this session's `starter`/reference-ladder testing. Every
plost=0 claim so far was measured against `starter` or the reference ladder, never
mirror self-play -- this is the first time that arm has been tried at all.

Measures scope BEFORE tracing a root cause, per the user's explicit direction and this
project's own repeated lesson (rule 7): how many of a wider seed sample actually show
this, which tiles, which turns, does it correlate with LOW/HIGH selection.

Uses file-path invocation for BOTH seats (not a shared bound-function callable), so each
side gets a fully independent module instance -- the same isolation two separate
competition submissions would actually have.

    uv run python docs/research/bench_3094_mirror_scope_sweep.py
"""
from __future__ import annotations

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import telemetry  # noqa: E402

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATH = os.path.join(REPO_ROOT, "scratch", "ext", "decoded", "main_3094_hardened.py")
SEEDS = list(range(1, 31))
TURNS_PER_DAY = 24


def _load_agent():
    spec = importlib.util.spec_from_file_location("m3094_mirror_scope", PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _plant_loss_tiles(env):
    tiles = []
    for turn in range(1, len(env.steps)):
        farm_before = env.steps[turn - 1][0].observation.farms[0]
        farm_after = env.steps[turn][0].observation.farms[0]
        if turn % TURNS_PER_DAY != 0:
            continue
        board_size = len(farm_before["tiles"])
        for y in range(board_size):
            for x in range(board_size):
                bt, at = farm_before["tiles"][y][x], farm_after["tiles"][y][x]
                was_plant = isinstance(bt, dict) and bt.get("kind") == "PLANT"
                became_weed = isinstance(at, dict) and at.get("kind") == "WEED"
                if was_plant and became_weed:
                    unwatered = bt.get("consecutive_unwatered", 0)
                    watered = bt.get("watered_today", False)
                    if unwatered >= 1 and not watered:
                        tiles.append((x, y, bt.get("crop"), turn))
    return tiles


def main():
    all_loss_tiles = {}
    rows = []
    for seed in SEEDS:
        m = _load_agent()  # only to query which expert this seed selects
        probe_env = make("kaggriculture", configuration={
            "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        }, debug=False)
        probe_env.run([m.agent, "starter"])
        expert = m._E279_STATE[0].get("expert") or "low"

        env = make("kaggriculture", configuration={
            "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        }, debug=False)
        env.run([PATH, PATH])
        metrics = telemetry.collect_episode_metrics(env, 0, "3094", "3094")
        loss_tiles = _plant_loss_tiles(env) if metrics.plants_lost_unwatered else []
        for t in loss_tiles:
            key = t[:3]
            all_loss_tiles[key] = all_loss_tiles.get(key, 0) + 1
        rows.append((seed, expert, metrics.plants_lost_unwatered, metrics.animals_lost_unfed, loss_tiles))
        print(f"seed={seed:>3} expert={expert:<4} plost={metrics.plants_lost_unwatered} "
              f"alost={metrics.animals_lost_unfed} tiles={loss_tiles} final=${env.state[0].reward:,.0f}")

    affected = [r for r in rows if r[2] > 0]
    print(f"\nSeeds with plost>0 in MIRROR: {len(affected)}/{len(rows)} -- {[r[0] for r in affected]}")
    print(f"Of those, expert selection: {[r[1] for r in affected]}")
    print("\nDistinct loss tiles across all seeds (tile -> seed-count):")
    for tile, count in sorted(all_loss_tiles.items(), key=lambda kv: -kv[1]):
        print(f"  {tile}: {count}")


if __name__ == "__main__":
    main()
