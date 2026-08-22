"""P5-2 (docs/plans/priority-5/sheep-allocation.md): the cow/sheep ratio sweep.

Phase 2a: sheep only (2/4/6/8), cow target held at the shipped 16.
Phase 2b: cow target (16/12/10/8), at whichever sheep value 2a picks -- run separately,
not implemented in this file until 2a's winner is known (W2g: mixing axes makes a sign
unattributable).

**Every cell runs under BOTH substrates** -- the real shipped feed gate, and P5-1's
corrected gate (`sim_priority5_gate_correction.py`) -- because P5-1 found the shipped
gate's per-species double-spend scales with the sheep ask (2 events/season at the shipped
2 sheep, 7 events/season at 6 in the earlier scoping run) and a ratio winner found only
under the leaky gate might not survive the correction. Uses the monkeypatch technique
throughout (P4-4's lesson): `portfolio._SHEEP_TARGET` patched directly, never
`dataclasses.replace`.

    uv run python docs/research/sim_priority5_ratio_sweep.py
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
import sim_priority5_gate_correction as gate_fix  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def _is_animal_of(tile, species: str) -> bool:
    return routing._is_animal(tile) and tile.get("animal") == species


def run_one(seed: int, mirror: bool) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": 30 * 24, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="p52", opponent="x", player_index=i) for i in (0, 1)}

    peak_herd = peak_cows = peak_sheep = 0
    while not env.done:
        obs0 = env.state[0].observation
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

        farm = obs0.farms[0]
        tiles = [t for row in farm["tiles"] for t in row]
        herd = sum(1 for t in tiles if routing._is_animal(t))
        if herd > peak_herd:
            peak_herd = herd
            peak_cows = sum(1 for t in tiles if _is_animal_of(t, "COW"))
            peak_sheep = sum(1 for t in tiles if _is_animal_of(t, "SHEEP"))

        env.step([payloads[0], payloads[1]])

    collected = telemetry.collect_episode_metrics(env, 0, "p52", "x")
    return {
        "money": env.state[0].reward,
        "peak_herd": peak_herd, "peak_cows": peak_cows, "peak_sheep": peak_sheep,
        "plost": collected.plants_lost_unwatered, "alost": collected.animals_lost_unfed,
    }


def report(label, rows):
    money = [r["money"] for r in rows]
    print(f"    {label:34s} mean=${statistics.mean(money):>7.0f} sd=${statistics.pstdev(money):>6.0f} "
          f"worst=${min(money):>7.0f} plost={sum(r['plost'] for r in rows)} alost={sum(r['alost'] for r in rows)}",
          flush=True)
    print(f"    {'':34s} peak_herd={[r['peak_herd'] for r in rows]} "
          f"cows={[r['peak_cows'] for r in rows]} sheep={[r['peak_sheep'] for r in rows]}", flush=True)
    return statistics.mean(money), statistics.pstdev(money), min(money)


def phase_2a():
    sheep_values = (2, 4, 6, 8)
    original = portfolio._SHEEP_TARGET
    results = {}
    try:
        for substrate, apply_fn in (("shipped gate", gate_fix.revert), ("corrected gate", gate_fix.apply)):
            apply_fn()
            print(f"\n########## SUBSTRATE: {substrate} ##########")
            for arm, mirror in (("mirror", True), ("pass", False)):
                print(f"  === ARM: {arm} {'(DECISIVE)' if mirror else ''} ===")
                for sheep in sheep_values:
                    portfolio._SHEEP_TARGET = sheep
                    rows = [run_one(s, mirror) for s in SEEDS]
                    label = f"sheep_target={sheep}" + (" (SHIPPED)" if sheep == original else "")
                    mean, sd, worst = report(label, rows)
                    results[(substrate, arm, sheep)] = (mean, sd, worst)
    finally:
        portfolio._SHEEP_TARGET = original
        gate_fix.revert()
    return results


if __name__ == "__main__":
    print("Phase 2a: sheep_target sweep (2/4/6/8), cow_target held at shipped 16.")
    print("Reference (shipped, both substrates should match at sheep=2/shipped gate): "
          "pass $68,221 (sd $4,874, worst $61,852); mirror $49,834 (sd $3,311, worst $43,898)\n")
    phase_2a()
