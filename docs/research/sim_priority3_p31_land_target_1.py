"""P3-1 (docs/plans/priority-3/opening-sequence.md): measures LAND_TARGET_QUADRANTS=1
against the shipped 2. Planning-pass harness only -- wraps portfolio.decide()'s output via
dataclasses.replace, does not touch agent/portfolio.py or agent/constants.py.

Faithful substitution: `portfolio._land_target` already returns 1 past _STEADY_STATE_DAY
(the existing late-game "stop expanding" behaviour) and _LAND_TARGET_QUADRANTS (=2)
otherwise, since the shipped baseline never triggers the cash-crunch defer branch (verified
in W2d -- $360 of slack). Replacing land_target==2 with 1 wherever it appears is therefore
exactly "as if LAND_TARGET_QUADRANTS were 1", without duplicating _land_target's own
day-gating logic in this script.

    uv run python docs/research/sim_priority3_p31_land_target_1.py
"""
from __future__ import annotations

import dataclasses
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import constants, portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
SEASON_DAYS = 30
TPD = 24
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def _is_structure(tile):
    return isinstance(tile, dict) and tile.get("kind") in ("PASTURE", "COOP")


def _decide(land_target_1: bool):
    def decide(parsed):
        intent = portfolio.decide(parsed)
        if land_target_1 and intent.land_target == constants.LAND_TARGET_QUADRANTS:
            intent = dataclasses.replace(intent, land_target=1)
        return intent
    return decide


def run_one(seed: int, mirror: bool, land_target_1: bool) -> dict:
    decide = _decide(land_target_1)
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="p31", opponent="x", player_index=i) for i in (0, 1)}

    peak_used = 0
    while not env.done:
        obs0 = env.state[0].observation
        payloads = {}
        for index in (0, 1):
            if index == 1 and not mirror:
                payloads[index] = _PASS_ACTION
                continue
            parsed = state.parse_observation(env.state[index].observation)
            action, router_states[index] = routing.route_turn(
                parsed, decide(parsed), metrics[index], router_states[index]
            )
            payloads[index] = action

        if obs0.hour == 12:
            farm = obs0.farms[0]
            used = sum(
                1 for row in farm["tiles"] for t in row
                if routing._is_plant(t) or _is_structure(t)
            )
            peak_used = max(peak_used, used)

        env.step([payloads[0], payloads[1]])

    collected = telemetry.collect_episode_metrics(env, 0, "p31", "x")
    return {
        "money": env.state[0].reward,
        "plants_lost": collected.plants_lost_unwatered,
        "animals_lost": collected.animals_lost_unfed,
        "peak_used": peak_used,
    }


def report(name, rows):
    money = [r["money"] for r in rows]
    plost = sum(r["plants_lost"] for r in rows)
    alost = sum(r["animals_lost"] for r in rows)
    print(f"  {name:24s} mean=${statistics.mean(money):>7.0f} sd=${statistics.pstdev(money):>6.0f} "
          f"worst=${min(money):>7.0f} plost={plost} alost={alost} "
          f"peak_used={[r['peak_used'] for r in rows]}", flush=True)
    for s, r in zip(SEEDS, rows):
        if r["plants_lost"] or r["animals_lost"]:
            print(f"      seed={s} money=${r['money']:.0f} plost={r['plants_lost']} "
                  f"alost={r['animals_lost']}", flush=True)


if __name__ == "__main__":
    print("Reference (LAND_TARGET_QUADRANTS=2, shipped): "
          "pass $68,221 (sd $4,874); mirror $49,834 (sd $3,311, worst $43,898); health 0/0\n")

    for arm, mirror in (("mirror", True), ("pass", False)):
        print(f"=== ARM: {arm} {'(DECISIVE)' if mirror else ''} ===")
        rows_2 = [run_one(s, mirror, land_target_1=False) for s in SEEDS]
        report("LAND_TARGET_QUADRANTS=2 (shipped)", rows_2)
        rows_1 = [run_one(s, mirror, land_target_1=True) for s in SEEDS]
        report("LAND_TARGET_QUADRANTS=1 (candidate)", rows_1)
        print()
