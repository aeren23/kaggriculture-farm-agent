#!/usr/bin/env python3
"""W-3 feasibility: what does the recorded trace actually DO with its 20 melon tiles?

`docs/plans/step4-beat-the-field.md` W-3 proposes converting part of the melon block to
TOMATO, which the whole observed field leaves unplanted while engine 1.32.7 prices it at
a mean $174 (observed as high as $721) against a $60 base. Before designing that change,
this establishes what would have to change *mechanically* -- the trace is a recorded
action script, so a crop swap is not a constant edit, it is surgery on timed unit actions.

Melon and tomato have structurally different care schedules, which is the crux:
  MELON   one-time, first_yield_day 10, max_yield_day 12, max_yield 6  -> ONE harvest
  TOMATO  ongoing,  first_yield_day  8, interval 1,       max_yield 4  -> FOUR harvests

So a converted tile needs *more* harvest visits, at *different* turns, than the trace
schedules. This script measures exactly which turns/units/tiles are involved so the
change can be scoped instead of guessed at.

Emits a per-melon-tile lifecycle table and the sell/seed schedule that depends on it.
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import importlib.util

from kaggle_environments import make  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "agent_route_main",
    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                 "agent_route", "main.py"),
)
AR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AR)

TURNS_PER_DAY = 24


def unit_positions(farm):
    return [list(farm["farmer"])] + [list(p) for p in (farm.get("hands") or [])]


def run(seed, opponent="random"):
    """One episode driven by the shipped agent; returns per-turn observation history."""
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000,
    }, debug=False)
    env.run([AR.agent, opponent])
    return env


def melon_tile_lifecycles(env, seat=0):
    """Track every tile that ever holds a MELON plant: plant/water/harvest turns."""
    steps = env.steps
    lifecycles = collections.defaultdict(lambda: {
        "planted_turn": None, "water_turns": [], "harvest_turns": [],
        "gone_turn": None, "max_yield_seen": 0,
    })
    for turn, step in enumerate(steps):
        obs = step[0]["observation"]
        farm = obs["farms"][seat]
        action = step[seat].get("action") or {}
        positions = unit_positions(farm)
        acts = [action.get("farmer") or []] + list(action.get("hands") or [])
        for idx, act in enumerate(acts):
            if not act or idx >= len(positions):
                continue
            x, y = positions[idx]
            tiles = farm.get("tiles") or []
            tile = tiles[y][x] if y < len(tiles) and x < len(tiles[y]) else None
            is_melon = isinstance(tile, dict) and tile.get("crop") == "MELON"
            if act[0] == "PLANT" and len(act) > 1 and act[1] == "MELON":
                lifecycles[(x, y)]["planted_turn"] = turn
            elif act[0] == "WATER" and is_melon:
                lifecycles[(x, y)]["water_turns"].append(turn)
            elif act[0] == "HARVEST" and is_melon:
                lifecycles[(x, y)]["harvest_turns"].append(turn)
                lifecycles[(x, y)]["max_yield_seen"] = max(
                    lifecycles[(x, y)]["max_yield_seen"], tile.get("yield_units", 0))
    return lifecycles


def melon_market_schedule(env, seat=0):
    """Every MELON BUY_SEED / SELL order the episode actually submitted."""
    seed_orders, sell_orders = [], []
    for turn, step in enumerate(env.steps):
        action = step[seat].get("action") or {}
        for order in (action.get("market") or []):
            if not isinstance(order, list) or len(order) < 2 or order[1] != "MELON":
                continue
            qty = int(order[2]) if len(order) > 2 else 1
            if order[0] == "BUY_SEED":
                seed_orders.append((turn, qty))
            elif order[0] == "SELL":
                sell_orders.append((turn, qty))
    return seed_orders, sell_orders


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    env = run(seed)
    expert = "high" if AR._ACTIONS is AR._E279_HIGH_ACTIONS else "low"
    print(f"seed {seed}, expert selected: {expert.upper()}")
    print(f"final money: {env.state[0].reward:,.0f}\n")

    lifecycles = melon_tile_lifecycles(env)
    print(f"=== MELON TILE LIFECYCLES ({len(lifecycles)} tiles) ===")
    print(f"{'tile':>8} {'plant':>7} {'day':>4} {'waters':>7} {'harvest turns':>22} {'yield':>6}")
    for tile in sorted(lifecycles, key=lambda t: lifecycles[t]["planted_turn"] or 0):
        info = lifecycles[tile]
        pt = info["planted_turn"]
        harv = ",".join(str(h) for h in info["harvest_turns"]) or "-"
        print(f"{str(tile):>8} {pt if pt is not None else '-':>7} "
              f"{(pt // TURNS_PER_DAY) if pt is not None else '-':>4} "
              f"{len(info['water_turns']):>7} {harv:>22} {info['max_yield_seen']:>6}")

    seed_orders, sell_orders = melon_market_schedule(env)
    print(f"\n=== MELON BUY_SEED ({sum(q for _, q in seed_orders)} units) ===")
    for turn, qty in seed_orders:
        print(f"  turn {turn:>4} (day {turn // TURNS_PER_DAY:>2}): BUY_SEED MELON {qty}")
    print(f"\n=== MELON SELL ({sum(q for _, q in sell_orders)} units, "
          f"{len(sell_orders)} orders) ===")
    by_day = collections.Counter()
    for turn, qty in sell_orders:
        by_day[turn // TURNS_PER_DAY] += qty
    for day in sorted(by_day):
        print(f"  day {day:>2}: {by_day[day]:>3} units")


if __name__ == "__main__":
    main()
