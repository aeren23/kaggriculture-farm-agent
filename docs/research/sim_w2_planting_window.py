"""W-2 (docs/plans/contested-market-benchmark.md): sweep `routing._LAST_PLANTING_HOUR`.

W-2a (`bench_starvation_breakdown.py`) found **100% of our idle unit-turns are
`P_PLANT_GATED`** -- unclaimed empty tiles exist and no unit may be sent to them -- and
that **76.6% of those refusals come from `hour > _LAST_PLANTING_HOUR` (=9)** alone. The
crop-tile cap (1.2%) and water-flow cap (4.2%) barely bind.

**Why this constant is a legitimate re-measurement rather than a re-sweep.** Its stated
justification (`agent/routing.py:78-87`) is a live trace in which a WHEAT tile planted at
hour 16 was assigned to a waterer 8 tiles away under *"greedy nearest-task dispatch"* and
died unwatered. That justification describes a dispatch mechanism which was subsequently
changed: Phase 4's pass-1 (`distance_zero_only`) in `refresh_assignments` moved "plants
watered by their own planter" from **46.9% to 100.0%**. Verified by git, not assumed:

    _LAST_PLANTING_HOUR = 9   introduced in 34f9182  (Phase 3)
    distance_zero_only        introduced in e27783d  (Phase 4)

The value has never been re-derived under the dispatch that actually ships. That is this
project's recurring failure mode (a figure carried past the change that invalidated its
premise -- CLAUDE.md rule 9's catalogue), and it is now the single largest identified
source of idle crew.

**The hard gate is non-negotiable and is the point of the sweep, not an afterthought.**
A plant's `consecutive_unwatered` starts at 1 on its planting day, so a tile planted and
not watered the same day is a WEED next morning. If a later cutoff buys money by killing
plants, it is a NO-GO regardless of the money -- `plants_lost_unwatered` and
`animals_lost_unfed` must both stay at 0, the standing bar three prior attempts to relax
have been reverted over.

Monkeypatches `routing._LAST_PLANTING_HOUR` as a module attribute (P4-4's standing lesson:
patch the attribute, never reconstruct the behaviour). Reports mean / sd / worst seed
(W2g's distribution clause) plus health and the mechanism columns -- realized plantings and
idle rate -- because a candidate that moves money without moving the idle rate has not
done what it claims and must be labelled inert.

    uv run python docs/research/sim_w2_planting_window.py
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

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
CANDIDATES = (9, 12, 15, 18, 21)
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def run_one(seed: int, mirror: bool) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": 30 * 24, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="w2", opponent="x", player_index=i) for i in (0, 1)}

    unit_actions = idle = plantings = 0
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
                plantings += sum(1 for a in acts if a and a[0] == "PLANT")

        env.step([payloads[0], payloads[1]])

    collected = telemetry.collect_episode_metrics(env, 0, "w2", "x")
    return {
        "money": env.state[0].reward,
        "plost": collected.plants_lost_unwatered,
        "alost": collected.animals_lost_unfed,
        "idle_pct": 100.0 * idle / max(unit_actions, 1),
        "plantings": plantings,
    }


def report(label: str, rows: list[dict]) -> tuple[float, float, float]:
    money = [r["money"] for r in rows]
    mean, sd, worst = statistics.mean(money), statistics.pstdev(money), min(money)
    plost = sum(r["plost"] for r in rows)
    alost = sum(r["alost"] for r in rows)
    health = "CLEAN" if (plost == 0 and alost == 0) else f"VIOLATION plost={plost} alost={alost}"
    print(f"    {label:28s} mean=${mean:>7.0f} sd=${sd:>6.0f} worst=${worst:>7.0f} "
          f"idle={statistics.mean(r['idle_pct'] for r in rows):>4.1f}% "
          f"plants={statistics.mean(r['plantings'] for r in rows):>5.0f}  {health}", flush=True)
    return mean, sd, worst


def main() -> None:
    original = routing._LAST_PLANTING_HOUR
    assert original == 9, f"shipped value moved to {original}; re-baseline before sweeping"
    results: dict[tuple[str, int], tuple[float, float, float]] = {}
    try:
        for arm, mirror in (("mirror", True), ("pass", False)):
            print(f"\n=== ARM: {arm} {'(DECISIVE)' if mirror else '(reported, not decisive)'} ===")
            for hour in CANDIDATES:
                routing._LAST_PLANTING_HOUR = hour
                rows = [run_one(s, mirror) for s in SEEDS]
                label = f"_LAST_PLANTING_HOUR={hour}" + (" (SHIPPED)" if hour == original else "")
                results[(arm, hour)] = report(label, rows)
    finally:
        routing._LAST_PLANTING_HOUR = original

    print("\n=== deltas vs shipped 9 ===")
    for arm in ("mirror", "pass"):
        base = results[(arm, 9)][0]
        for hour in CANDIDATES:
            if hour == 9:
                continue
            mean = results[(arm, hour)][0]
            print(f"  {arm:6s} hour={hour:2d}: {mean - base:+8.0f}  "
                  f"({100 * (mean - base) / base:+5.1f}%)")


if __name__ == "__main__":
    print("W-2: _LAST_PLANTING_HOUR sweep. Control = 9 (shipped).")
    print("Reference (shipped baseline, this harness): mirror $49,834 (sd $3,311, worst $43,898); "
          "pass $68,221 (sd $4,874, worst $61,852)")
    print("HARD GATE: plants_lost_unwatered == 0 AND animals_lost_unfed == 0. "
          "Money cannot buy a violation.\n")
    main()
