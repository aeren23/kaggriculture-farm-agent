"""W2f-2: promotes the sole W2f-1 survivor ("S5 no carrot") to the full 8-seed, both-arm
test. All other ROUND2 candidates were killed at the 3-seed screen: `S5 add`/`S8 add`
never actually planted strawberry (straw_peak=0.0 -- additive funding does not work,
confirming the known finding), and `S8 <- melon(7)` / `S15 <- melon(0)` were catastrophic
(large money loss AND hard-gate violations in both arms).

    uv run python docs/research/sim_priority2_w2f2_s5_promote.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from sim_strawberry_portfolio import BASELINE, ROUND2, SEEDS, experiment  # noqa: E402

S5_NO_CARROT = next(c for c in ROUND2 if c.name == "S5 no carrot")

if __name__ == "__main__":
    experiment(SEEDS, [BASELINE, S5_NO_CARROT])
