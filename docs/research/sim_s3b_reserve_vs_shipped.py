"""S-3b: does the strawberry reservation beat the ACTUAL shipped agent -- not a crippled
control?

S-3 (`sim_s3_reserve_sweep.py`) validated the reservation mechanism against the `shifted`
portfolio (wheat cut 16->8 so strawberry could be funded at all), and every reserve level
1-4 beat that portfolio's own reserve=0 cell decisively, in both arms, while also curing an
`animals_lost_unfed=3` defect the wheat cut had introduced. But the `shifted` portfolio
itself is not a candidate to ship -- even its best cell trails the REAL shipped baseline by
-$5,710 mirror / -$13,478 `pass`, because halving wheat costs more than the reservation
recovers (consistent with J-1's factorial: wheat alone at 8 tiles is -$5,299 mirror).

**This is the test that actually matters:** leave `portfolio._WHEAT_TILES` at its shipped
16, unchanged, and add STRAWBERRY on top via the reservation, at a modest target. If this
loses too, the reservation mechanism -- though it correctly fixes the planting-starvation
defect S-1b diagnosed -- still does not turn strawberry into a winning line at any scale
reachable through Layer B's current throughput, and the standing NO-GO
(`simulation-results-strawberry-portfolio.md`) is confirmed for a third, independent
reason (silent starvation was reason one, melon/wheat displacement was reason two, this
would be reason three: sufficient crew throughput exists but the tile still doesn't pay).

Sweep: strawberry target in {4, 8} x daily reserve in {1, 2}, wheat=16 (SHIPPED, untouched)
throughout, 8 seeds, both arms.

    uv run python docs/research/sim_s3b_reserve_vs_shipped.py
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
STRAW_TARGETS = (4, 8)
RESERVE_LEVELS = (1, 2)
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

_orig_crop_targets = portfolio._crop_targets
STRAW_TARGET = [0]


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
    metrics = {i: EpisodeMetrics(strategy_tag="s3b", opponent="x", player_index=i) for i in (0, 1)}

    peak = {"WHEAT": 0, "MELON": 0, "STRAWBERRY": 0, "herd": 0}
    while not env.done:
        payloads = {}
        for i in (0, 1):
            if i == 1 and not mirror:
                payloads[i] = _PASS_ACTION
                continue
            parsed = state.parse_observation(env.state[i].observation)
            action, rs[i] = routing.route_turn(parsed, portfolio.decide(parsed), metrics[i], rs[i])
            payloads[i] = action
        farm = env.state[0].observation["farms"][0]
        tiles = [t for row in farm["tiles"] for t in row]
        for crop in ("WHEAT", "MELON", "STRAWBERRY"):
            n = sum(1 for t in tiles if routing._is_plant(t) and t.get("crop") == crop)
            peak[crop] = max(peak[crop], n)
        peak["herd"] = max(peak["herd"], sum(1 for t in tiles if routing._is_animal(t)))
        env.step([payloads[0], payloads[1]])

    collected = telemetry.collect_episode_metrics(env, 0, "s3b", "x")
    return {
        "money": env.state[0].reward,
        "plost": collected.plants_lost_unwatered,
        "alost": collected.animals_lost_unfed,
        **{f"peak_{k.lower()}": v for k, v in peak.items()},
    }


def report(label: str, rows: list[dict], vs_mean: float, vs_worst: float) -> float:
    money = [r["money"] for r in rows]
    mean, sd, worst = statistics.mean(money), statistics.pstdev(money), min(money)
    plost, alost = sum(r["plost"] for r in rows), sum(r["alost"] for r in rows)
    health = "CLEAN" if (plost == 0 and alost == 0) else f"VIOLATION p={plost} a={alost}"
    print(f"    {label:26s} mean=${mean:>7.0f} ({mean - vs_mean:+7.0f} vs shipped) sd=${sd:>6.0f} "
          f"worst=${worst:>7.0f} ({worst - vs_worst:+7.0f} vs shipped worst) "
          f"melon={statistics.mean(r['peak_melon'] for r in rows):>4.1f} "
          f"straw={statistics.mean(r['peak_strawberry'] for r in rows):>4.1f} "
          f"herd={statistics.mean(r['peak_herd'] for r in rows):>4.1f}  {health}", flush=True)
    return mean


def main() -> None:
    assert portfolio._WHEAT_TILES == 16, "shipped _WHEAT_TILES moved; re-baseline first"
    portfolio._crop_targets = _crop_targets_with_strawberry
    try:
        for arm, mirror, ref_mean, ref_worst in (
            ("mirror", True, 49834, 43898), ("pass", False, 68221, 61852),
        ):
            print(f"\n=== ARM: {arm} {'(DECISIVE)' if mirror else '(reported)'} -- "
                  f"shipped reference ${ref_mean:,} (worst ${ref_worst:,}) ===")
            STRAW_TARGET[0] = 0
            reserve.revert()
            rows = [run_one(s, mirror) for s in SEEDS]
            report("straw=0 (SHIPPED, control)", rows, ref_mean, ref_worst)
            for target in STRAW_TARGETS:
                for level in RESERVE_LEVELS:
                    STRAW_TARGET[0] = target
                    reserve.apply(daily_reserve=level)
                    rows = [run_one(s, mirror) for s in SEEDS]
                    report(f"straw={target} reserve={level}", rows, ref_mean, ref_worst)
    finally:
        portfolio._crop_targets = _orig_crop_targets
        STRAW_TARGET[0] = 0
        reserve.revert()


if __name__ == "__main__":
    print("S-3b: strawberry reservation ON TOP OF the shipped wheat=16 -- vs the REAL shipped baseline.")
    print("HARD GATE: plants_lost_unwatered == 0 AND animals_lost_unfed == 0.\n")
    main()
