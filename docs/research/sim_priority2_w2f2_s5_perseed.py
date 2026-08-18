"""Per-seed detail for W2f-2's decisive result (S5 no carrot vs. baseline, 8 seeds, both
arms) -- `experiment()` only prints the summary; this pulls the underlying `run()` rows
directly so the record has the same per-seed granularity as every other D1/D2 report in
this project.

    uv run python docs/research/sim_priority2_w2f2_s5_perseed.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from sim_strawberry_portfolio import BASELINE, ROUND2, SEEDS, run  # noqa: E402

S5_NO_CARROT = next(c for c in ROUND2 if c.name == "S5 no carrot")


def report(name, cand, arm):
    opp = cand if arm == "mirror" else None
    print(f"\n{name} [{arm}]")
    for seed in SEEDS:
        r = run(seed, cand, opp)
        print(f"  seed={seed} money=${r['money']:>8.0f} plost={r['plants_lost']} "
              f"alost={r['animals_lost']} straw_peak={r['straw_peak']}")


if __name__ == "__main__":
    for arm in ("mirror", "pass"):
        report("baseline", BASELINE, arm)
        report("S5 no carrot", S5_NO_CARROT, arm)
