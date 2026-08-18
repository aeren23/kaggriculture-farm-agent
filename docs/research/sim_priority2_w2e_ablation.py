"""W2e regression diagnostic: `_seed_purchase_capacity` combines two independent
constraints (empty-tile count, crew watering-throughput headroom). The full D1/D2
measurement (sim_priority2_w2e_seed_capacity.py) found a severe regression -- D1 pass
$68,221 -> $58,132, D2 mirror seed 2 developed 19 plant deaths (a hard-gate violation).
Isolates which of the two terms is responsible by swapping in variants that apply only
one term at a time, on top of the real, fully-assembled system.

    uv run python docs/research/sim_priority2_w2e_ablation.py
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import routing  # noqa: E402
from sim_strawberry_portfolio import BASELINE, run  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)

_ORIGINAL = routing._seed_purchase_capacity


def tiles_only(farm, private, n_units):
    empty_tiles = routing._empty_tile_count(farm) - sum(private["seeds"].values())
    return max(0, empty_tiles)


def crew_only(farm, private, n_units):
    crew_headroom = n_units * routing._CROP_TILES_PER_UNIT - routing._growing_tile_weight(farm)
    return max(0, int(crew_headroom))


def unconstrained(farm, private, n_units):
    return 10_000  # effectively no clamp -- pre-W2e behaviour


def measure(fn, arm):
    routing._seed_purchase_capacity = fn
    opp = BASELINE if arm == "mirror" else None
    try:
        return [run(s, BASELINE, opp) for s in SEEDS]
    finally:
        routing._seed_purchase_capacity = _ORIGINAL


def report(name, rows):
    money = [r["money"] for r in rows]
    plost = sum(r["plants_lost"] for r in rows)
    alost = sum(r["animals_lost"] for r in rows)
    print(f"  {name:20s} mean=${statistics.mean(money):>7.0f} sd=${statistics.pstdev(money):>6.0f} "
          f"worst=${min(money):>7.0f} plost={plost} alost={alost}", flush=True)


if __name__ == "__main__":
    print("D1 baseline reference (pre-W2e, W2g state): pass $68,221; mirror $49,834")
    print("D1 baseline reference (both terms, W2e as shipped): pass $58,132 (plost=0 alost=0); "
          "mirror $42,647 (plost=0 alost=0)\n")

    variants = [
        ("unconstrained (control)", unconstrained),
        ("tiles-only", tiles_only),
        ("crew-only", crew_only),
        ("both (as shipped)", _ORIGINAL),
    ]

    for name, fn in variants:
        print(f"=== {name} ===")
        report("pass", measure(fn, "pass"))
        report("mirror", measure(fn, "mirror"))
