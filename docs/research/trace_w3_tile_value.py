#!/usr/bin/env python3
"""W-3 decision input: exact per-tile-season value of the melon block vs a tomato swap.

Two corrections drove this script, both found while scoping W-3 and both large enough to
change the answer:

1. **Revenue must come from the money delta, not from a quoted price.** The engine walks
   the price down unit by unit inside a single SELL order, so `units x quoted_price`
   is an upper bound at the pre-sale index and a lower bound at the post-sale index.
   Neither is the realized figure. This script attributes the exact `money` delta on
   turns whose only market order is a melon SELL.

2. **A melon tile is not freed by its harvest -- it is immediately replanted.** Every one
   of seed 1's 20 melon tiles runs 2-5 further WHEAT cycles after the melon comes out
   (`trace_w3_economics.py`). Converting a melon tile to TOMATO therefore forfeits melon
   revenue *plus* every wheat cycle that tile would have run, and tomato's own occupancy
   (first_yield_day 8, interval 1, 4 lifetime productions ~= 12 tile-days) overlaps that
   whole window. Pricing melon's units alone against tomato's units answers the wrong
   question.

Run against both an uncontested opponent (`random`, which sells nothing) and a
market-contesting one, because the live-replay finding that melon's marginal units
realize ~$51 came from contested games and does not describe the block in isolation.
"""
from __future__ import annotations

import collections
import importlib.util
import os
import statistics
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from kaggle_environments import make  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "agent_route_main", os.path.join(REPO, "agent_route", "main.py"))
AR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AR)

TURNS_PER_DAY = 24
SEEDS = (1, 2, 3, 5)
CLONE = os.path.join(REPO, "scratch", "ext", "decoded", "main_3094.py")


def run(seed, opponent):
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000,
    }, debug=False)
    env.run([AR.agent, opponent])
    return env


def exact_product_revenue(env, product, seat=0):
    """Exact money attributable to `product`, from turns selling only that product.

    Returns (attributed_units, attributed_money, unattributed_units). Turns whose market
    payload mixes products are excluded from both -- reported rather than distributed by
    a guess, so the coverage of the estimate is visible.
    """
    units_ok = money_ok = units_mixed = 0
    for turn, step in enumerate(env.steps):
        if turn == 0:
            continue
        action = step[seat].get("action") or {}
        sells = [o for o in (action.get("market") or [])
                 if isinstance(o, list) and len(o) >= 3 and o[0] == "SELL"]
        if not sells:
            continue
        mine = [o for o in sells if o[1] == product]
        if not mine:
            continue
        units = sum(int(o[2]) for o in mine)
        others = [o for o in sells if o[1] != product]
        buys = [o for o in (action.get("market") or [])
                if isinstance(o, list) and o and o[0] != "SELL"]
        if others or buys:
            units_mixed += units
            continue
        before = env.steps[turn - 1][0]["observation"]["farms"][seat]["money"]
        after = step[0]["observation"]["farms"][seat]["money"]
        money_ok += max(0.0, after - before)
        units_ok += units
    return units_ok, money_ok, units_mixed


def melon_tile_seasons(env, seat=0):
    """Per melon tile: the full crop chain and how many tile-days each crop held it."""
    steps = env.steps
    tiles0 = steps[0][0]["observation"]["farms"][seat]["tiles"]
    board = len(tiles0)
    history = collections.defaultdict(list)
    prev = {}
    for turn, step in enumerate(steps):
        tiles = step[0]["observation"]["farms"][seat]["tiles"]
        for y in range(board):
            for x in range(len(tiles[y])):
                t = tiles[y][x]
                crop = (t.get("crop") if isinstance(t, dict)
                        and t.get("kind") == "PLANT" else None)
                if crop != prev.get((x, y)):
                    if history[(x, y)] and history[(x, y)][-1][2] is None:
                        c, s, _ = history[(x, y)][-1]
                        history[(x, y)][-1] = (c, s, turn)
                    if crop is not None:
                        history[(x, y)].append((crop, turn, None))
                    prev[(x, y)] = crop
    return {xy: seq for xy, seq in history.items()
            if any(c == "MELON" for c, _, _ in seq)}


def main():
    opponents = [("random (uncontested)", "random"), ("clone (contested)", CLONE)]
    print("=" * 96)
    print("W-3 -- EXACT melon revenue by money delta, and the tile-season it occupies")
    print("=" * 96)

    for label, opponent in opponents:
        print(f"\n### opponent: {label}")
        per_seed = []
        for seed in SEEDS:
            env = run(seed, opponent)
            mu, mm, mx = exact_product_revenue(env, "MELON")
            wu, wm, wx = exact_product_revenue(env, "WHEAT")
            tiles = melon_tile_seasons(env)
            wheat_cycles = sum(sum(1 for c, _, _ in seq if c == "WHEAT")
                               for seq in tiles.values())
            per_seed.append((mu, mm, wu, wm, len(tiles), wheat_cycles))
            print(f"  seed {seed}: MELON {mu:>3}u -> ${mm:>8,.0f} "
                  f"(${mm / mu if mu else 0:>6.1f}/u, {mx}u in mixed turns) | "
                  f"melon tiles {len(tiles)}, later WHEAT cycles on them {wheat_cycles}")
        mu = statistics.mean(r[0] for r in per_seed)
        mm = statistics.mean(r[1] for r in per_seed)
        tl = statistics.mean(r[4] for r in per_seed)
        wc = statistics.mean(r[5] for r in per_seed)
        print(f"  MEAN: melon ${mm:,.0f} over {mu:.0f}u = ${mm / mu:.1f}/unit; "
              f"${mm / tl:,.0f} per melon tile, plus {wc / tl:.1f} wheat cycles/tile after")

    print("\n" + "=" * 96)
    print("TOMATO's side of the trade, from engine constants (agent/constants.py CROPS)")
    print("=" * 96)
    from agent import constants  # noqa: E402
    for crop in ("MELON", "TOMATO", "WHEAT"):
        c = constants.CROPS[crop]
        print(f"  {crop:<11} seed ${c['seed']:>3}  first_yield_day {c['first_yield_day']:>2}  "
              f"interval {c['interval']}  max_yield {c['max_yield']}  ongoing {c['ongoing']}")
    print("\n  MELON  : 6 units, tile held ~10 days, then FREED for wheat cycles")
    print("  TOMATO : 4 units, tile held ~12 days (yields d8,d9,d10,d11), then freed")


if __name__ == "__main__":
    main()
