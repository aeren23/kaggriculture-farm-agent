"""C-1 (docs/plans/priority-3-reopened/crew-ceiling.md): flat crew above 10 -- the
experiment that was never run. Sweeps hands_wanted 10 (control) / 12 / 14 / 16, 8 seeds,
both arms, on the C-0-validated lifted substrate (sim_priority3r_hire_lift.py).

Run only after C-0's three done-when checks pass (they do -- see that script's own
run and docs/plans/priority-3-reopened/crew-ceiling.md's C-0 result box).

    uv run python docs/research/sim_priority3r_flat_crew.py
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import portfolio  # noqa: E402
import sim_priority3r_hire_lift as lift  # noqa: E402

SEEDS = lift.SEEDS
HANDS_VALUES = (10, 12, 14, 16)


def report(name, rows):
    money = [r["money"] for r in rows]
    print(f"  {name:34s} mean=${statistics.mean(money):>7.0f} sd=${statistics.pstdev(money):>6.0f} "
          f"worst=${min(money):>7.0f} plost={sum(r['plost'] for r in rows)} alost={sum(r['alost'] for r in rows)}",
          flush=True)
    print(f"  {'':34s} peak_hands={[r['peak_hands'] for r in rows]} "
          f"mean_hands/day={[round(r['mean_hands_per_day'],1) for r in rows]}", flush=True)
    print(f"  {'':34s} peak_tiles_used={[r['peak_tiles_used'] for r in rows]} "
          f"peak_herd={[r['peak_herd'] for r in rows]}", flush=True)
    trunc = sum(r["topup_truncation_events"] for r in rows)
    silent = sum(r["silent_no_ops"] for r in rows)
    discards = sum(r["shed_discards"] for r in rows)
    print(f"  {'':34s} topup_truncation_events(total)={trunc} silent_no_ops(total)={silent} shed_discards(total)={discards}",
          flush=True)


if __name__ == "__main__":
    print("Reference (shipped, hands_wanted=10): pass $68,221 (sd $4,874, worst $61,852); "
          "mirror $49,834 (sd $3,311, worst $43,898); health 0/0\n")
    lift.apply()
    original = portfolio._HIRE_HANDS
    try:
        for arm, mirror in (("mirror", True), ("pass", False)):
            print(f"=== ARM: {arm} {'(DECISIVE)' if mirror else ''} ===")
            for hands in HANDS_VALUES:
                portfolio._HIRE_HANDS = hands
                rows = [lift.run_one(s, mirror) for s in SEEDS]
                label = f"hands_wanted={hands}" + (" (SHIPPED)" if hands == original else "")
                report(label, rows)
            print()
    finally:
        portfolio._HIRE_HANDS = original
        lift.revert()
