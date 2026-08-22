"""W-3 follow-up (docs/plans/step3-adopt-public-agent.md): before patching a second
LOW-path defect ((0,3), seed 6) or characterizing every no-op class, measure the
actual SCOPE of the problem across many more seeds -- rule 7's lesson from this exact
investigation (4 seeds said LOW was clean; 8 seeds found a second defect) says do not
trust another small sample before deciding whether more patching is worthwhile.

Records, per seed: which expert fired, plost/alost, silent_no_ops, and the exact
tile(s) any plant loss occurred at -- so repeated tiles across seeds (a small, bounded
defect set) can be told apart from a new tile every time (an open-ended one).

    uv run python docs/research/bench_3094_scope_sweep.py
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
    spec = importlib.util.spec_from_file_location("m3094_scope", PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _plant_loss_tiles(env):
    tiles = []
    for turn in range(1, len(env.steps)):
        farm_before = env.steps[turn - 1][0].observation.farms[0]
        farm_after = env.steps[turn][0].observation.farms[0]
        is_day_boundary = turn % TURNS_PER_DAY == 0
        if not is_day_boundary:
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
                        tiles.append((x, y, bt.get("crop")))
    return tiles


def main():
    all_loss_tiles = {}  # (x,y,crop) -> count of seeds it appeared in
    expert_counts = {"low": 0, "high": 0}
    rows = []
    for seed in SEEDS:
        m = _load_agent()
        env = make("kaggriculture", configuration={
            "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        }, debug=False)
        env.run([m.agent, "starter"])
        metrics = telemetry.collect_episode_metrics(env, 0, "3094", "starter")
        expert = m._E279_STATE[0].get("expert") or "low"
        expert_counts[expert] += 1
        loss_tiles = _plant_loss_tiles(env) if metrics.plants_lost_unwatered else []
        for t in loss_tiles:
            all_loss_tiles[t] = all_loss_tiles.get(t, 0) + 1
        rows.append((seed, expert, metrics.plants_lost_unwatered, metrics.animals_lost_unfed,
                     metrics.silent_no_ops, loss_tiles))
        print(f"seed={seed:>3} expert={expert:<4} plost={metrics.plants_lost_unwatered} "
              f"alost={metrics.animals_lost_unfed} silent_no_ops={metrics.silent_no_ops} "
              f"tiles={loss_tiles}")

    print(f"\nExpert split: {expert_counts}")
    low_rows = [r for r in rows if r[1] == "low"]
    high_rows = [r for r in rows if r[1] == "high"]
    print(f"\nLOW ({len(low_rows)} seeds): "
          f"plost>0 in {sum(1 for r in low_rows if r[2] > 0)}, "
          f"alost>0 in {sum(1 for r in low_rows if r[3] > 0)}, "
          f"mean silent_no_ops={sum(r[4] for r in low_rows)/max(1,len(low_rows)):.1f}")
    print(f"HIGH ({len(high_rows)} seeds): "
          f"plost>0 in {sum(1 for r in high_rows if r[2] > 0)}, "
          f"alost>0 in {sum(1 for r in high_rows if r[3] > 0)}, "
          f"mean silent_no_ops={sum(r[4] for r in high_rows)/max(1,len(high_rows)):.1f}")

    print("\nDistinct LOW-path loss tiles across all seeds (tile -> seed-count):")
    for tile, count in sorted(all_loss_tiles.items(), key=lambda kv: -kv[1]):
        print(f"  {tile}: {count}")


if __name__ == "__main__":
    main()
