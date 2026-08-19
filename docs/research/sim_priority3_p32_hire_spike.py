"""P3-2 (docs/plans/priority-3/opening-sequence.md): measures the crew-spike hiring
mechanism now shipped in agent/routing.py (_hire_spike_orders, wired into _market_orders
at hour 1, gated on the crew being at its growing-tile ceiling) against the same mechanism
disabled, 8 seeds, both arms, tracking peak tiles used (the whole hypothesis is that the
37-tile ceiling from sim_priority3_land_utilization.py moves).

GO if: peak tiles used rises AND mirror money improves AND health stays clean AND mirror
sd does not worsen.

    uv run python docs/research/sim_priority3_p32_hire_spike.py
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

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
SEASON_DAYS = 30
TPD = 24
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

_ORIGINAL_SPIKE = routing._hire_spike_orders


def _no_spike(farm, budget):
    return []


def _is_structure(tile):
    return isinstance(tile, dict) and tile.get("kind") in ("PASTURE", "COOP")


def run_one(seed: int, mirror: bool) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="p32", opponent="x", player_index=i) for i in (0, 1)}

    peak_used = 0
    spikes_fired = 0
    while not env.done:
        obs0 = env.state[0].observation
        payloads = {}
        for index in (0, 1):
            if index == 1 and not mirror:
                payloads[index] = _PASS_ACTION
                continue
            parsed = state.parse_observation(env.state[index].observation)
            intent = portfolio.decide(parsed)
            action, router_states[index] = routing.route_turn(
                parsed, intent, metrics[index], router_states[index]
            )
            payloads[index] = action
            if index == 0:
                spikes_fired += sum(1 for o in action.get("market", []) if o == ["HIRE"] and obs0.hour == 1)

        if obs0.hour == 12:
            farm = obs0.farms[0]
            used = sum(
                1 for row in farm["tiles"] for t in row
                if routing._is_plant(t) or _is_structure(t)
            )
            peak_used = max(peak_used, used)

        env.step([payloads[0], payloads[1]])

    collected = telemetry.collect_episode_metrics(env, 0, "p32", "x")
    return {
        "money": env.state[0].reward,
        "plants_lost": collected.plants_lost_unwatered,
        "animals_lost": collected.animals_lost_unfed,
        "peak_used": peak_used,
        "spikes_fired": spikes_fired,
    }


def report(name, rows):
    money = [r["money"] for r in rows]
    plost = sum(r["plants_lost"] for r in rows)
    alost = sum(r["animals_lost"] for r in rows)
    print(f"  {name:26s} mean=${statistics.mean(money):>7.0f} sd=${statistics.pstdev(money):>6.0f} "
          f"worst=${min(money):>7.0f} plost={plost} alost={alost} "
          f"peak_used={[r['peak_used'] for r in rows]} spikes={[r['spikes_fired'] for r in rows]}",
          flush=True)
    for s, r in zip(SEEDS, rows):
        if r["plants_lost"] or r["animals_lost"]:
            print(f"      seed={s} money=${r['money']:.0f} plost={r['plants_lost']} "
                  f"alost={r['animals_lost']}", flush=True)


if __name__ == "__main__":
    print("Reference (no spike, = shipped pre-P3-2 baseline): "
          "pass $68,221 (sd $4,874, worst $61,852); "
          "mirror $49,834 (sd $3,311, worst $43,898); health 0/0\n")

    for arm, mirror in (("mirror", True), ("pass", False)):
        print(f"=== ARM: {arm} {'(DECISIVE)' if mirror else ''} ===")

        routing._hire_spike_orders = _no_spike
        rows_off = [run_one(s, mirror) for s in SEEDS]
        report("spike OFF (control)", rows_off)

        routing._hire_spike_orders = _ORIGINAL_SPIKE
        rows_on = [run_one(s, mirror) for s in SEEDS]
        report("spike ON (P3-2 candidate)", rows_on)
        print()
