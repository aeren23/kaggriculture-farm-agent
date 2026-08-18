"""Rule-7 verification of the W1 hire-reserve / feed-reserve fix (2026-08-18).

Reports what the implementing agent's report omitted: a full 8-seed, both-arm
(`pass` + `mirror`) run of the S15-no-carrot stress candidate on the CURRENT
tree (telemetry fix + W2a + W2b + hire-reserve/feed-reserve fix all applied),
with final money, plants_lost_unwatered, and animals_lost_unfed per seed.

    uv run python docs/research/sim_priority2_w1_reserve_verification.py
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from sim_strawberry_portfolio import BASELINE, Candidate, run  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
S15_NO_CARROT = Candidate("S15 no carrot", strawberry=15, carrot=0)


def measure(candidate: Candidate, arm: str) -> list[dict]:
    rows = []
    opponent = candidate if arm == "mirror" else None
    for seed in SEEDS:
        rows.append(run(seed, candidate, opponent))
    return rows


def report(name: str, rows: list[dict]) -> None:
    money = [r["money"] for r in rows]
    plost = [r["plants_lost"] for r in rows]
    alost = [r["animals_lost"] for r in rows]
    print(f"\n--- {name} ---")
    for i, seed in enumerate(SEEDS):
        print(f"  seed {seed}: money=${rows[i]['money']:.0f}  plost={plost[i]}  alost={alost[i]}  herd={rows[i]['herd']}")
    print(f"  mean money=${statistics.mean(money):.0f} (sd ${statistics.pstdev(money):.0f})"
          f"  total plost={sum(plost)}  total alost={sum(alost)}")


if __name__ == "__main__":
    print("=== BASELINE (shipped 3-crop portfolio) ===")
    report("baseline, pass", measure(BASELINE, "pass"))
    report("baseline, mirror", measure(BASELINE, "mirror"))

    print("\n=== S15 NO CARROT (stress arm, current tree with all W1/W2 fixes) ===")
    report("S15 no carrot, pass", measure(S15_NO_CARROT, "pass"))
    report("S15 no carrot, mirror", measure(S15_NO_CARROT, "mirror"))
