#!/usr/bin/env python3
"""W-B.1: build the exact (table_index, actor_slot) edit plan for the melon->strawberry
trace surgery on `_E279_LOW_ACTIONS`.

Confirmed this session: `_E279_LOW_ACTIONS[i]` (0-indexed, len 719) is played back
literally as `env.steps[i+1]['action']` -- verified byte-identical for the first 5
turns of a real run. So env-observed turn t's action <-> table index t-1.

Picks the LAST 8 (by planting turn) of the 20 melon plantings as the conversion
target -- these are the ones planted around day 7-8 rather than day 0, matching
W-B.0's "marginal 8 tiles" framing, and (confirmed below) they carry the shortest
wheat-replant chains of the 20, minimizing surgery surface.

For each of the 8 converted positions:
  1. locate the exact (table_index, actor_slot) of its `['PLANT','MELON']` cell
     -> this becomes `['PLANT','STRAWBERRY']`.
  2. locate every SUBSEQUENT `['PLANT','WHEAT']` cell that targets the SAME position
     (the tile's wheat "second life" in the baseline route) -> since STRAWBERRY is an
     ongoing crop and never frees the tile, every one of these no-ops forever once the
     PLANT changes; each is retargeted to `['WATER']` (always a legal, useful action on
     an occupied PLANT tile that hasn't been watered yet that turn -- helps the
     strawberry's own yield accumulate instead of doing nothing).

Actor-slot disambiguation: when two conversions plant in the exact same turn, resolve
which hand did which by matching the OBSERVED post-action position (env.steps[t]'s
farmer/hands coordinates) against the tile that changed -- ties are broken by exact
coordinate match, which is always unique per turn (two hands cannot occupy the same
tile).
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, REPO)

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "HINGE_GAIN")

SHIPPED = os.path.join(REPO, "agent_route", "main.py")
OPPONENT = os.path.join(REPO, "data", "external", "reference-agents", "rancher_rita.py")
SEED = 7002
SEAT = 0

# the 8 "late" melon positions identified by trace_melon_tiles.py (planted turn >= 163,
# i.e. day ~7, vs the other 12 planted turns 9-21 = day 0).
LATE_POSITIONS = {(5, 1), (5, 0), (6, 2), (6, 1), (7, 3), (7, 2), (8, 4), (9, 4)}


def tile_product(tile):
    return tile.get("crop") if isinstance(tile, dict) else None


def slot_positions(farm):
    out = {"farmer": tuple(farm["farmer"])}
    for i, h in enumerate(farm.get("hands") or []):
        out[f"hand{i}"] = tuple(h)
    return out


def find_actor_at(farm, target_pos):
    return [slot for slot, pos in slot_positions(farm).items() if pos == target_pos]


def resolve_slot(farm, action, target_pos, expected_cell):
    """Prefer an actor standing on target_pos whose action matches; if position
    matching is ambiguous or wrong (e.g. two actors share a tile after resolution),
    fall back to a unique literal-action-content match across all slots."""
    candidates = find_actor_at(farm, target_pos)

    def cell_of(slot):
        return action.get("farmer") if slot == "farmer" else (action.get("hands") or [None] * 20)[int(slot[4:])]

    pos_matches = [s for s in candidates if cell_of(s) == expected_cell]
    if len(pos_matches) == 1:
        return pos_matches[0]

    all_slots = ["farmer"] + [f"hand{i}" for i in range(len(action.get("hands") or []))]
    content_matches = [s for s in all_slots if cell_of(s) == expected_cell]
    if len(content_matches) == 1:
        return content_matches[0]
    return None, content_matches


def main():
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": SEED, "townCenterSellInterval": 24,
        "runTimeout": 100000,
    }, debug=False)
    env.run([SHIPPED, OPPONENT])
    steps = env.steps
    n = len(steps)

    state = {}
    events = []  # (t, pos, product)
    for t in range(n):
        farm = steps[t][0]["observation"]["farms"][SEAT]
        for y, row in enumerate(farm["tiles"]):
            for x, tile in enumerate(row):
                pos = (x, y)
                prod = tile_product(tile)
                if prod != state.get(pos):
                    events.append((t, pos, prod))
                    state[pos] = prod

    plan = {"melon_to_strawberry": [], "wheat_to_water": []}

    for t, pos, prod in events:
        if pos not in LATE_POSITIONS:
            continue
        table_index = t - 1
        act = steps[t][0]["action"]
        farm_at_t = steps[t][0]["observation"]["farms"][SEAT]
        expected = ["PLANT", prod] if prod in ("MELON", "WHEAT") else None
        if expected is None:
            continue
        slot = resolve_slot(farm_at_t, act, pos, expected)
        if isinstance(slot, tuple):  # ambiguous -- (None, candidates)
            print(f"AMBIGUOUS t={t} pos={pos} prod={prod} candidates={slot[1]}")
            continue
        target = plan["melon_to_strawberry"] if prod == "MELON" else plan["wheat_to_water"]
        new_cell = ["PLANT", "STRAWBERRY"] if prod == "MELON" else ["WATER"]
        target.append({
            "table_index": table_index, "slot": slot, "pos": list(pos),
            "old": expected, "new": new_cell,
        })

    print(f"melon->strawberry cells: {len(plan['melon_to_strawberry'])}")
    for e in plan["melon_to_strawberry"]:
        print(" ", e)
    print(f"\nwheat->water cells: {len(plan['wheat_to_water'])}")
    for e in plan["wheat_to_water"]:
        print(" ", e)

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "edit_plan_seed7002.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(plan, fh, indent=1)
    print(f"\nwrote {out_path}")


if __name__ == "__main__":
    main()
