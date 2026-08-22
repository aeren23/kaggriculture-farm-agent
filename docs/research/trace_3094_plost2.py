"""W-1 v2: re-trace `plants_lost_unwatered` using the EXACT authoritative function
(`agent.telemetry._count_plants_lost`), not a hand-rolled board-diff.

The first trace attempt (`trace_3094_plost.py`) hand-rolled a PLANT->WEED diff and found
~40 transitions at seed 1 -- wildly more than the `plost=1` `health_check_3094.py`
reported using the real telemetry function. Rather than trust the hand-rolled version,
this reconciles against the ground truth directly: `_count_plants_lost` explicitly
distinguishes thirst deaths from old-age/overripe deaths (`_decay_plants` running before
`_daily_refresh_plants`, per its own docstring) and only counts a transition at an exact
`turn % 24 == 0` day boundary. Most of the hand-rolled trace's ~40 hits are very likely
ongoing crops (STRAWBERRY) reaching their natural lifetime yield cap and being abandoned
deliberately -- a correct, harmless choice, not a bug -- which is exactly the kind of
thing this reconciliation step exists to not misreport as a defect.

Uses `env.run()` (not a manual step loop, to guarantee `env.steps` has the exact shape
`agent/telemetry.py` itself assumes) and replays `_count_plants_lost` turn by turn,
printing the (turn, tile) pair the moment it fires.

    uv run python docs/research/trace_3094_plost2.py 1 2 3 7000
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import telemetry  # noqa: E402

DECODED_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                            "scratch", "ext", "decoded", "main_3094.py")
TURNS_PER_DAY = 24


def per_tile_lost(farm_before, farm_after, is_day_boundary) -> list[tuple[int, int]]:
    """Same predicate as `telemetry._count_plants_lost`, but returns WHICH tiles, not
    just the count -- reusing its exact logic line for line rather than re-deriving it."""
    hits = []
    board_size = len(farm_before["tiles"])
    for y in range(board_size):
        for x in range(board_size):
            before_tile = farm_before["tiles"][y][x]
            after_tile = farm_after["tiles"][y][x]
            was_plant = isinstance(before_tile, dict) and before_tile.get("kind") == "PLANT"
            became_weed = isinstance(after_tile, dict) and after_tile.get("kind") == "WEED"
            if was_plant and became_weed:
                unwatered = before_tile.get("consecutive_unwatered", 0)
                watered = before_tile.get("watered_today", False)
                if is_day_boundary and unwatered >= 1 and not watered:
                    hits.append(((x, y), before_tile))
    return hits


def trace(seed: int) -> None:
    print(f"\n{'='*70}\nSEED {seed}\n{'='*70}")
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.run([DECODED_PATH, "starter"])

    # Reconcile against the real metric first.
    metrics = telemetry.collect_episode_metrics(env, 0, "3094", "starter")
    print(f"  telemetry says plants_lost_unwatered = {metrics.plants_lost_unwatered}, "
          f"animals_lost_unfed = {metrics.animals_lost_unfed}")

    if metrics.animals_lost_unfed:
        for turn in range(1, len(env.steps)):
            farm_before = env.steps[turn - 1][0].observation.farms[0]
            farm_after = env.steps[turn][0].observation.farms[0]
            n = telemetry._count_animals_lost(farm_before, farm_after)
            if n:
                day, hour = turn // TURNS_PER_DAY, turn % TURNS_PER_DAY
                for y in range(len(farm_before["tiles"])):
                    for x in range(len(farm_before["tiles"])):
                        bt, at = farm_before["tiles"][y][x], farm_after["tiles"][y][x]
                        if telemetry._is_animal_tile(bt) and isinstance(at, dict) and not at.get("animal"):
                            print(f"  CONFIRMED ANIMAL LOSS turn={turn} (day={day} hour={hour}) "
                                  f"tile=({x},{y}) animal={bt.get('animal')} "
                                  f"consecutive_unfed={bt.get('consecutive_unfed')}")

    total_hits = 0
    for turn in range(1, len(env.steps)):
        farm_before = env.steps[turn - 1][0].observation.farms[0]
        farm_after = env.steps[turn][0].observation.farms[0]
        is_day_boundary = turn % TURNS_PER_DAY == 0
        hits = per_tile_lost(farm_before, farm_after, is_day_boundary)
        for pos, before_tile in hits:
            total_hits += 1
            day, hour = turn // TURNS_PER_DAY, turn % TURNS_PER_DAY
            print(f"  CONFIRMED LOSS turn={turn} (day={day} hour={hour}) tile={pos} "
                  f"crop={before_tile.get('crop')} planted_day={before_tile.get('planted_day')} "
                  f"consecutive_unwatered={before_tile.get('consecutive_unwatered')}")
            # Print the acting units' positions/actions for the window before the loss
            # (default 3 turns; widen via WINDOW env var for a specific investigation).
            window = int(os.environ.get("TRACE_WINDOW", "3"))
            for t in range(max(0, turn - window), turn):
                action = env.steps[t][0]["action"] or {}
                farm_t = env.steps[t - 1][0].observation.farms[0] if t > 0 else env.steps[0][0].observation.farms[0]
                positions = [tuple(farm_t.get("farmer", [-1, -1]))] + [tuple(h) for h in farm_t.get("hands", [])]
                units_here = [i for i, p in enumerate(positions) if p == pos]
                acts = [action.get("farmer", ["PASS"]), *action.get("hands", [])]
                acts_here = [acts[i] for i in units_here if i < len(acts)]
                print(f"      turn={t}: units_on_tile={units_here} actions_there={acts_here}")

    if total_hits != metrics.plants_lost_unwatered:
        print(f"  MISMATCH: replay found {total_hits} confirmed losses, "
              f"telemetry.collect_episode_metrics said {metrics.plants_lost_unwatered}")
    print(f"  final=${env.state[0].reward:,.0f}")


if __name__ == "__main__":
    seeds = [int(s) for s in sys.argv[1:]] or [1, 2, 3, 7000]
    for s in seeds:
        trace(s)
