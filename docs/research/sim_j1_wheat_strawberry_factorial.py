"""J-1: the first FACTORIAL experiment this project has run. Wheat tiles x strawberry tiles.

**Why this design and not another single-variable sweep.** Every change tested in this
project's last ~10 days lost: strawberry at 5 allocations, sheep at 4 ratios, sell timing,
the crew ceiling at 5 mechanisms, land at 2 targets, the planting window at 4 values.
**When every one-factor perturbation loses in both directions, that is the mathematical
signature of a local optimum, not a run of bad luck** -- and no further one-factor test can
escape one. The meta line banks 2.6x our total from a configuration that is far away in
several coordinates at once (44 strawberry, 8 cow + 6 sheep, 967 bought wheat, 3 quadrants,
ramped crew), and every single step toward it crosses a valley.

The specific coupling this script tests comes from the external meta analysis's ledger
(`docs/analyzes/external-meta-analysis-2026-08-20.md` s4.1):

  * we plant 87 wheat seeds and buy 159 units; they plant 66 and buy **967**;
  * wheat is the cheapest good in the game, and W-2b measured that watering load is what
    displaces the animal husbandry that actually pays
    (`docs/plans/contested-market-benchmark.md` s4.4);
  * strawberry realizes **$261/unit** and was 37% of their gross.

So the hypothesis is a TRADE, not an addition: **wheat-growing is our crew sink; buying
feed instead frees the crew for strawberry, and strawberry pays for the wheat.** Each half
alone is known to lose -- strawberry alone was W2f's NO-GO (no crew for it), and dropping
wheat alone just removes revenue and adds cost. Only the interaction can win, which is
exactly what one-factor-at-a-time cannot see.

Both factors are patched as module attributes (P4-4's standing rule): `portfolio._WHEAT_TILES`
directly, and `portfolio._crop_targets` wrapped to inject STRAWBERRY. Feed supply is left to
the shipped `_wheat_topup_order`, untouched.

    uv run python docs/research/sim_j1_wheat_strawberry_factorial.py           # 3-seed scoping
    uv run python docs/research/sim_j1_wheat_strawberry_factorial.py 1,2,3,4,5,6,7,8
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_j1_topup_bootstrap as boot  # noqa: E402

SEEDS = tuple(int(s) for s in sys.argv[1].split(",")) if len(sys.argv) > 1 else (1, 2, 3)
# "shipped"   = `_wheat_topup_order` exactly as it ships (refuses to buy feed at herd 0)
# "bootstrap" = J-1c's substrate, that one guard relaxed. See sim_j1_topup_bootstrap.py.
SUBSTRATES = tuple((sys.argv[2] if len(sys.argv) > 2 else "shipped,bootstrap").split(","))
WHEAT_LEVELS = (16, 8, 0)     # 16 = shipped
STRAW_LEVELS = (0, 16)        # 0  = shipped
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

_orig_crop_targets = portfolio._crop_targets
STRAW_TARGET = [0]


def _crop_targets_with_strawberry(day, opponent_farm):
    targets = _orig_crop_targets(day, opponent_farm)
    n = STRAW_TARGET[0]
    if n > 0 and not routing.planting_cutoff_passed("STRAWBERRY", day):
        targets["STRAWBERRY"] = n
    return targets


def run_one(seed: int, mirror: bool) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": 30 * 24, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="j1", opponent="x", player_index=i) for i in (0, 1)}

    peak_herd = peak_straw = 0
    unit_actions = idle = 0
    while not env.done:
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
            if index == 0:
                acts = [action.get("farmer", ["PASS"]), *action.get("hands", [])]
                unit_actions += len(acts)
                idle += sum(1 for a in acts if a and a[0] == "PASS")

        farm = env.state[0].observation["farms"][0]
        tiles = [t for row in farm["tiles"] for t in row]
        peak_herd = max(peak_herd, sum(1 for t in tiles if routing._is_animal(t)))
        peak_straw = max(peak_straw, sum(
            1 for t in tiles if routing._is_plant(t) and t.get("crop") == "STRAWBERRY"))
        env.step([payloads[0], payloads[1]])

    collected = telemetry.collect_episode_metrics(env, 0, "j1", "x")
    return {
        "money": env.state[0].reward,
        "plost": collected.plants_lost_unwatered,
        "alost": collected.animals_lost_unfed,
        "peak_herd": peak_herd,
        "peak_straw": peak_straw,
        "idle_pct": 100.0 * idle / max(unit_actions, 1),
    }


def report(label: str, rows: list[dict]) -> float:
    money = [r["money"] for r in rows]
    mean, sd, worst = statistics.mean(money), statistics.pstdev(money), min(money)
    plost, alost = sum(r["plost"] for r in rows), sum(r["alost"] for r in rows)
    health = "CLEAN" if (plost == 0 and alost == 0) else f"VIOLATION p={plost} a={alost}"
    print(f"    {label:26s} mean=${mean:>7.0f} sd=${sd:>6.0f} worst=${worst:>7.0f} "
          f"herd={statistics.mean(r['peak_herd'] for r in rows):>4.1f} "
          f"straw={statistics.mean(r['peak_straw'] for r in rows):>4.1f} "
          f"idle={statistics.mean(r['idle_pct'] for r in rows):>4.1f}%  {health}", flush=True)
    return mean


def main() -> None:
    orig_wheat = portfolio._WHEAT_TILES
    assert orig_wheat == 16, f"shipped _WHEAT_TILES moved to {orig_wheat}; re-baseline first"
    portfolio._crop_targets = _crop_targets_with_strawberry
    results: dict[tuple[str, str, int, int], float] = {}
    try:
        for substrate in SUBSTRATES:
            (boot.apply if substrate == "bootstrap" else boot.revert)()
            print(f"\n########## SUBSTRATE: {substrate} feed top-up ##########")
            for arm, mirror in (("mirror", True), ("pass", False)):
                print(f"  === ARM: {arm} {'(DECISIVE)' if mirror else '(reported)'} ===")
                for wheat in WHEAT_LEVELS:
                    for straw in STRAW_LEVELS:
                        portfolio._WHEAT_TILES = wheat
                        STRAW_TARGET[0] = straw
                        rows = [run_one(s, mirror) for s in SEEDS]
                        tag = " (SHIPPED)" if (wheat == 16 and straw == 0) else ""
                        results[(substrate, arm, wheat, straw)] = report(
                            f"wheat={wheat:<2d} straw={straw:<2d}{tag}", rows)
    finally:
        portfolio._WHEAT_TILES = orig_wheat
        portfolio._crop_targets = _orig_crop_targets
        STRAW_TARGET[0] = 0
        boot.revert()

    print("\n=== INTERACTION TEST (mirror) ===")
    print("If the effects were additive, joint == wheat-only + straw-only - baseline.")
    print("A large positive `interaction` is what one-factor-at-a-time testing cannot see.")
    for substrate in SUBSTRATES:
        base = results[(substrate, "mirror", 16, 0)]
        print(f"  -- substrate: {substrate} (baseline ${base:,.0f})")
        for wheat in WHEAT_LEVELS:
            if wheat == 16:
                continue
            a = results[(substrate, "mirror", wheat, 0)] - base       # wheat effect alone
            b = results[(substrate, "mirror", 16, 16)] - base         # strawberry alone
            joint = results[(substrate, "mirror", wheat, 16)] - base  # both together
            print(f"     wheat={wheat:<2d}: alone={a:+8.0f}  straw_alone={b:+8.0f}  "
                  f"additive={a + b:+8.0f}  ACTUAL_JOINT={joint:+8.0f}  "
                  f"interaction={joint - (a + b):+8.0f}")


if __name__ == "__main__":
    print("J-1: wheat x strawberry factorial. Shipped cell = wheat=16, straw=0.")
    print("Reference (shipped, this harness at 8 seeds): mirror $49,834 (sd $3,311, worst $43,898); "
          "pass $68,221 (sd $4,874, worst $61,852)")
    print("HARD GATE: plants_lost_unwatered == 0 AND animals_lost_unfed == 0.\n")
    main()
