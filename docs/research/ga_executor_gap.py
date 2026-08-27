#!/usr/bin/env python3
"""Split the gap: how much of it is the SCHEDULE, and how much is the EXECUTOR?

Step 1 of `docs/plans/step11-executor.md`. The margin search saturated at −$111,319
against our shipped build, and the library's author says the reference executor is "the
MULTIPLIER on every schedule this search finds". That is a hypothesis, not a measurement,
and it is the whole basis for a multi-week executor build -- so it gets priced first.

METHOD. `islandga.bound` computes an engine-exact upper bound on end-of-season revenue,
but only for its OWN greedy-optimal tile allocation. This computes the same integral for
an ARBITRARY allocation, so a specific schedule's ceiling can be compared with what an
executor actually banks from it:

    efficiency = achieved_bank / bound_for_that_schedule

Read two efficiencies side by side:
  * the GA's best schedule under the library's reference executor;
  * our own shipped route's portfolio under our own agent.

If the reference executor runs far below ours, the executor really is the multiplier and
the build is justified. If both run at similar efficiency, the GA's schedule is simply
weaker and a better executor would not rescue it -- and we would be about to spend weeks
on the wrong half.

HONEST LIMITS, stated before the numbers so they cannot be quietly ignored:
  * The bound is *crude and relaxed by construction* -- it ignores walking, watering,
    action budgets and financing timing, and under-estimates costs. It is an upper bound,
    not a target, so efficiencies are lower bounds on quality.
  * `DEMAND` is the bound's own median-demand table, not a per-episode figure, so this
    compares two schedules on one fixed yardstick rather than predicting either.
  * Our route's allocation is counted from its recorded plantings, charging each one
    the crop's own lifetime (`max_yield_day` for one-time crops, the season remainder
    for ongoing ones). An earlier version charged every planting the whole remaining
    season and under-stated our efficiency badly; see `route_allocation`.
"""
from __future__ import annotations

import json
import os
import statistics
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
GA_DIR = os.path.join(REPO, "scratch", "ext", "kaggliculture-island-ga")
for _p in (HERE, REPO, GA_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from islandga.bound import (ANIM_CAP, COSTS, CROP, DEMAND, FERT_UNITS,  # noqa: E402
                            R, TILE_DAYS, per_tile_day)
from islandga.engine_facts import MARKET_I0, price                      # noqa: E402
from islandga.compiler import compile_spec                              # noqa: E402

CROPS = ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY")


def bound_for_allocation(alloc_tile_days, herd=None, fertilizer=True):
    """Upper-bound end-of-season bank for a GIVEN tile-day allocation.

    `alloc_tile_days` maps crop -> tile-days. Animal products enter at the engine caps
    the bound already uses, scaled by how much of a full herd the schedule actually
    buys, because a schedule with no cows cannot bank the milk line.
    """
    units = {g: 0.0 for g in DEMAND}
    for crop, tile_days in alloc_tile_days.items():
        if crop in CROP:
            units[crop] = per_tile_day(crop) * tile_days

    herd = herd or {}
    scale = {"EGG": min(1.0, herd.get("GOOSE", 0) / 4.0) if herd else 1.0,
             "MILK": min(1.0, herd.get("COW", 0) / 6.0) if herd else 1.0,
             "WOOL": min(1.0, herd.get("SHEEP", 0) / 6.0) if herd else 1.0}

    rows, gross = [], 0.0
    for good in DEMAND:
        supply = units.get(good, 0.0)
        if good in ANIM_CAP:
            supply = ANIM_CAP[good] * scale.get(good, 1.0)
        if good == "FERTILIZER":
            supply = FERT_UNITS if fertilizer else 0
        supply = int(supply)
        # The bound's own trim: stop selling once the marginal unit is worth <= $2.
        while supply > 0 and price(good, MARKET_I0 - DEMAND[good] + supply - 1) <= 2:
            supply -= 1
        revenue = R(good, DEMAND[good], supply)
        rows.append((good, supply, int(revenue)))
        gross += revenue
    rows.sort(key=lambda t: -t[2])
    return rows, int(3000 + gross - COSTS)


def genome_allocation(genome):
    """Tile-days per crop for a genome, from its `prog` table and quadrant windows.

    A quadrant contributes (30 - unlock_day) days per tile it holds; NW is owned from
    day 0. This is the same accounting the bound uses (tile-days, not tiles).
    """
    windows = {"NW": 0, "NE": genome.get("ne"), "SW": genome.get("sw"),
               "SE": genome.get("se")}
    alloc = Counter()
    for quadrant, table in (genome.get("prog") or {}).items():
        unlock = windows.get(quadrant)
        if unlock is None:
            continue                       # quadrant never bought
        days = max(0, 30 - int(unlock))
        for crop, tiles in (table or {}).items():
            if crop in CROP:
                alloc[crop] += int(tiles) * days
    return dict(alloc)


def herd_of(genome):
    herd = Counter()
    for entry in genome.get("herd") or []:
        if isinstance(entry, list) and len(entry) >= 3:
            herd[str(entry[1])] += int(entry[2])
    return dict(herd)


def route_allocation(table):
    """Tile-days for one of OUR recorded action tables, from its plantings.

    A planting occupies its tile for the crop's OWN lifetime, not for the rest of the
    season: `CROP[c]` gives `(first_yield_day, max_yield_day, yield, ongoing)`, so a
    one-time crop holds the tile for `max_yield_day` days and an ongoing one holds it
    until the season ends.

    The first version of this function charged every planting with the whole remaining
    season. That counted our 127 wheat plantings as 1,543 tile-days against a true
    ~508 -- inflating the allocation, inflating the bound, and UNDER-stating our
    efficiency. The bias ran the opposite way from the comment attached to it, which is
    exactly the kind of annotation error that survives review, so it is recorded here
    rather than silently fixed.
    """
    per_day = Counter()
    for turn_index, turn in enumerate(table):
        if not isinstance(turn, dict):
            continue
        day = turn_index // 24
        for unit in [turn.get("farmer")] + list(turn.get("hands") or []):
            if isinstance(unit, list) and len(unit) > 1 and unit[0] == "PLANT":
                crop = unit[1]
                if crop not in CROP:
                    continue
                _fy, max_yield_day, _y, ongoing = CROP[crop]
                lifetime = (30 - day) if ongoing else max_yield_day
                per_day[crop] += max(0, min(lifetime, 30 - day))
    return dict(per_day)


def report(label, alloc, herd, achieved, note=""):
    rows, bound = bound_for_allocation(alloc, herd)
    efficiency = achieved / bound if bound else 0.0
    print(f"\n=== {label} ===")
    print(f"  tile-days   { {k: int(v) for k, v in sorted(alloc.items())} }")
    print(f"  herd        { herd }")
    print(f"  BOUND for this schedule   ${bound:>10,.0f}")
    print(f"  achieved bank             ${achieved:>10,.0f}")
    print(f"  efficiency                {100*efficiency:>9.1f}%{'   ' + note if note else ''}")
    print(f"  top revenue lines: " +
          ", ".join(f"{g} ${r:,.0f}" for g, _, r in rows[:4]))
    return bound, efficiency


def main():
    import importlib.util
    from ga_fast_eval import bank_fast

    print("Bound is CRUDE and RELAXED (ignores walking, watering, action budgets and")
    print("financing; under-estimates costs). Efficiencies below are therefore LOWER")
    print("bounds on schedule quality, and comparable to each other, not absolute.")

    state_path = os.path.join(GA_DIR, "results", "margin1_final_state.json")
    state = json.load(open(state_path, encoding="utf-8"))
    genome = state["best_genome"]
    blueprint = compile_spec(json.loads(json.dumps(genome)))
    ga_banks = [bank_fast(blueprint, s) for s in (5, 13, 61, 83)]
    ga_bound, ga_eff = report(
        "GA best schedule, under the library's REFERENCE executor",
        genome_allocation(genome), herd_of(genome), statistics.mean(ga_banks))

    spec = importlib.util.spec_from_file_location(
        "_ar", os.path.join(REPO, "agent_route", "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    our_alloc = route_allocation(module._E279_LOW_ACTIONS)
    our_herd = {"COW": 10, "SHEEP": 4, "GOOSE": 0}      # LOW arm's committed portfolio
    our_bound, our_eff = report(
        "OUR shipped route (LOW arm), under OUR executor",
        our_alloc, our_herd, 167582.0,
        note="(tile-days charged at each crop's own lifetime)")

    print("\n=== VERDICT ===")
    print(f"  reference executor efficiency {100*ga_eff:.1f}%")
    print(f"  our executor efficiency       {100*our_eff:.1f}%")
    ratio = our_eff / ga_eff if ga_eff else float("inf")
    print(f"  ours realises {ratio:.2f}x as much of its own schedule's ceiling")
    print()
    if ratio >= 1.5:
        print("  -> The executor IS the multiplier. A competent executor on a searched")
        print("     schedule is worth building: the same schedule under our efficiency")
        print(f"     would bank about ${ga_bound * our_eff:,.0f}.")
    else:
        print("  -> The executor is NOT the dominant term. Both run at similar")
        print("     efficiency, so the GA's schedule is simply weaker and a better")
        print("     executor would not rescue it. Do not spend weeks on that half.")
    print(f"\n  For reference: a perfect executor on the GA schedule tops out at its")
    print(f"  bound of ${ga_bound:,.0f}; ours banks $167,582 today.")


if __name__ == "__main__":
    main()
