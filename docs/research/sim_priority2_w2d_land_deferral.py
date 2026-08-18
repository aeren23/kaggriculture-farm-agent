"""W2d decisive measurement (docs/plans/priority-2-cash-crater-recovery.md).

Two cells, each control (current shipped land timing) vs. candidate (land deferred
to `LAND_DEFER_DAY`), both arms, 8 seeds:

  D1 -- baseline (shipped 3-crop) portfolio: is deferral good on its own?
  D2 -- S15-no-carrot stress portfolio: does the 3-seed probe hold at 8 seeds?

The "control" here is NOT the current tree (which already has the deferral wired
into `portfolio.decide`) -- it is `portfolio.decide` with `land_target` patched
back to the pre-W2d formula, via `dataclasses.replace` on the returned intent, so
this stays a planning-pass measurement that does not require reverting/re-applying
source changes.

    uv run python docs/research/sim_priority2_w2d_land_deferral.py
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

from agent import constants, portfolio  # noqa: E402
from sim_strawberry_portfolio import BASELINE, Candidate, run  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)


class PreW2dLandTiming(Candidate):
    """Same crop/animal/hire targets as the wrapped candidate, but land_target
    reverts to the pre-W2d formula (day-0 second quadrant), for an apples-to-apples
    control against the now-shipped deferred timing."""

    def decide(self, parsed):
        intent = super().decide(parsed)
        day = parsed.day
        pre_w2d_target = (
            constants.LAND_TARGET_QUADRANTS if day < constants.STEADY_STATE_DAY else 1
        )
        return replace(intent, land_target=pre_w2d_target)


class NeedBasedLandTiming(Candidate):
    """Same crop/animal/hire targets as the wrapped candidate, but land_target is
    recomputed by the SHIPPED `portfolio._land_target` against THIS candidate's own
    (strawberry-inclusive) `crop_targets` -- not `portfolio.decide`'s internal,
    strawberry-free `_crop_targets`.

    Required because the need-based gate lives *inside* `decide()`, computed from its
    own `_crop_targets(day, opponent_farm)` before the sim harness's post-hoc
    `dataclasses.replace` ever adds STRAWBERRY to the returned intent -- so the shipped
    function structurally cannot see a harness-injected crop today, the same way it
    won't see a real one until W2f actually adds STRAWBERRY to `_crop_targets`. This
    calls the real, unmodified `_land_target` with the adjusted targets to test the
    mechanism itself, without editing `agent/portfolio.py`."""

    def decide(self, parsed):
        intent = super().decide(parsed)
        needed = portfolio._land_target(parsed.day, intent.crop_targets)
        return replace(intent, land_target=needed)


S15_NO_CARROT = NeedBasedLandTiming("S15 no carrot", strawberry=15, carrot=0)


def measure(candidate: Candidate, arm: str) -> list[dict]:
    opponent = candidate if arm == "mirror" else None
    return [run(seed, candidate, opponent) for seed in SEEDS]


def report(name: str, rows: list[dict]) -> None:
    money = [r["money"] for r in rows]
    plost = [r["plants_lost"] for r in rows]
    alost = [r["animals_lost"] for r in rows]
    print(f"\n--- {name} ---")
    for i, seed in enumerate(SEEDS):
        print(f"  seed {seed}: money=${rows[i]['money']:8.0f}  plost={plost[i]:3d}  "
              f"alost={alost[i]:2d}  herd={rows[i]['herd']:2d}")
    print(f"  mean money=${statistics.mean(money):.0f} (sd ${statistics.pstdev(money):.0f})"
          f"  total plost={sum(plost)}  total alost={sum(alost)}")


if __name__ == "__main__":
    control_base = PreW2dLandTiming("baseline, day-0 land (control)")
    candidate_base = BASELINE  # current tree: portfolio.decide already has W2d wired in

    control_s15 = PreW2dLandTiming("S15 no carrot, day-0 land (control)", strawberry=15, carrot=0)
    candidate_s15 = S15_NO_CARROT  # current tree

    print("=" * 78)
    print("D1 -- baseline (shipped 3-crop) portfolio")
    print("=" * 78)
    report("D1 control (day-0 land), pass", measure(control_base, "pass"))
    report("D1 control (day-0 land), mirror", measure(control_base, "mirror"))
    report("D1 candidate (deferred to day 7), pass", measure(candidate_base, "pass"))
    report("D1 candidate (deferred to day 7), mirror", measure(candidate_base, "mirror"))

    print("\n" + "=" * 78)
    print("D2 -- S15 no carrot (stress) portfolio")
    print("=" * 78)
    report("D2 control (day-0 land), pass", measure(control_s15, "pass"))
    report("D2 control (day-0 land), mirror", measure(control_s15, "mirror"))
    report("D2 candidate (deferred to day 7), pass", measure(candidate_s15, "pass"))
    report("D2 candidate (deferred to day 7), mirror", measure(candidate_s15, "mirror"))
