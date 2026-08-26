#!/usr/bin/env python3
"""W-B.1 reconnaissance: for a real run of the shipped agent, find the exact (turn,
actor-slot) of every MELON PLANT and every subsequent same-position WHEAT PLANT, so the
melon->strawberry trace surgery can target exact edit points instead of guessing.

Run with the project's pinned 1.32.7 venv:
    ./.venv/Scripts/python.exe docs/research/wB1_recon/trace_melon_tiles.py
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, REPO)

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "HINGE_GAIN"), "not running on 1.32.7 -- use .venv/Scripts/python.exe"

SHIPPED = os.path.join(REPO, "agent_route", "main.py")
OPPONENT = os.path.join(REPO, "data", "external", "reference-agents", "rancher_rita.py")
SEED = 7002
SEAT = 0


def tile_product(tile):
    return tile.get("crop") if isinstance(tile, dict) else None


def main():
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": SEED, "townCenterSellInterval": 24,
        "runTimeout": 100000,
    }, debug=False)
    env.run([SHIPPED, OPPONENT])
    steps = env.steps
    print(f"steps: {len(steps)}")

    # sanity: confirm the expert branch (LOW/HIGH) by checking day-7 tile occupancy is
    # what step8 sec 3.1 describes -- print BUY_SEED MELON count as a cheap proxy.
    melon_buys = sum(
        1 for t in range(len(steps))
        for o in (steps[t][SEAT].get("action") or {}).get("market") or []
        if isinstance(o, list) and len(o) >= 2 and o[0] == "BUY_SEED" and o[1] == "MELON"
    )
    print(f"BUY_SEED MELON orders this run: {melon_buys}  (LOW trace has ~20 seeds worth)")

    # Track every tile's occupancy turn by turn; on each MELON->None transition (or
    # any product change), and any None->WHEAT transition, record who/when caused it by
    # cross-referencing the actual submitted action that turn.
    n = len(steps)
    state = {}  # pos -> current product
    events = []  # (turn_index_in_env_steps, pos, kind, product)

    for t in range(n):
        farm = steps[t][0]["observation"]["farms"][SEAT]
        for y, row in enumerate(farm["tiles"]):
            for x, tile in enumerate(row):
                pos = (x, y)
                prod = tile_product(tile)
                prev = state.get(pos)
                if prod != prev:
                    events.append((t, pos, "become", prod))
                    state[pos] = prod

    melon_starts = [(t, pos) for (t, pos, kind, prod) in events if prod == "MELON"]
    print(f"\nMELON tile-occupancy start events: {len(melon_starts)}")

    def find_submitting_action(turn_env_idx, op, item=None):
        """The action that CAUSED a tile to become `item` at env.steps[turn_env_idx]
        was submitted the turn BEFORE (env.steps[turn_env_idx - 1][SEAT]['action']),
        since steps[t] holds the observation AFTER turn t-1's action resolved (route_
        clusters.py convention: steps[0] is the engine's opening pass)."""
        act_turn = turn_env_idx - 1
        if act_turn < 0:
            return None
        act = steps[act_turn][SEAT].get("action") or {}
        farmer = act.get("farmer")
        if isinstance(farmer, list) and farmer and farmer[0] == op and (item is None or (len(farmer) > 1 and farmer[1] == item)):
            return act_turn, "farmer", farmer
        for i, h in enumerate(act.get("hands") or []):
            if isinstance(h, list) and h and h[0] == op and (item is None or (len(h) > 1 and h[1] == item)):
                return act_turn, f"hand{i}", h
        return act_turn, None, None

    results = []
    for t, pos in melon_starts:
        loc = find_submitting_action(t, "PLANT", "MELON")
        results.append((t, pos, loc))
        print(f"  env.steps[{t}] pos={pos}  submitted-at-turn={loc}")

    # now trace what happens AFTER each melon tile's harvest at the same position:
    # find the WHEAT re-plant(s), if any, and their submitting actions too.
    print("\n--- post-melon lifecycle per position ---")
    by_pos_events = {}
    for (t, pos, kind, prod) in events:
        by_pos_events.setdefault(pos, []).append((t, prod))

    melon_positions = sorted(set(pos for _, pos in melon_starts))
    for pos in melon_positions:
        seq = by_pos_events[pos]
        seq_str = " -> ".join(f"t{t}:{p}" for t, p in seq)
        print(f"pos {pos}: {seq_str}")

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "melon_trace_seed7002.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump({
            "seed": SEED, "opponent": os.path.basename(OPPONENT),
            "melon_starts": [{"env_step": t, "pos": list(pos)} for t, pos in melon_starts],
            "by_pos_events": {f"{x},{y}": [[t, p] for t, p in v] for (x, y), v in by_pos_events.items() if (x, y) in melon_positions},
        }, fh, indent=1)
    print(f"\nwrote {out_path}")


if __name__ == "__main__":
    main()
