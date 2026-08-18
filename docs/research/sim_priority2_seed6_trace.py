"""Day-by-day trace of S15-no-carrot mirror seed 6 -- the catastrophic outlier
found by sim_priority2_w1_reserve_verification.py (final money $3,945 vs ~$47k
mean, 13 plants lost, current tree with W1 hire-reserve + W2a/W2b applied).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402
from sim_strawberry_portfolio import Candidate  # noqa: E402

SEED = 6
SEASON_DAYS = 30
TPD = 24
CAND = Candidate("S15 no carrot", strawberry=15, carrot=0)


def main() -> None:
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": SEED, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="t", opponent="x", player_index=i) for i in (0, 1)}
    players = {0: CAND, 1: CAND}

    last_money = None
    last_hands = None
    while not env.done:
        payloads = {}
        for index in (0, 1):
            parsed = state.parse_observation(env.state[index].observation)
            action, router_states[index] = routing.route_turn(
                parsed, players[index].decide(parsed), metrics[index], router_states[index]
            )
            payloads[index] = action
        p0 = env.state[0].observation
        day, hour = p0.day, p0.hour
        farm0 = p0.farms[0]
        money = farm0["money"]
        n_hands = len(farm0["hands"])
        shed_wheat = p0.private["shed"].get("WHEAT", 0)
        herd = sum(1 for row in farm0["tiles"] for t in row if routing._is_animal(t))
        unwatered = sum(
            1 for row in farm0["tiles"] for t in row
            if routing._is_plant(t) and t.get("consecutive_unwatered", 0) >= 1
        )
        if last_money is None or abs(money - last_money) > 50 or n_hands != last_hands or hour == 0:
            print(f"day={day:2d} hour={hour:2d} money=${money:8.0f} hands={n_hands:2d} "
                  f"shed_wheat={shed_wheat:3d} herd={herd:2d} unwatered_plants={unwatered:3d}")
        last_money, last_hands = money, n_hands
        env.step([payloads[0], payloads[1]])

    collected = telemetry.collect_episode_metrics(env, 0, "t", "x")
    print(f"\nFINAL: money=${env.state[0].reward:.0f}  plants_lost={collected.plants_lost_unwatered}  "
          f"animals_lost={collected.animals_lost_unfed}")


if __name__ == "__main__":
    main()
