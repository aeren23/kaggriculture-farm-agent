"""S-1b: why a strawberry ask of 8 tiles realizes only 2.

S-1's factorial (`sim_s1_plumbing_factorial.py`) unpinned the feed plumbing and the
portfolio still did not move: `peak_straw` was **2.0** against an ask of 8, on every
plumbing substrate including the fully-relaxed one. So the feed pipeline is not what stops
the portfolio from shifting -- something upstream refuses to buy the seed at all.

`routing._seed_orders` can decline for exactly three reasons, and they need opposite fixes:

    CUTOFF   `planting_cutoff_passed(crop, day)` -- too late in the season to mature
    HAVE     already holding target tiles + unplanted seeds
    BUDGET   `budget[0] // seed_cost` came out below what is still wanted
             (STRAWBERRY seed is $100, the most expensive in the game -- 5x wheat's $20
             and 1.25x melon's $80 -- and it is queued AFTER land and animals, so it
             competes for whatever cash those left behind)

This instruments the real `_seed_orders` (module-attribute patch) and counts which branch
declined STRAWBERRY on each turn, plus how much budget was actually present when it did.

    uv run python docs/research/sim_s1_seed_order_trace.py
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import constants, portfolio, routing, state  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402
import sim_s1_plumbing as plumb  # noqa: E402

SEEDS = tuple(int(s) for s in sys.argv[1].split(",")) if len(sys.argv) > 1 else (1, 2, 3)
WATCH = "STRAWBERRY"

REASONS: "collections.Counter[str]" = collections.Counter()
BUDGET_WHEN_SHORT: list[float] = []
BOUGHT: list[int] = []

_orig_seed_orders = routing._seed_orders
_orig_crop_targets = portfolio._crop_targets
STRAW_TARGET = [0]


def _crop_targets_with_strawberry(day, opponent_farm):
    targets = _orig_crop_targets(day, opponent_farm)
    n = STRAW_TARGET[0]
    if n > 0 and not routing.planting_cutoff_passed(WATCH, day):
        targets[WATCH] = n
    return targets


def _seed_orders_probe(metrics, budget, farm, private, intent, day):
    """Mirrors `_seed_orders`' branch order for the watched crop, then delegates."""
    target = intent.crop_targets.get(WATCH)
    if target is None:
        REASONS["not_in_targets"] += 1
    elif routing.planting_cutoff_passed(WATCH, day):
        REASONS["CUTOFF"] += 1
    else:
        have = routing._planted_tile_count(farm, WATCH) + private["seeds"].get(WATCH, 0)
        if have >= target:
            REASONS["HAVE_ENOUGH"] += 1
        else:
            seed_cost = constants.CROPS[WATCH]["seed"]
            max_buyable = int(budget[0] // seed_cost)
            wanted = target - have
            if max_buyable <= 0:
                REASONS["BUDGET_ZERO"] += 1
                BUDGET_WHEN_SHORT.append(budget[0])
            elif max_buyable < wanted:
                REASONS["BUDGET_PARTIAL"] += 1
                BUDGET_WHEN_SHORT.append(budget[0])
                BOUGHT.append(max_buyable)
            else:
                REASONS["BOUGHT_FULL"] += 1
                BOUGHT.append(wanted)
    return _orig_seed_orders(metrics, budget, farm, private, intent, day)


def run(seed: int, wheat: int, straw: int, plumbing: dict) -> float:
    env = make("kaggriculture", configuration={
        "episodeSteps": 30 * 24, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    rs = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="s1b", opponent="x", player_index=i) for i in (0, 1)}
    while not env.done:
        payloads = {}
        for i in (0, 1):
            parsed = state.parse_observation(env.state[i].observation)
            a, rs[i] = routing.route_turn(parsed, portfolio.decide(parsed), metrics[i], rs[i])
            payloads[i] = a
        env.step([payloads[0], payloads[1]])
    return env.state[0].reward


def main() -> None:
    orig_wheat = portfolio._WHEAT_TILES
    portfolio._crop_targets = _crop_targets_with_strawberry
    routing._seed_orders = _seed_orders_probe
    try:
        for label, flags in (("plumbing none", dict(bootstrap=False, caps=False, queue=False)),
                             ("plumbing B+C", dict(bootstrap=True, caps=True, queue=False))):
            REASONS.clear(); BUDGET_WHEN_SHORT.clear(); BOUGHT.clear()
            plumb.apply(**flags)
            portfolio._WHEAT_TILES = 8
            STRAW_TARGET[0] = 8
            money = [run(s, 8, 8, flags) for s in SEEDS]
            n = len(SEEDS)
            total = sum(REASONS.values())
            print(f"\n=== {label}, wheat=8 straw=8, {n} seeds, mean=${sum(money)/n:,.0f} ===")
            print(f"  `_seed_orders` decisions for {WATCH} (per episode, {total} turn-calls total):")
            for reason, count in REASONS.most_common():
                print(f"    {reason:16s} {count/n:>8.0f}  ({100*count/max(total,1):5.1f}%)")
            if BUDGET_WHEN_SHORT:
                srt = sorted(BUDGET_WHEN_SHORT)
                print(f"  budget available when short: median=${srt[len(srt)//2]:,.0f}  "
                      f"max=${srt[-1]:,.0f}  (STRAWBERRY seed costs "
                      f"${constants.CROPS[WATCH]['seed']})")
            print(f"  seeds actually ordered: {sum(BOUGHT)/n:.0f}/episode")
    finally:
        portfolio._WHEAT_TILES = orig_wheat
        portfolio._crop_targets = _orig_crop_targets
        routing._seed_orders = _orig_seed_orders
        STRAW_TARGET[0] = 0
        plumb.revert_all()


if __name__ == "__main__":
    main()
