"""W2e (`docs/plans/priority-2-cash-crater-recovery.md`): measures `_seed_orders`'s new
tile-capacity clamp (`agent/routing.py::_seed_purchase_capacity`) against both required
cells:

  D1 - baseline (shipped 3-crop portfolio), both arms, 8 seeds. GO requires mirror
       neutral-or-better against the just-closed W2g baseline: pass $68,221, mirror
       $49,834 (sd $3,311, worst seed $43,898), health 0/0.
  D2 - S15 no carrot (strawberry-inclusive stress arm), both arms, 8 seeds. GO requires
       D2 improves or holds W2d's own $52,973/$44,947 (pass/mirror), and in particular
       should move `animals_lost_unfed` down from W2d's 1 (pass) / 3 (mirror) -- that
       residual was explicitly carried forward to W2e as the open item to clear.

Report per-seed detail plus mean/sd/worst, per CLAUDE.md rule 7 (state the
configuration; report both arms in full; a sign disagreement is the finding, not
something to average away) and the project's own post-W2g discipline of never trusting
a mean alone (rule 6's variance lesson).

    uv run python docs/research/sim_priority2_w2e_seed_capacity.py
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from sim_strawberry_portfolio import BASELINE, CANDIDATES, run  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)

S15_NO_CARROT = next(c for c in CANDIDATES if c.name == "S15 no carrot")


def measure(candidate, arm):
    opp = BASELINE if arm == "mirror" else None
    return [run(s, candidate, opp) for s in SEEDS]


def report(name, rows):
    money = [r["money"] for r in rows]
    plost = sum(r["plants_lost"] for r in rows)
    alost = sum(r["animals_lost"] for r in rows)
    print(f"{name}: mean=${statistics.mean(money):.0f} sd=${statistics.pstdev(money):.0f} "
          f"worst=${min(money):.0f} plost={plost} alost={alost}")
    for s, r in zip(SEEDS, rows):
        flag = "" if not (r["plants_lost"] or r["animals_lost"]) else "  <-- LOSS"
        print(f"    seed={s}: money=${r['money']:.0f} plost={r['plants_lost']} "
              f"alost={r['animals_lost']}{flag}")


if __name__ == "__main__":
    print("=" * 70)
    print("D1 -- baseline (shipped, no strawberry)")
    print("Reference (W2g, pre-W2e): pass $68,221 (sd $4,874); "
          "mirror $49,834 (sd $3,311, worst $43,898); health 0/0")
    print("=" * 70)
    report("D1 pass", measure(BASELINE, "pass"))
    report("D1 mirror", measure(BASELINE, "mirror"))

    print()
    print("=" * 70)
    print("D2 -- S15 no carrot (strawberry-inclusive stress arm)")
    print("Reference (W2d): pass $52,973 (alost=1); mirror $44,947 (alost=3); "
          "plost=0 both arms")
    print("=" * 70)
    report("D2 pass", measure(S15_NO_CARROT, "pass"))
    report("D2 mirror", measure(S15_NO_CARROT, "mirror"))
