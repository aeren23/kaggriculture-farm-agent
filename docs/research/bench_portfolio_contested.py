#!/usr/bin/env python3
"""W-2: rank whole route packages against the calibrated opponent panel.

This file previously scored candidates under the contested-market shim. That shim was
**withdrawn** on 2026-08-31: the gap it was built to close was an artefact of running under
kaggle-environments 1.32.4 instead of the pinned live 1.32.7. See
`docs/analyzes/bench-invalidation-and-the-realization-gap-2026-08-31.md` section 0.

What survived the retraction is the reason this bench is still needed: the `field_*`
opponents that every prior portfolio decision was scored against **bank $72k-$77k where
live opponents bank ~$91,800**, which inflates our own bank by 18-29%. The replacement is
the two-opponent panel from `bench_opponent_panel.py`, which reproduces the live final bank
to 1.6% and the live opponent bank to 3.4%.

Why margin, and why the self-play rows are marked rather than dropped
---------------------------------------------------------------------
Every candidate plays the **same two fixed opponents**, so the comparison is like for like.
Two of the candidates are themselves panel members, which makes one of their two arms a
self-mirror -- and a self-mirror is the harshest matchup we measured (two identical builds
saturate the same goods maximally: `agent_route` banks 78,594 against itself and 91,434
against v48). Dropping those rows would change the comparison basis for two candidates
only, so they are kept and **flagged**; the per-arm table below is printed precisely so the
asymmetry is visible instead of buried in a pooled number.

**Margin is the headline, not bank.** The rating pays for wins, both players share one
market, and margin against a fixed opponent is directly comparable across candidates in a
way that absolute bank is not.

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
from kaggle_environments.envs.kaggriculture import kaggriculture as kg

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit(
        "engine is NOT 1.32.7 (no HINGE_GAIN). Run with .venv/Scripts/python.exe -- "
        "a bare `python` may resolve to 1.32.4, which is how the withdrawn shim arose."
    )

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bench_field as BF  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

#: The panel, from `bench_opponent_panel.py`. Fixed for every candidate.
PANEL = (
    ("mirror", os.path.join(REPO, "agent_route", "main.py")),
    ("v48", os.path.join(REPO, "agent_v48", "main.py")),
)

#: Which candidate is which panel member, so self-play arms can be marked.
SELF_ARM = {"gen_new": "mirror", "v48": "v48"}

DEFAULT_SEEDS = (7000, 7003, 11, 16, 42, 3)

#: Whole packages, ordered premium-light to premium-heavy.
DEFAULT_CANDIDATES = (
    "gen_new",            # the shipped build: melon 20 / strawberry 34
    "v48",                # melon 11 / strawberry 32-41, six routes behind its own router
    "frontier_v156",      # melon 11 / strawberry 41 / carrot 20
    "boatlee_v14_mel24",  # melon 24 / strawberry 42 -- the premium-heaviest we hold
)


def play(candidate_path, opponent_path, seed, candidate_seat):
    """One episode with the candidate in `candidate_seat`; returns (ours, theirs).

    Both seats are always played. The first pass of this bench ran seat 0 only and the
    self-play arms came back 2-4 and 1-5 -- with identical binaries on both sides that is
    not noise, it is a seat asymmetry (the two seats open in different quadrants). Scoring
    a candidate in one seat only would charge it for that asymmetry.
    """
    order = ([candidate_path, opponent_path] if candidate_seat == 0
             else [opponent_path, candidate_path])
    env = make("kaggriculture", configuration={"seed": seed}, debug=False)
    env.run(order)
    ours = env.steps[-1][candidate_seat]["reward"] or 0.0
    theirs = env.steps[-1][1 - candidate_seat]["reward"] or 0.0
    return (ours, theirs)


def arm_summary(rows):
    margins = [a - b for a, b in rows]
    # Ties are counted separately, not folded into losses. With both seats played, a
    # self-mirror produces exact ties on every seed where the two orders cancel; the first
    # version of this counter reported those arms as 4-8 and 1-11 when their margin was
    # exactly 0, which reads as a rout and is the opposite of what happened.
    return {
        "bank": st.median([a for a, _ in rows]),
        "opp": st.median([b for _, b in rows]),
        "margin": st.median(margins),
        "wins": sum(1 for m in margins if m > 0),
        "losses": sum(1 for m in margins if m < 0),
        "ties": sum(1 for m in margins if m == 0),
        "n": len(margins),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--candidates", nargs="+", default=list(DEFAULT_CANDIDATES))
    args = parser.parse_args()

    print(f"panel   : {', '.join(n for n, _ in PANEL)}  (fixed for every candidate)")
    print(f"seeds   : {args.seeds}")
    print(f"episodes: {len(args.candidates)} x {len(PANEL)} x {len(args.seeds)} "
          f"= {len(args.candidates) * len(PANEL) * len(args.seeds)}\n")

    workdir = tempfile.mkdtemp(prefix="w2_panel_")
    results = {}
    for name in args.candidates:
        if name not in BF.CANDIDATES:
            raise SystemExit(f"unknown candidate {name!r}; have {sorted(BF.CANDIDATES)}")
        path = BF.build(name, BF.CANDIDATES[name], workdir)
        BF.verify_entry_point(path, name)
        per_arm, pooled = {}, []
        for arm_name, arm_path in PANEL:
            rows = [play(path, arm_path, s, seat)
                    for s in args.seeds for seat in (0, 1)]
            per_arm[arm_name] = arm_summary(rows)
            pooled.extend(rows)
        results[name] = (per_arm, arm_summary(pooled))
        print(f"  scored {name}")

    print("\n=== PER ARM (a * marks a self-play arm: candidate IS that panel member) ===")
    head = f"{'candidate':<20}{'arm':<9}{'our bank':>11}{'opp bank':>11}{'margin':>11}{'W-L-T':>10}"
    print(head)
    print("-" * len(head))
    for name in args.candidates:
        per_arm, _ = results[name]
        for arm_name, _ in PANEL:
            r = per_arm[arm_name]
            mark = "*" if SELF_ARM.get(name) == arm_name else " "
            print(f"{name:<20}{arm_name + mark:<9}{r['bank']:>11,.0f}{r['opp']:>11,.0f}"
                  f"{r['margin']:>+11,.0f}{f'{r["wins"]}-{r["losses"]}-{r["ties"]}':>10}")

    print("\n=== POOLED OVER THE PANEL, ranked by margin ===")
    head = f"{'candidate':<20}{'our bank':>11}{'opp bank':>11}{'margin':>11}{'W-L':>8}   note"
    print(head)
    print("-" * len(head))
    for name, (_, p) in sorted(results.items(), key=lambda kv: -kv[1][1]["margin"]):
        note = "one arm is self-play" if name in SELF_ARM else ""
        print(f"{name:<20}{p['bank']:>11,.0f}{p['opp']:>11,.0f}{p['margin']:>+11,.0f}"
              f"{f'{p["wins"]}-{p["losses"]}-{p["ties"]}':>10}   {note}")

    print("\nLIVE reference for the shipped build: bank $85,345, opponent ~$91,800 "
          "(margin about -$6,500).")
    print("Read the per-arm table before the pooled one: two candidates carry a self-mirror "
          "arm and\ntwo do not, and a self-mirror is the harshest matchup measured.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
