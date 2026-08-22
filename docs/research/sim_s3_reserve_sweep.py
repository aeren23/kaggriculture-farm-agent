"""S-3: sweep the strawberry daily planting reservation (`sim_s3_strawberry_reserve.py`).

Learned from S-2 (`docs/plans/step1-unpin-plumbing.md` s8): a 3-seed scoping run of a
plausible-looking fix read as a clean win in both arms and reversed decisively at 8 seeds
(sd more than doubled, worst seed fell below baseline's own worst). **This script goes
straight to 8 seeds for every reserve level** rather than repeating that round-trip.

Reserve levels 0 (must reproduce S-2's `absolute/shifted` cell exactly -- the harness
validity check) / 1 / 2 / 3 / 4, on the shifted portfolio (wheat=8, straw=8) only --
reserve is a structural no-op on the shipped portfolio (straw target 0 means nothing is
ever reserved), so there is nothing to learn by spending seeds on that cell again.

Also reports the `shifted`-portfolio health defect S-2 found (`animals_lost_unfed=3` at 8
seeds under the unmodified rule) per cell, since S-2 flagged it as needing its own
investigation before being trusted as a baseline -- if the reservation changes that
number, that is itself informative.

    uv run python docs/research/sim_s3_reserve_sweep.py            # 8 seeds (default)
    uv run python docs/research/sim_s3_reserve_sweep.py 1,2,3      # quick smoke test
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
import sim_s3_strawberry_reserve as reserve  # noqa: E402

SEEDS = tuple(int(s) for s in sys.argv[1].split(",")) if len(sys.argv) > 1 else (1, 2, 3, 4, 5, 6, 7, 8)
RESERVE_LEVELS = (0, 1, 2, 3, 4)
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

_orig_crop_targets = portfolio._crop_targets
STRAW_TARGET = [8]
WHEAT_TILES = [8]


def _crop_targets_with_strawberry(day, opponent_farm):
    targets = _orig_crop_targets(day, opponent_farm)
    if STRAW_TARGET[0] > 0 and not routing.planting_cutoff_passed("STRAWBERRY", day):
        targets["STRAWBERRY"] = STRAW_TARGET[0]
    return targets


def run_one(seed: int, mirror: bool) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": 30 * 24, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    rs = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="s3", opponent="x", player_index=i) for i in (0, 1)}

    peak = {"WHEAT": 0, "MELON": 0, "STRAWBERRY": 0, "herd": 0}
    unit_actions = idle = 0
    while not env.done:
        payloads = {}
        for i in (0, 1):
            if i == 1 and not mirror:
                payloads[i] = _PASS_ACTION
                continue
            parsed = state.parse_observation(env.state[i].observation)
            action, rs[i] = routing.route_turn(parsed, portfolio.decide(parsed), metrics[i], rs[i])
            payloads[i] = action
            if i == 0:
                acts = [action.get("farmer", ["PASS"]), *action.get("hands", [])]
                unit_actions += len(acts)
                idle += sum(1 for a in acts if a and a[0] == "PASS")
        farm = env.state[0].observation["farms"][0]
        tiles = [t for row in farm["tiles"] for t in row]
        for crop in ("WHEAT", "MELON", "STRAWBERRY"):
            n = sum(1 for t in tiles if routing._is_plant(t) and t.get("crop") == crop)
            peak[crop] = max(peak[crop], n)
        peak["herd"] = max(peak["herd"], sum(1 for t in tiles if routing._is_animal(t)))
        env.step([payloads[0], payloads[1]])

    collected = telemetry.collect_episode_metrics(env, 0, "s3", "x")
    return {
        "money": env.state[0].reward,
        "plost": collected.plants_lost_unwatered,
        "alost": collected.animals_lost_unfed,
        "idle_pct": 100.0 * idle / max(unit_actions, 1),
        **{f"peak_{k.lower()}": v for k, v in peak.items()},
    }


def report(label: str, rows: list[dict]) -> float:
    money = [r["money"] for r in rows]
    mean, sd, worst = statistics.mean(money), statistics.pstdev(money), min(money)
    plost, alost = sum(r["plost"] for r in rows), sum(r["alost"] for r in rows)
    health = "CLEAN" if (plost == 0 and alost == 0) else f"VIOLATION p={plost} a={alost}"
    print(f"    {label:20s} mean=${mean:>7.0f} sd=${sd:>6.0f} worst=${worst:>7.0f} "
          f"wheat={statistics.mean(r['peak_wheat'] for r in rows):>4.1f} "
          f"melon={statistics.mean(r['peak_melon'] for r in rows):>4.1f} "
          f"straw={statistics.mean(r['peak_strawberry'] for r in rows):>4.1f} "
          f"herd={statistics.mean(r['peak_herd'] for r in rows):>4.1f} "
          f"idle={statistics.mean(r['idle_pct'] for r in rows):>4.1f}%  {health}", flush=True)
    return mean


def main() -> None:
    portfolio._crop_targets = _crop_targets_with_strawberry
    orig_wheat = portfolio._WHEAT_TILES
    try:
        for arm, mirror in (("mirror", True), ("pass", False)):
            print(f"\n=== ARM: {arm} {'(DECISIVE)' if mirror else '(reported)'} ===")
            for level in RESERVE_LEVELS:
                reserve.apply(daily_reserve=level)
                portfolio._WHEAT_TILES = WHEAT_TILES[0]
                STRAW_TARGET[0] = 8
                rows = [run_one(s, mirror) for s in SEEDS]
                tag = " (=absolute, no-op check)" if level == 0 else ""
                report(f"reserve={level}{tag}", rows)
    finally:
        portfolio._crop_targets = _orig_crop_targets
        portfolio._WHEAT_TILES = orig_wheat
        reserve.revert()


if __name__ == "__main__":
    print("S-3: strawberry daily-reservation sweep, wheat=8 straw=8 (the 'shifted' portfolio).")
    print("reserve=0 MUST reproduce S-2's absolute/shifted cell exactly:")
    print("  mirror $37,384 (sd $4,922, worst $26,848, VIOLATION a=3); "
          "pass $56,574 (sd $2,343, worst $53,460, VIOLATION a=3)")
    print("HARD GATE: plants_lost_unwatered == 0 AND animals_lost_unfed == 0.\n")
    main()
