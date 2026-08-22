"""Quick follow-up: `sim_search_layer_a.py`'s coordinate descent flagged HIRE_HANDS=8 and
=6 as health-failing at the 5-seed screen. Closes `docs/plans/contested-market-benchmark.md`
s4.6's "a smaller crew" candidate (never previously measured) with the plost/alost
breakdown the screen's boolean doesn't carry.

    uv run python docs/research/sim_search_verify_hire.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

import sim_search_layer_a as search  # noqa: E402

for hire in (10, 8, 6):
    point = dict(search.SHIPPED_POINT)
    point["HIRE_HANDS"] = hire
    result = search.evaluate(point, search.FULL_SEEDS, both_arms=True)
    for arm in ("mirror", "pass"):
        r = result[arm]
        health = "CLEAN" if r["health"] else f"VIOLATION plost={r['plost']} alost={r['alost']}"
        print(f"HIRE_HANDS={hire:<3d} {arm:6s} mean=${r['mean']:>8,.0f} sd=${r['sd']:>7,.0f} "
              f"worst=${r['worst']:>8,.0f}  {health}")
