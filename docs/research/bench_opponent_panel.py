#!/usr/bin/env python3
"""W-1b: reproduce the live economy with an opponent PANEL, not a market shim.

This replaces the withdrawn contested-market shim. That shim was built to close a gap
which, re-measured on the pinned live engine 1.32.7, does not exist: the local market is
already contested, and the bench's real defect is **opponent strength**.

The measurements that point here, all on 1.32.7, shipped build as seat 0:

| opponent            | our bank | their bank | straw/wool/milk/melon floor |
|---------------------|---------:|-----------:|-----------------------------|
| mirror (agent_route)|   78,594 |     91,189 | 11 / 81 / 1 / 1             |
| agent_v48           |   91,434 |     86,912 |  1 /  1 / 1 / 13            |
| field_* (five)      | 100-110k |     72-77k | 1 / 34-82 / 1-27 / 1        |
| **LIVE (n=60)**     | **85,345** | **~91,800** | **1 / 1 / 1 / 1**         |

The `field_*` opponents -- recorded verbatim from real live opponents -- bank far below the
live field because a recorded stream replayed into a different world under-produces, and
that inflates our own bank by 18-29%. **Live sits between the mirror and v48**, and the
mixture weight is over-determined rather than fitted:

    from final bank : (85,345 - 78,594) / (91,434 - 78,594) = 0.526
    from gross inflow: (116,092 - 106,408) / (124,873 - 106,408) = 0.524

Two independent quantities agree to within 0.002, which is the reason to believe the
mixture is real and not a curve fitted to one number. The panel therefore runs each seed
against **both** opponents and pools, i.e. an equal-weight mixture, with no free parameter.

Result, shipped build as candidate, 8 seeds x 2 opponents = 16 episodes:

| arm    |    d10 |    d15 |    d20 |    d25 |  final |    opp | curve MAE |
|--------|-------:|-------:|-------:|-------:|-------:|-------:|----------:|
| mirror | 14,712 | 19,503 | 33,466 | 63,942 | 78,594 | 91,189 |     6,551 |
| v48    | 15,174 | 21,872 | 50,460 | 74,676 | 91,434 | 94,901 |     3,255 |
| PANEL  | 15,126 | 19,734 | 43,770 | 71,533 | 83,996 | 94,901 | **2,204** |
| LIVE   | 15,809 | 24,052 | 47,336 | 70,431 | 85,345 | 91,800 |         0 |

The panel beats either arm alone: final within **1.6%** of live and the opponent bank within
**3.4%**. The opponent bank is the check that carries the most weight, because no arm was
chosen to match it -- the mixture was set by our own bank and inflow, so agreement there is
out of sample.

**The residual is at day 15**, where the panel reads $19,734 against a live $24,052 (18%
low) and *both* arms are low. Neither of our opponents reproduces the live mid-game. That is
the honest limit of this instrument and it should be stated whenever a mid-season claim rests
on it.

**One caveat that bites immediately:** evaluating `agent_v48` as a *candidate* against this
panel is partly self-play, since v48 is one of the two arms. For that comparison, drop the
v48 arm or substitute another package of comparable strength.

A property worth keeping in view: our own SELL volume is essentially constant across every
regime -- 3,943 live, 3,971 mirror, 3,960 v48, and identical product by product (wheat
1,138, melon 120, strawberry 254, carrot 15). A recorded route produces what it produces;
only the price environment varies. That is why the opponent choice decides the answer.
"""
from __future__ import annotations

import argparse
import os
import statistics as st
import sys

from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit(
        "engine is NOT 1.32.7 (no HINGE_GAIN). Run with .venv/Scripts/python.exe -- "
        "a bare `python` may resolve to 1.32.4, which is how the shim came to be built."
    )

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHIPPED = os.path.join(REPO, "agent_route", "main.py")

#: The panel. Equal weight, no fitted parameter -- see the module docstring.
PANEL = (
    ("mirror", os.path.join(REPO, "agent_route", "main.py")),
    ("v48", os.path.join(REPO, "agent_v48", "main.py")),
)

#: Live medians, 60 episodes of submission 55803849.
LIVE = {"curve": {10: 15_809, 15: 24_052, 20: 47_336, 25: 70_431},
        "final": 85_345, "opp_final": 91_800}
CURVE_DAYS = (10, 15, 20, 25)
DEFAULT_SEEDS = (7000, 7003, 11, 16, 42, 3, 101, 555)


def play(candidate, opponent, seed):
    env = make("kaggriculture", configuration={"seed": seed}, debug=False)
    env.run([candidate, opponent])
    curve = {}
    for turn, step in enumerate(env.steps):
        curve[turn // 24] = step[0]["observation"]["farms"][0]["money"]
    return (env.steps[-1][0]["reward"] or 0.0,
            env.steps[-1][1]["reward"] or 0.0, curve)


def summarise(rows):
    return {
        "final": st.median([a for a, _, _ in rows]),
        "opp_final": st.median([b for _, b, _ in rows]),
        "curve": {d: st.median([c[d] for _, _, c in rows]) for d in CURVE_DAYS},
        "n": len(rows),
    }


def mae(summary):
    errs = [abs(summary["curve"][d] - LIVE["curve"][d]) for d in CURVE_DAYS]
    errs.append(abs(summary["final"] - LIVE["final"]))
    return sum(errs) / len(errs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--candidate", default=SHIPPED)
    args = parser.parse_args()

    print(f"candidate: {os.path.relpath(args.candidate, REPO)}")
    print(f"seeds    : {args.seeds}   (each played against every panel member)\n")

    per_opponent, pooled = {}, []
    for name, path in PANEL:
        rows = [play(args.candidate, path, s) for s in args.seeds]
        per_opponent[name] = summarise(rows)
        pooled.extend(rows)
    panel = summarise(pooled)

    head = (f"{'arm':<12}{'n':>4}" + "".join(f"{'d'+str(d):>10}" for d in CURVE_DAYS)
            + f"{'final':>11}{'opp':>11}{'MAE':>10}")
    print(head)
    print("-" * len(head))
    for name in per_opponent:
        s = per_opponent[name]
        print(f"{name:<12}{s['n']:>4}" + "".join(f"{s['curve'][d]:>10,.0f}" for d in CURVE_DAYS)
              + f"{s['final']:>11,.0f}{s['opp_final']:>11,.0f}{mae(s):>10,.0f}")
    print(f"{'PANEL':<12}{panel['n']:>4}"
          + "".join(f"{panel['curve'][d]:>10,.0f}" for d in CURVE_DAYS)
          + f"{panel['final']:>11,.0f}{panel['opp_final']:>11,.0f}{mae(panel):>10,.0f}")
    print(f"{'LIVE':<12}{60:>4}" + "".join(f"{LIVE['curve'][d]:>10,}" for d in CURVE_DAYS)
          + f"{LIVE['final']:>11,}{LIVE['opp_final']:>11,}{0:>10}")

    print(f"\npanel final ${panel['final']:,.0f} vs live ${LIVE['final']:,} "
          f"({panel['final'] - LIVE['final']:+,.0f})")
    print(f"panel opp   ${panel['opp_final']:,.0f} vs live ~${LIVE['opp_final']:,} "
          f"({panel['opp_final'] - LIVE['opp_final']:+,.0f})")
    print("\nThe opponent bank is the check that matters most: it is the one quantity a\n"
          "panel cannot fit by construction, since neither arm was chosen to match it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
