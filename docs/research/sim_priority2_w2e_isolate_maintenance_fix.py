"""Isolates whether the maintenance-past-cutoff fix to `_wheat_topup_order` (reapplied
under W2e after the seed-purchase-capacity clamp exposed the same pre-existing day-21
risk on baseline seed 2) is safe and beneficial on its OWN, with the W2e capacity
clamp itself disabled (forced unconstrained) -- i.e. does baseline money recover to
the pre-W2e reference ($68,221 pass / $49,834 mirror) once only the capacity clamp is
removed, confirming it (not the maintenance fix) is the source of D1's regression and
D2's new plant-loss violation.

    uv run python docs/research/sim_priority2_w2e_isolate_maintenance_fix.py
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
from sim_strawberry_portfolio import BASELINE, CANDIDATES, run  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
S15_NO_CARROT = next(c for c in CANDIDATES if c.name == "S15 no carrot")

_ORIGINAL = routing._seed_purchase_capacity


def unconstrained(farm, private, intent, n_units):
    return 10_000


def measure(candidate, arm):
    opp = BASELINE if arm == "mirror" else None
    return [run(s, candidate, opp) for s in SEEDS]


def report(name, rows):
    money = [r["money"] for r in rows]
    plost = sum(r["plants_lost"] for r in rows)
    alost = sum(r["animals_lost"] for r in rows)
    print(f"  {name:12s} mean=${statistics.mean(money):>7.0f} sd=${statistics.pstdev(money):>6.0f} "
          f"worst=${min(money):>7.0f} plost={plost} alost={alost}", flush=True)


if __name__ == "__main__":
    print("Reference (W2g, pre-W2e): D1 pass $68,221; D1 mirror $49,834 (worst $43,898)")
    print("W2e capacity clamp DISABLED, maintenance-past-cutoff fix ACTIVE:\n")

    routing._seed_purchase_capacity = unconstrained
    try:
        print("D1 baseline:")
        report("pass", measure(BASELINE, "pass"))
        report("mirror", measure(BASELINE, "mirror"))
        print("D2 S15 no carrot:")
        report("pass", measure(S15_NO_CARROT, "pass"))
        report("mirror", measure(S15_NO_CARROT, "mirror"))
    finally:
        routing._seed_purchase_capacity = _ORIGINAL
