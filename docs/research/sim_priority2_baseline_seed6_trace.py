"""Day-by-day trace of BASELINE (shipped, no strawberry) `pass`-arm seed 6, after the
2026-08-18 _wheat_topup_order check-order fix -- this seed now shows a new
animals_lost_unfed=1 (test_multi_seed_loss_rate_bounded caught it) that did not exist
before the fix. Traces money/hands/herd/wheat around the point animals appear and the
starvation event, to find the actual causal chain (not the hire-reserve gate -- ruled
out by sim_priority2_w2g_reserve_probe.py, which shows byte-identical results with the
gate forced off).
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
from sim_strawberry_portfolio import BASELINE, PASS_ACTION  # noqa: E402

SEED = 6
SEASON_DAYS = 30
TPD = 24


def main() -> None:
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": SEED, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_state = RouterState()
    metrics = EpisodeMetrics(strategy_tag="t", opponent="pass", player_index=0)
    cand = BASELINE

    last_key = None
    while not env.done:
        parsed = state.parse_observation(env.state[0].observation)
        action, router_state = routing.route_turn(
            parsed, cand.decide(parsed), metrics, router_state
        )
        p0 = env.state[0].observation
        day, hour = p0.day, p0.hour
        farm0 = p0.farms[0]
        money = farm0["money"]
        n_hands = len(farm0["hands"])
        shed = p0.private["shed"]
        shed_wheat = shed.get("WHEAT", 0)
        herd = sum(1 for row in farm0["tiles"] for t in row if routing._is_animal(t))
        shed_animals = sum(shed.get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
        unfed = [
            (t.get("animal"), t.get("consecutive_unfed", 0))
            for row in farm0["tiles"] for t in row
            if routing._is_animal(t) and t.get("consecutive_unfed", 0) >= 1
        ]
        key = (n_hands, herd, shed_animals)
        if hour == 0 or key != last_key or unfed:
            print(f"day={day:2d} hour={hour:2d} money=${money:8.0f} hands={n_hands:2d} "
                  f"shed_wheat={shed_wheat:3d} herd={herd:2d} shed_animals={shed_animals:2d}"
                  + (f"  UNFED={unfed}" if unfed else ""))
        last_key = key
        env.step([action, PASS_ACTION])

    collected = telemetry.collect_episode_metrics(env, 0, "t", "pass")
    print(f"\nFINAL: money=${env.state[0].reward:.0f}  plants_lost={collected.plants_lost_unwatered}  "
          f"animals_lost={collected.animals_lost_unfed}")


if __name__ == "__main__":
    main()
