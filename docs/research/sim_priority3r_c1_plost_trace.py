"""C-1 anomaly trace: hands_wanted=12 shows plost=112 (a hard-gate violation) AND a
realized mean_hands/day (7.4-8.0) BELOW both the shipped baseline (9.9) and hands_wanted=14
(10.5-10.6) -- despite asking for more than the baseline. Both effects need a mechanism,
not a guess. Seed 1, mirror, day-by-day.

    uv run python docs/research/sim_priority3r_c1_plost_trace.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402
import sim_priority3r_hire_lift as lift  # noqa: E402

SEED = 1
SEASON_DAYS = 30
TPD = 24


def board_snapshot(farm):
    return {(x, y): (t.get("kind") if isinstance(t, dict) else t)
            for y, row in enumerate(farm["tiles"]) for x, t in enumerate(row)}


if __name__ == "__main__":
    lift.apply()
    portfolio._HIRE_HANDS = 12
    try:
        env = make("kaggriculture", configuration={
            "episodeSteps": SEASON_DAYS * TPD, "seed": SEED, "townCenterSellInterval": 24,
        }, debug=False)
        env.reset(2)
        router_states = {0: RouterState(), 1: RouterState()}
        metrics = {i: EpisodeMetrics(strategy_tag="trace", opponent="x", player_index=i) for i in (0, 1)}

        prev_day = -1
        prev_board = None
        prev_herd = 0

        while not env.done:
            obs0 = env.state[0].observation
            day, hour = obs0.day, obs0.hour
            farm0 = obs0.farms[0]

            if day != prev_day:
                board_now = board_snapshot(farm0)
                new_weeds = 0
                if prev_board is not None:
                    for pos, kind in board_now.items():
                        if prev_board.get(pos) == "PLANT" and kind == "WEED":
                            new_weeds += 1
                hands_now = len(farm0.get("hands", []))
                herd_now = sum(1 for row in farm0["tiles"] for t in row if routing._is_animal(t))
                shed_wheat = env.state[0].observation.private.get("shed", {}).get("WHEAT", 0) if hasattr(env.state[0].observation, "private") else 0
                money = farm0["money"]
                print(f"day={day:2d} hour0_hands={hands_now:2d} herd={herd_now:2d} "
                      f"shed_wheat={shed_wheat:3d} money=${money:>7.0f} new_weeds_today={new_weeds}",
                      flush=True)
                prev_day = day
                prev_board = board_now
                prev_herd = herd_now

            payloads = {}
            for index in (0, 1):
                parsed = state.parse_observation(env.state[index].observation)
                action, router_states[index] = routing.route_turn(
                    parsed, portfolio.decide(parsed), metrics[index], router_states[index]
                )
                payloads[index] = action
            env.step([payloads[0], payloads[1]])

        collected = telemetry.collect_episode_metrics(env, 0, "trace", "x")
        print(f"\nFinal: money=${env.state[0].reward:.0f} plants_lost={collected.plants_lost_unwatered} "
              f"animals_lost={collected.animals_lost_unfed}")
    finally:
        portfolio._HIRE_HANDS = 10
        lift.revert()
