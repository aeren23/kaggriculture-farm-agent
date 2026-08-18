"""Does deferring the day-0 land purchase eliminate the S15 cash crater?

Tests the hypothesis from `docs/plans/priority-2-cash-crater-recovery.md` §2:
the S15-no-carrot opening asks for $2,860 of seed against a $3,000 bank that has
already spent $1,000 on day-0 land -- an $860 structural shortfall that the
standing-quantity retry design converts into a multi-day cash pin (money at $0,
no hands hired, crew collapses to the farmer, plants die of thirst).

If that is the mechanism, deferring the second quadrant to day `LAND_DEFER_DAY`
should free the $1,000 during exactly the window the shortfall bites, and the
collapse should shrink or vanish -- with no Layer B change at all.

Run on the three seeds that failed the 8-seed verification (3, 6, 8), both arms.

    uv run python docs/research/sim_priority2_cash_crater_probe.py
"""
from __future__ import annotations

import os
import statistics
import sys
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from sim_strawberry_portfolio import Candidate, run  # noqa: E402

SEEDS = (3, 6, 8)
LAND_DEFER_DAY = 7  # the top band's observed "first land day" (competitor-strategy-analysis)


class DeferLandCandidate(Candidate):
    """Identical to its base candidate except the second quadrant is not requested
    until `LAND_DEFER_DAY`, freeing $1,000 during the opening seed-purchase window."""

    def decide(self, parsed):
        intent = super().decide(parsed)
        if parsed.day < LAND_DEFER_DAY:
            return replace(intent, land_target=1)
        return intent


def report(name: str, rows: list[dict]) -> None:
    money = [r["money"] for r in rows]
    print(f"\n--- {name} ---")
    for i, seed in enumerate(SEEDS):
        print(f"  seed {seed}: money=${rows[i]['money']:7.0f}  plost={rows[i]['plants_lost']:3d}  "
              f"alost={rows[i]['animals_lost']:2d}  herd={rows[i]['herd']:2d}  "
              f"straw_peak={rows[i]['straw_peak']:2d}")
    print(f"  mean money=${statistics.mean(money):.0f}  "
          f"total plost={sum(r['plants_lost'] for r in rows)}  "
          f"total alost={sum(r['animals_lost'] for r in rows)}")


def measure(cand: Candidate, arm: str) -> list[dict]:
    return [run(seed, cand, cand if arm == "mirror" else None) for seed in SEEDS]


if __name__ == "__main__":
    current = Candidate("S15 no carrot", strawberry=15, carrot=0)
    deferred = DeferLandCandidate("S15 no carrot + land deferred", strawberry=15, carrot=0)

    print("=== CONTROL: S15 no carrot, day-0 land (current shipped timing) ===")
    report("control, pass", measure(current, "pass"))
    report("control, mirror", measure(current, "mirror"))

    print(f"\n=== CANDIDATE: S15 no carrot, land deferred to day {LAND_DEFER_DAY} ===")
    report("deferred, pass", measure(deferred, "pass"))
    report("deferred, mirror", measure(deferred, "mirror"))
