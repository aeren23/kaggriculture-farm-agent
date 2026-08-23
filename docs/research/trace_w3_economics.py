#!/usr/bin/env python3
"""W-3 economics, corrected: what is the melon block actually worth, per tile?

Supersedes the melon figures in `docs/replay-analyze-55680246/melon_marginal.py`, which
carry a systematic bias discovered while scoping W-3.

**The bias.** `env.steps[t][agent]["observation"]` reflects the state AFTER that index's
action, not before it -- verified directly (turn 249 of seed 1 shows `watered_today:
True` on the same index whose action is `WATER`, and the harvested tile reads `None` at
the same index whose action is `HARVEST`). The earlier analysis read the market price at
the index of each SELL order, which is therefore the price *after* that sale has already
pushed it down. Melon's glut curve is `sq`/3.60 -- the steepest in the game -- so this
understates realized melon revenue, and it understates it most at exactly the high-volume
turns the "marginal units are worthless" conclusion rested on.

This script re-derives the same numbers from the pre-sale index (`t-1`) and reports both,
so the size of the correction is visible rather than silently swapped in.

It also answers the question W-3 actually needs, which the earlier analysis never asked:
**a melon tile is not idle after its harvest.** Seed 1's tile (0,4) is harvested day 10
and replanted with WHEAT on day 11. Any "melon tile -> tomato tile" comparison must price
the *whole tile-season*, melon plus its wheat successor, against tomato's occupation of
the same tile for the same span -- not melon's units alone.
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


def run(seed):
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000,
    }, debug=False)
    env.run([AR.agent, "random"])
    return env


def sell_prices(env, product, seat=0):
    """(cumulative_before, units, pre_sale_price, post_sale_price) per SELL order.

    `pre` is the price at index t-1 (before this turn's orders resolved); `post` is the
    price at index t, which is what the superseded analysis used.
    """
    rows = []
    cumulative = 0
    for turn, step in enumerate(env.steps):
        action = step[seat].get("action") or {}
        for order in (action.get("market") or []):
            if (not isinstance(order, list) or len(order) < 3
                    or order[0] != "SELL" or order[1] != product):
                continue
            units = int(order[2])
            if units <= 0:
                continue
            post = step[0]["observation"]["market"]["prices"].get(product)
            pre = (env.steps[turn - 1][0]["observation"]["market"]["prices"].get(product)
                   if turn > 0 else post)
            rows.append((cumulative, units, pre, post, turn))
            cumulative += units
    return rows


def tile_timeline(env, seat=0):
    """For every board tile, the ordered list of (crop, planted_turn, removed_turn)."""
    steps = env.steps
    board = len(steps[0][0]["observation"]["farms"][seat]["tiles"])
    history = collections.defaultdict(list)
    prev = {}
    for turn, step in enumerate(steps):
        tiles = step[0]["observation"]["farms"][seat]["tiles"]
        for y in range(board):
            for x in range(len(tiles[y])):
                t = tiles[y][x]
                crop = t.get("crop") if isinstance(t, dict) and t.get("kind") == "PLANT" else None
                was = prev.get((x, y))
                if crop != was:
                    if was is not None and history[(x, y)] and history[(x, y)][-1][2] is None:
                        history[(x, y)][-1] = (history[(x, y)][-1][0],
                                               history[(x, y)][-1][1], turn)
                    if crop is not None:
                        history[(x, y)].append((crop, turn, None))
                    prev[(x, y)] = crop
    return history


def main():
    print("=" * 100)
    print("W-3 ECONOMICS -- melon block re-derived at the correct price index")
    print("=" * 100)

    all_rows = collections.defaultdict(list)
    melon_tiles_by_seed = {}
    for seed in SEEDS:
        env = run(seed)
        expert = "high" if AR._ACTIONS is AR._E279_HIGH_ACTIONS else "low"
        rows = sell_prices(env, "MELON")
        all_rows[seed] = rows
        hist = tile_timeline(env)
        melon_tiles = {xy: seq for xy, seq in hist.items()
                       if any(c == "MELON" for c, _, _ in seq)}
        melon_tiles_by_seed[seed] = melon_tiles
        print(f"\nseed {seed} ({expert.upper()}), money {env.state[0].reward:,.0f}: "
              f"{len(melon_tiles)} melon tiles, "
              f"{sum(u for _, u, _, _, _ in rows)} melon units sold")

    print("\n=== MELON realized price by cumulative units sold ===")
    print("(pre = price before this turn's sale resolved; post = the superseded reading)")
    print(f"{'band':>10} {'events':>7} {'pre':>8} {'post':>8} {'understated by':>15}")
    bands = [(0, 20), (20, 40), (40, 60), (60, 80), (80, 100), (100, 999)]
    for lo, hi in bands:
        pres, posts = [], []
        for seed in SEEDS:
            for cum, units, pre, post, _ in all_rows[seed]:
                if lo <= cum < hi and pre is not None and post is not None:
                    pres.extend([pre] * units)
                    posts.extend([post] * units)
        if not pres:
            continue
        mp, mo = statistics.mean(pres), statistics.mean(posts)
        label = f"{lo}-{hi if hi < 999 else '+'}"
        print(f"{label:>10} {len(pres):>7} {mp:>8.1f} {mo:>8.1f} "
              f"{100 * (mp - mo) / mo:>14.1f}%")

    print("\n=== TOTAL melon gross, both readings ===")
    for seed in SEEDS:
        gross_pre = sum(u * p for _, u, p, _, _ in all_rows[seed] if p)
        gross_post = sum(u * q for _, u, _, q, _ in all_rows[seed] if q)
        print(f"  seed {seed}: pre-sale ${gross_pre:>8,.0f}   "
              f"post-sale ${gross_post:>8,.0f}   "
              f"understated by {100 * (gross_pre - gross_post) / gross_post:>5.1f}%")

    print("\n=== WHAT A MELON TILE DOES ALL SEASON (seed 1) ===")
    print("A melon tile is NOT idle after harvest -- it is replanted. Any tomato swap")
    print("must be priced against the whole sequence, not melon's units alone.")
    seq_counts = collections.Counter()
    for xy, seq in sorted(melon_tiles_by_seed[SEEDS[0]].items()):
        chain = " -> ".join(f"{c}(d{pt // TURNS_PER_DAY}"
                            f"{'-d' + str(rt // TURNS_PER_DAY) if rt else '-end'})"
                            for c, pt, rt in seq)
        seq_counts[tuple(c for c, _, _ in seq)] += 1
        print(f"  {str(xy):>8}: {chain}")
    print("\n  successor-crop patterns:")
    for pattern, n in seq_counts.most_common():
        print(f"    {n:>2}x  {' -> '.join(pattern)}")


if __name__ == "__main__":
    main()
