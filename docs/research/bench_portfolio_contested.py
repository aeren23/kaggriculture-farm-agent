#!/usr/bin/env python3
"""W-2: rank whole route packages in the regime where premium goods can actually crash.

Every portfolio decision this project has made was scored in a market where STRAWBERRY,
WOOL, MILK and MELON never fall below $120 / $96 / $6 / $1, while live they all reach the
$1 floor. `contested_market.py` closes that gap: the calibrated shim reproduces the live
price vector to a MAE of 1.8 and the live bank curve -- which it is never fitted against --
to $23 at day 20 and $63 at day 25.

Two design choices that are not incidental
------------------------------------------
**Fixed opponent, never a mirror.** The shim models *the opponent's* extra supply. Against
a mirror, swapping our candidate changes supply on both seats, so total market supply moves
by twice the build difference -- while live it moves by once. Every candidate therefore
plays the same fixed opponent (the shipped `agent_route`), which also makes
`shipped vs shipped + shim` exactly the calibration point the shim was accepted on.

**Both regimes, always.** Development rule 7: a result under one configuration is a
hypothesis. Each candidate is scored with the shim ON and OFF. If the ordering differs
between the two, that disagreement is the finding -- it is the whole reason this bench
exists -- and it must be reported rather than resolved in favour of the flattering number.

Rule 10 is respected throughout: candidates are whole packages swapped entire (via
`bench_field.CANDIDATES`), never hand-retargeted cells.
"""
from __future__ import annotations

import argparse
import os
import statistics as st
import sys
import tempfile

from kaggle_environments import make

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bench_field as BF  # noqa: E402
from contested_market import (  # noqa: E402
    SupplyBurst,
    SupplySchedule,
    observe_market,
    supply_shim,
)
from score_contested import FITTED  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OPPONENT = os.path.join(REPO, "agent_route", "main.py")

PREMIUM = ("STRAWBERRY", "WOOL", "MILK", "MELON")
DEFAULT_SEEDS = (7000, 7003, 11, 16, 42, 3, 101, 555)

#: Whole packages, with the acreage each carries. Ordered premium-light to premium-heavy,
#: because that is the axis the contested regime is expected to reorder.
DEFAULT_CANDIDATES = (
    "gen_new",            # the shipped build itself: melon 20 / strawberry 34
    "v48",                # melon 11 / strawberry 32-41, six routes behind its own router
    "frontier_v156",      # melon 11 / strawberry 41 / carrot 20
    "boatlee_v14_mel24",  # melon 24 / strawberry 42 -- the premium-heaviest we hold
)


def schedule():
    return SupplySchedule(
        SupplyBurst(product, start, end, rate)
        for product, (start, end, rate) in FITTED.items() if rate > 0
    )


def play(candidate_path, seed, sched):
    """One candidate-vs-fixed-opponent episode; returns our bank, theirs, and the market."""
    def go():
        env = make("kaggriculture", configuration={"seed": seed}, debug=False)
        env.run([candidate_path, OPPONENT])
        return (env.steps[-1][0]["reward"] or 0.0,
                env.steps[-1][1]["reward"] or 0.0,
                observe_market(env.steps))

    if sched is None:
        return go()
    with supply_shim(sched):
        return go()


def score(candidate_path, seeds, sched):
    rows = [play(candidate_path, s, sched) for s in seeds]
    ours = [a for a, _, _ in rows]
    theirs = [b for _, b, _ in rows]
    margins = [a - b for a, b, _ in rows]
    return {
        "bank": st.median(ours),
        "opp": st.median(theirs),
        "margin": st.median(margins),
        "wins": sum(1 for m in margins if m > 0),
        "n": len(margins),
        "end": {p: st.median([m["end"][p] for _, _, m in rows]) for p in PREMIUM},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--candidates", nargs="+", default=list(DEFAULT_CANDIDATES))
    args = parser.parse_args()

    sched = schedule()
    print("shim:", ", ".join(f"{p} {r:g}/d d{a}-{b}" for p, (a, b, r) in FITTED.items()))
    print(f"opponent (fixed): {os.path.relpath(OPPONENT, REPO)}")
    print(f"seeds: {args.seeds}\n")

    workdir = tempfile.mkdtemp(prefix="w2_contested_")
    results = {}
    for name in args.candidates:
        if name not in BF.CANDIDATES:
            raise SystemExit(f"unknown candidate {name!r}; have {sorted(BF.CANDIDATES)}")
        path = BF.build(name, BF.CANDIDATES[name], workdir)
        BF.verify_entry_point(path, name)
        off = score(path, args.seeds, None)
        on = score(path, args.seeds, sched)
        results[name] = (off, on)
        print(f"  scored {name}")

    for label, index in (("UNCONTESTED  (the regime every prior decision used)", 0),
                         ("CONTESTED    (calibrated to live)", 1)):
        print(f"\n=== {label} ===")
        head = (f"{'candidate':<20}{'our bank':>11}{'opp bank':>11}{'margin':>11}"
                f"{'W-L':>8}   " + "".join(f"{p[:5]:>7}" for p in PREMIUM) + "  end $")
        print(head)
        print("-" * len(head))
        ranked = sorted(results.items(), key=lambda kv: -kv[1][index]["margin"])
        for name, pair in ranked:
            r = pair[index]
            print(f"{name:<20}{r['bank']:>11,.0f}{r['opp']:>11,.0f}{r['margin']:>+11,.0f}"
                  f"{f'{r['wins']}-{r['n']-r['wins']}':>8}   "
                  + "".join(f"{r['end'][p]:>7.0f}" for p in PREMIUM))

    print("\n=== DOES THE REGIME REORDER THEM? ===")
    off_rank = [n for n, _ in sorted(results.items(), key=lambda kv: -kv[1][0]["margin"])]
    on_rank = [n for n, _ in sorted(results.items(), key=lambda kv: -kv[1][1]["margin"])]
    print(f"  uncontested: {' > '.join(off_rank)}")
    print(f"  contested  : {' > '.join(on_rank)}")
    print("  ORDER CHANGES" if off_rank != on_rank else "  order is unchanged")

    print(f"\n{'candidate':<20}{'margin OFF':>13}{'margin ON':>13}{'shift':>13}")
    for name in args.candidates:
        off, on = results[name]
        print(f"{name:<20}{off['margin']:>+13,.0f}{on['margin']:>+13,.0f}"
              f"{on['margin'] - off['margin']:>+13,.0f}")
    print("\nA candidate whose margin falls further than the others under contention was "
          "being paid by the bench for premium acreage the live market will not pay for.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
