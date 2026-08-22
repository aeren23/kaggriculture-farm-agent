"""S-2 (docs/plans/step1-unpin-plumbing.md s7): the planting-priority factorial.

S-1b found the actual blocker on the wheat/strawberry portfolio: `_plant_crop` awards each
scarce planting slot to the largest ABSOLUTE deficit, so a crop with a small target
(STRAWBERRY, 8) never wins against a crop with a large one (MELON, 15) -- 16 strawberry
seeds bought, ~2 ever planted, `BUDGET_ZERO`/`BUDGET_PARTIAL` firing 0 times. The
docstring claims a PROPORTIONAL rule ("largest proportional deficit... interleaves
crops"); the code implements an absolute one. This crosses the two rules with the two
portfolios from S-1, because per the local-optimum analysis's central lesson a priority
rule measured on the shipped portfolio alone (straw target 0) cannot say anything about
what it does once a crop the shipped portfolio never wants is actually asked for.

Factors:
  priority in {absolute (shipped), proportional (as the docstring describes)}
  portfolio in {shipped (wheat=16, straw=0), shifted (wheat=8, straw=8)}

Reports mean/sd/worst (W2g), the hard gate, and -- because a priority change reorders
EVERY crop, not only strawberry -- peak tiles for wheat, melon and strawberry together, so
a fix that plants strawberry by starving wheat or melon is visible rather than assumed
away.

    uv run python docs/research/sim_s2_planting_priority.py           # 3-seed scoping
    uv run python docs/research/sim_s2_planting_priority.py 1,2,3,4,5,6,7,8
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import actions, portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = tuple(int(s) for s in sys.argv[1].split(",")) if len(sys.argv) > 1 else (1, 2, 3)
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

PORTFOLIOS = (("shipped", 16, 0), ("shifted", 8, 8))

_orig_plant_crop = routing._plant_crop
_orig_crop_targets = portfolio._crop_targets
STRAW_TARGET = [0]


def _crop_targets_with_strawberry(day, opponent_farm):
    targets = _orig_crop_targets(day, opponent_farm)
    n = STRAW_TARGET[0]
    if n > 0 and not routing.planting_cutoff_passed("STRAWBERRY", day):
        targets["STRAWBERRY"] = n
    return targets


def _plant_crop_proportional(metrics, farm, private, position, target, tile, day, intent, plant_reserved):
    """`_plant_crop` with the docstring's claimed rule actually implemented:
    largest *proportional* deficit, not absolute."""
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


def run_one(seed: int, mirror: bool) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": 30 * 24, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    rs = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="s2", opponent="x", player_index=i) for i in (0, 1)}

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

    collected = telemetry.collect_episode_metrics(env, 0, "s2", "x")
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
    print(f"    {label:26s} mean=${mean:>7.0f} sd=${sd:>6.0f} worst=${worst:>7.0f} "
          f"wheat={statistics.mean(r['peak_wheat'] for r in rows):>4.1f} "
          f"melon={statistics.mean(r['peak_melon'] for r in rows):>4.1f} "
          f"straw={statistics.mean(r['peak_strawberry'] for r in rows):>4.1f} "
          f"herd={statistics.mean(r['peak_herd'] for r in rows):>4.1f} "
          f"idle={statistics.mean(r['idle_pct'] for r in rows):>4.1f}%  {health}", flush=True)
    return mean


def main() -> None:
    portfolio._crop_targets = _crop_targets_with_strawberry
    orig_wheat = portfolio._WHEAT_TILES
    results: dict[tuple[str, str, str], float] = {}
    try:
        for arm, mirror in (("mirror", True), ("pass", False)):
            print(f"\n=== ARM: {arm} {'(DECISIVE)' if mirror else '(reported)'} ===")
            for rule_name, rule_fn in (("absolute (SHIPPED)", _orig_plant_crop),
                                       ("proportional", _plant_crop_proportional)):
                print(f"  -- priority rule: {rule_name}")
                routing._plant_crop = rule_fn
                for pname, wheat, straw in PORTFOLIOS:
                    portfolio._WHEAT_TILES = wheat
                    STRAW_TARGET[0] = straw
                    rows = [run_one(s, mirror) for s in SEEDS]
                    tag = " (SHIPPED)" if (rule_name.startswith("absolute") and pname == "shipped") else ""
                    results[(arm, rule_name, pname)] = report(f"{pname}{tag}", rows)
    finally:
        routing._plant_crop = _orig_plant_crop
        portfolio._crop_targets = _orig_crop_targets
        portfolio._WHEAT_TILES = orig_wheat
        STRAW_TARGET[0] = 0

    print("\n=== INTERACTION: does the rule change only matter once strawberry is asked for? (mirror) ===")
    base = results[("mirror", "absolute (SHIPPED)", "shipped")]
    print(f"  baseline (absolute/shipped) = ${base:,.0f}")
    for rule_name in ("proportional",):
        rule_alone = results[("mirror", rule_name, "shipped")] - base
        portfolio_alone = results[("mirror", "absolute (SHIPPED)", "shifted")] - base
        joint = results[("mirror", rule_name, "shifted")] - base
        print(f"  {rule_name:14s}: rule_alone={rule_alone:+8.0f}  portfolio_alone={portfolio_alone:+8.0f}  "
              f"additive={rule_alone + portfolio_alone:+8.0f}  JOINT={joint:+8.0f}  "
              f"interaction={joint - (rule_alone + portfolio_alone):+8.0f}")


if __name__ == "__main__":
    print("S-2: planting-priority (absolute vs proportional deficit) x portfolio factorial.")
    print("Control = absolute/shipped. Reference (shipped, 8 seeds): "
          "mirror $49,834 (sd $3,311, worst $43,898); pass $68,221 (sd $4,874, worst $61,852)")
    print("HARD GATE: plants_lost_unwatered == 0 AND animals_lost_unfed == 0.\n")
    main()
