"""J-1b: why `_WHEAT_TILES = 0` collapses the herd to exactly zero.

J-1's factorial (`sim_j1_wheat_strawberry_factorial.py`) found peak herd tracks wheat tiles
almost deterministically -- 9.3 (wheat=16) -> 8.0 (wheat=8) -> **0.0** (wheat=0) -- even
though `_wheat_topup_order` exists precisely to buy feed on the market. A herd of exactly
zero across every seed is a structural block, not a tuning result (CLAUDE.md rule 6: an
"impossibly clean" number gets chased).

This matters far beyond the wheat axis. If market-bought feed cannot substitute for grown
feed, then **wheat tiles are not a discretionary crop allocation at all** -- they are a
hard prerequisite of the animal engine, and every portfolio question that wants those tiles
for something else (strawberry above all) is blocked behind the feed pipeline rather than
behind crew throughput.

Traces, per day, at wheat=0 and wheat=16: shed wheat, standing wheat yield, herd, money,
what `feedable_herd_growth` would allow, and how much `_wheat_topup_order` actually ordered.

    uv run python docs/research/sim_j1_feed_supply_trace.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import portfolio, routing, state  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

TOPUP_ORDERS: list[tuple[int, int]] = []
_orig_topup = routing._wheat_topup_order


def _topup_probe(metrics, farm, private, market_state, intent, day):
    order = _orig_topup(metrics, farm, private, market_state, intent, day)
    if order is not None:
        TOPUP_ORDERS.append((day, int(order[2]) if len(order) > 2 else 0))
    return order


def trace(seed: int, wheat_tiles: int) -> None:
    orig = portfolio._WHEAT_TILES
    portfolio._WHEAT_TILES = wheat_tiles
    routing._wheat_topup_order = _topup_probe
    TOPUP_ORDERS.clear()
    try:
        env = make("kaggriculture", configuration={
            "episodeSteps": 30 * 24, "seed": seed, "townCenterSellInterval": 24,
        }, debug=False)
        env.reset(2)
        rs = {0: RouterState(), 1: RouterState()}
        metrics = {i: EpisodeMetrics(strategy_tag="j1b", opponent="x", player_index=i) for i in (0, 1)}
        print(f"\n=== seed {seed}, _WHEAT_TILES={wheat_tiles} ===")
        print(f"{'day':>3} {'money':>8} {'herd':>4} {'shedW':>6} {'standW':>6} "
              f"{'allow':>5} {'topupToday':>10}")
        prev_day = -1
        while not env.done:
            obs0 = env.state[0].observation
            day = obs0.day
            if day != prev_day:
                farm = obs0.farms[0]
                private = env.state[0].observation.private
                tiles = [t for row in farm["tiles"] for t in row]
                herd = sum(1 for t in tiles if routing._is_animal(t))
                shed_w = private["shed"].get("WHEAT", 0)
                stand_w = sum(t.get("yield_units", 0) for t in tiles
                              if routing._is_plant(t) and t.get("crop") == "WHEAT")
                allow = routing.feedable_herd_growth(farm, private["shed"], 1)
                today = sum(q for d, q in TOPUP_ORDERS if d == day)
                print(f"{day:>3} {farm['money']:>8.0f} {herd:>4} {shed_w:>6} {stand_w:>6} "
                      f"{allow:>5} {today:>10}")
                prev_day = day
            payloads = {}
            for i in (0, 1):
                parsed = state.parse_observation(env.state[i].observation)
                a, rs[i] = routing.route_turn(parsed, portfolio.decide(parsed), metrics[i], rs[i])
                payloads[i] = a
            env.step([payloads[0], payloads[1]])
        total = sum(q for _, q in TOPUP_ORDERS)
        print(f"  final=${env.state[0].reward:,.0f}  total wheat top-up ordered = {total} units "
              f"across {len(TOPUP_ORDERS)} orders")
    finally:
        portfolio._WHEAT_TILES = orig
        routing._wheat_topup_order = _orig_topup


if __name__ == "__main__":
    trace(1, 0)
    trace(1, 16)
