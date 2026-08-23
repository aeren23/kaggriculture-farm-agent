#!/usr/bin/env python3
"""Clean re-measurement of `routing._FEED_TOPUP_LAST_DAY` under engine 1.32.7.

The existing `sim_feed_gate.py`'s `topup_sweep()` cannot be trusted for this question:
its "with top-up" candidates wrap `routing._market_orders` with an *additional*
`_wheat_topup_order` call on top of the real one already embedded in
`agent/routing.py`'s shipped `_market_orders` -- a genuine double-application, most
likely a leftover from when this research predates that function being merged into
production. This script instead monkeypatches only the real
`routing._FEED_TOPUP_LAST_DAY` constant and drives the exact same `route_turn` +
`portfolio.decide` path `tests/test_routing.py::_run_episode` uses, so "shipped" really
means shipped and each candidate differs by exactly one number.

Trigger: `test_multi_seed_loss_rate_bounded` (`agent/telemetry`-verified, not a
hand-rolled diff) found seed=8 losing one sheep on day 29 under 1.32.7, traced to the
shed running out of WHEAT after day 21 -- the point past which the shipped code stops
buying feed at all, on the documented reasoning that feed bought for a *new* animal
that late cannot pay back before the season ends. That reasoning does not cover feed
for an animal *already standing* and still producing, which is exactly what starved
here.
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402

from agent import portfolio, routing, state, telemetry  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}
CANDIDATES = (21, 24, 26, 28)  # 21 = shipped


def run(seed: int, last_day: int, mirror: bool):
    original = routing._FEED_TOPUP_LAST_DAY
    routing._FEED_TOPUP_LAST_DAY = last_day
    try:
        env = make("kaggriculture", configuration={
            "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        }, debug=False)
        env.reset(2)
        router_states = {0: routing.RouterState(), 1: routing.RouterState()}
        metrics = {i: telemetry.EpisodeMetrics(strategy_tag="sweep", opponent="x", player_index=i)
                  for i in (0, 1)}
        while not env.done:
            payloads = {}
            for idx in (0, 1) if mirror else (0,):
                parsed = state.parse_observation(env.state[idx].observation)
                intent = portfolio.decide(parsed)
                action, router_states[idx] = routing.route_turn(
                    parsed, intent, metrics[idx], router_states[idx])
                payloads[idx] = action
            if not mirror:
                payloads[1] = _PASS_ACTION
            env.step([payloads[0], payloads[1]])
        collected0 = telemetry.collect_episode_metrics(env, 0, "sweep", "x")
        return {
            "money": env.state[0].reward,
            "lost": collected0.animals_lost_unfed,
            "plost": collected0.plants_lost_unwatered,
            "postcond": collected0.postcondition_failures,
        }
    finally:
        routing._FEED_TOPUP_LAST_DAY = original


def main():
    for arm, mirror in (("vs pass", False), ("MIRROR (decisive)", True)):
        print(f"\n=== {arm} ===")
        baseline = None
        for last_day in CANDIDATES:
            rows = [run(seed, last_day, mirror) for seed in SEEDS]
            monies = [r["money"] for r in rows]
            mean = statistics.mean(monies)
            lost = [r["lost"] for r in rows]
            plost = [r["plost"] for r in rows]
            postcond = [r["postcond"] for r in rows]
            tag = " (SHIPPED)" if last_day == 21 else ""
            delta = f"  {mean - baseline:>+8,.0f}" if baseline is not None else ""
            print(f"  last_day={last_day:>3}{tag:<10} ${mean:>9,.0f}  "
                  f"sd ${statistics.pstdev(monies):>7,.0f}{delta}  "
                  f"lost/seed={lost}  plost/seed={plost}  postcond={postcond}")
            if baseline is None:
                baseline = mean


if __name__ == "__main__":
    main()
