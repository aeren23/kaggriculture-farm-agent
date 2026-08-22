"""Diagnoses the still-unexplained bimodal split in W2f-2's `S5 no carrot` mirror
result (docs/plans/priority-2-w2f-strawberry-sweep.md): seeds 2 and 6 collapsed
($30,404 / $29,829 vs baseline's $46,729 / $51,770), while seeds 3, 4 and 8 beat
baseline outright. A bad allocation should degrade all 8 seeds; a 3-win/2-collapse
split is the signature of an intermittent mechanism -- this traces it rather than
leaving it as a number (docs/plans/roadmap-retrospective-2026-08-20.md §4).

The originally-suspected cause (a 4th BUY_SEED order truncating the wheat top-up out
of the market queue) was already checked and eliminated during the retrospective:
`git show 6ca59e4:agent/routing.py` confirms the queue was already
`HIRE -> topup -> land -> animals -> seeds -> sells` at that commit, topup protected.
So this traces day-by-day instead of re-testing that ruled-out mechanism.

Compares two collapsed seeds (2, 6) against two seeds that beat baseline (4, 8),
all under `S5 no carrot` mirror, tracking money, herd, strawberry market state, and
the day any plant loss occurs -- to find where the trajectories actually diverge.

    uv run python docs/research/sim_priority2_w2f2_bimodal_trace.py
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
from sim_strawberry_portfolio import (  # noqa: E402
    ROUND2, SEASON_DAYS, TPD, LIVE_TOWN_CENTER_SELL_INTERVAL, strawberry_slots,
)

S5_NO_CARROT = next(c for c in ROUND2 if c.name == "S5 no carrot")

SEEDS_TO_TRACE = (2, 6, 4, 8)  # collapsed, collapsed, beat-baseline, beat-baseline


def board_snapshot(farm):
    return {(x, y): (t.get("kind") if isinstance(t, dict) else t)
            for y, row in enumerate(farm["tiles"]) for x, t in enumerate(row)}


def trace(seed: int) -> None:
    cand = S5_NO_CARROT
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": seed,
        "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL,
    }, debug=False)
    env.reset(2)
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="bimodal", opponent="x", player_index=i) for i in (0, 1)}

    print(f"\n{'='*70}\nSEED {seed}\n{'='*70}")
    prev_day = -1
    prev_board = None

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
            straw_tiles = sum(1 for row in farm0["tiles"] for t in row
                               if routing._is_plant(t) and t.get("crop") == "STRAWBERRY")
            herd = sum(1 for row in farm0["tiles"] for t in row if routing._is_animal(t))
            hands = len(farm0.get("hands", []))
            straw_price = obs0.market["prices"]["STRAWBERRY"]
            straw_inv = obs0.market["inventory"]["STRAWBERRY"]
            slots = strawberry_slots(obs0.town)
            print(f"day={day:2d} money=${farm0['money']:>8.0f} herd={herd:2d} hands={hands:2d} "
                  f"straw_tiles={straw_tiles:2d} straw_price=${straw_price:>4d} "
                  f"straw_inv={straw_inv:>5d} straw_slots={slots} new_weeds={new_weeds}",
                  flush=True)
            prev_day = day
            prev_board = board_now

        payloads = {}
        for index in (0, 1):
            parsed = state.parse_observation(env.state[index].observation)
            action, router_states[index] = routing.route_turn(
                parsed, cand.decide(parsed), metrics[index], router_states[index]
            )
            payloads[index] = action
        env.step([payloads[0], payloads[1]])

    collected = telemetry.collect_episode_metrics(env, 0, "bimodal", "x")
    last = env.steps[-1][0].observation
    print(f"FINAL: money=${env.state[0].reward:.0f} plants_lost={collected.plants_lost_unwatered} "
          f"animals_lost={collected.animals_lost_unfed} "
          f"final_straw_slots={strawberry_slots(last.town)} "
          f"final_straw_price=${last.market['prices']['STRAWBERRY']}")


if __name__ == "__main__":
    for seed in SEEDS_TO_TRACE:
        trace(seed)
