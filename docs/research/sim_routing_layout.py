"""Experiment 2 -- routing algorithm x tile layout (agent-design.md section 2.2, Open Question 2).

A 2x2 factorial on a hand-constructed day-15 board carrying the section 1.6
portfolio. Layout is hand-constructed rather than grown organically because
clustering-vs-spreading IS the independent variable -- it cannot be controlled
if the board is an output of the opening policy.

  layouts : clustered (structures ringing the shed) vs spread (types interleaved)
  routers : greedy nearest (re-decided every turn) vs zone (partitioned once/day)

Metrics, in order of how much they matter:
  1. coverage   -- fraction of the day's care obligations met. A missed watering
                   is an unrecoverable loss, not a delayed one.
  2. walk frac  -- movement actions / total actions
  3. idle frac  -- PASS actions / total actions
  4. router ms  -- wall-clock per turn for the routing decision itself. Doubly
                   load-bearing: Phase 6's planner replays Layer B as its rollout
                   policy, so router cost multiplies through the v2 budget.

Run:  uv run python docs/research/sim_routing_layout.py
"""

from __future__ import annotations

import copy
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make
from kaggle_environments.envs.kaggriculture.kaggriculture import (
    _new_animal, _new_farm, _new_plant, _shed_access_tiles, interpreter,
)

import sim_harness as H
from agent import constants, state as agent_state, telemetry

START_DAY = 15
DAYS = 5
BOARD = constants.BOARD_SIZE
# Section 1.6 portfolio at full land.
N_GEESE, N_SHEEP, N_WHEAT, N_MELON = 20, 2, 15, 12
N_HANDS = 10


def _blank_farm() -> dict:
    farm = _new_farm(BOARD, 20_000)
    for y in range(BOARD):
        for x in range(BOARD):
            farm["tiles"][y][x] = None  # unlock every quadrant
    farm["unlocked_quadrants"] = ["NW", "NE", "SW", "SE"]
    return farm


def _ordered_tiles(layout: str) -> list[tuple[int, int]]:
    """Tile placement order. Clustered = shed-outward; spread = interleaved."""
    centre = (BOARD // 2 - 1, BOARD // 2 - 1)
    every = [(x, y) for y in range(BOARD) for x in range(BOARD)]
    if layout == "clustered":
        return sorted(every, key=lambda xy: abs(xy[0] - centre[0]) + abs(xy[1] - centre[1]))
    # Spread: stride across the board so each asset type is scattered uniformly.
    return sorted(every, key=lambda xy: ((xy[0] * 7 + xy[1] * 13) % 97, xy))


def build_board(layout: str) -> tuple[dict, dict]:
    """A populated day-15 farm plus its private state, in the requested layout."""
    farm = _blank_farm()
    order = [xy for xy in _ordered_tiles(layout) if xy not in set(_shed_access_tiles(BOARD))]
    cursor = 0

    def take(n: int) -> list[tuple[int, int]]:
        nonlocal cursor
        chunk = order[cursor:cursor + n]
        cursor += n
        return chunk

    for x, y in take(N_GEESE):
        farm["tiles"][y][x] = _new_animal("GOOSE", START_DAY - 6)
    for x, y in take(N_SHEEP):
        farm["tiles"][y][x] = _new_animal("SHEEP", START_DAY - 8)
    for x, y in take(N_WHEAT):
        farm["tiles"][y][x] = _new_plant("WHEAT", START_DAY - 1, constants.TURNS_PER_DAY)
    for x, y in take(N_MELON):
        farm["tiles"][y][x] = _new_plant("MELON", START_DAY - 5, constants.TURNS_PER_DAY)

    farm["hands"] = [list(_shed_access_tiles(BOARD)[i % 4]) for i in range(N_HANDS)]
    farm["hires_today"] = N_HANDS
    private = {
        "shed": {item: 0 for item in constants.PRODUCTS + list(constants.ANIMALS)},
        "seeds": {crop: 10 for crop in constants.CROPS},
        "inventories": [{} for _ in range(N_HANDS + 1)],
    }
    private["shed"]["WHEAT"] = 80
    return farm, private


def run_arm(layout: str, router: str) -> dict:
    """Drive `DAYS` days from the synthetic board and collect routing quality metrics."""
    env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": 7}, debug=False)
    env.reset(2)
    assert not env.done, "interpreter() short-circuits on env.done -- the Phase 2 review bug"

    farm, private = build_board(layout)
    opp_farm, opp_private = build_board(layout)
    market = {
        "inventory": {item: constants.MARKET_I0 for item in constants.PRODUCTS},
        "prices": {item: constants.MARKET_PARAMS[item]["base"] for item in constants.PRODUCTS},
    }
    town = {"unlocked_shops": ["BAKERY", "PIZZA_SHOP", "YARN_STORE", "PET_CAFE"]}

    policy = H.SimPolicy(opening=None, router=router, n_hands=N_HANDS)
    step = START_DAY * constants.TURNS_PER_DAY
    idle_action = {"farmer": ["PASS"], "hands": [], "market": []}

    for _ in range(DAYS * constants.TURNS_PER_DAY):
        st = agent_state.build_engine_state(
            farms=[farm, opp_farm], market=market, town=town,
            privates=[private, opp_private], actions=[idle_action, idle_action], step=step,
        )
        action = policy(st[0].observation, env.configuration)
        st[0]["action"] = action
        st[1]["action"] = idle_action
        interpreter(st, env)
        farm, opp_farm = st[0].observation["farms"]
        market, town = st[0].observation["market"], st[0].observation["town"]
        private, opp_private = st[0].observation["private"], st[1].observation["private"]
        step += 1

    counts = H.asset_counts(farm)
    return {
        "layout": layout,
        "router": router,
        "coverage": policy.stats.mean_coverage(),
        "walk": policy.stats.walk_fraction(),
        "idle": policy.stats.idle_fraction(),
        "router_ms": policy.stats.router_ms_per_turn(),
        "geese_left": counts["geese"],
        "crops_left": counts["wheat"] + counts["melon"],
        "weeds": counts["weeds"],
        "guard_trips": policy.metrics.guard_trips,
    }


def main() -> None:
    if not H.self_check():
        raise SystemExit("harness self-check failed -- results would be meaningless")
    print()
    print("Experiment 2 -- routing algorithm x tile layout")
    print(f"  board   : day {START_DAY}, {DAYS} days, {N_GEESE} geese + {N_SHEEP} sheep "
          f"+ {N_WHEAT} wheat + {N_MELON} melon, {N_HANDS} hands + farmer")
    print("  driver  : build_engine_state + interpreter() directly, branching from a")
    print("            controlled synthetic board (this is what that function exists for)")

    rows = [run_arm(layout, router)
            for layout in ("clustered", "spread")
            for router in ("greedy", "zone")]

    print(f"\n{'layout':11s} {'router':7s} {'coverage':>9s} {'walk':>7s} {'idle':>7s} "
          f"{'router ms':>10s} {'geese':>6s} {'crops':>6s} {'weeds':>6s}")
    print("-" * 82)
    for r in rows:
        print(f"{r['layout']:11s} {r['router']:7s} {r['coverage']:>9.3f} {r['walk']:>7.3f} "
              f"{r['idle']:>7.3f} {r['router_ms']:>10.4f} {r['geese_left']:>6d} "
              f"{r['crops_left']:>6d} {r['weeds']:>6d}")

    print("\nMain effects (higher coverage better, lower walk better):")
    for factor, options in (("layout", ("clustered", "spread")), ("router", ("greedy", "zone"))):
        for opt in options:
            sub = [r for r in rows if r[factor] == opt]
            print(f"  {factor:7s}={opt:10s} coverage={statistics.mean(r['coverage'] for r in sub):.3f} "
                  f"walk={statistics.mean(r['walk'] for r in sub):.3f} "
                  f"router_ms={statistics.mean(r['router_ms'] for r in sub):.4f}")

    budget_ms = 1000.0
    worst = max(r["router_ms"] for r in rows)
    print(f"\nRouter cost vs the ~1s actTimeout: worst arm {worst:.4f} ms/turn "
          f"= {worst / budget_ms * 100:.4f}% of budget.")
    print("  Even at a 20x Kaggle hardware derate this stays under "
          f"{worst * 20 / budget_ms * 100:.3f}% of one action's budget.")


if __name__ == "__main__":
    main()
