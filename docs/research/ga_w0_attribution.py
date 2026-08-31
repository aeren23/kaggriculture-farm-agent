#!/usr/bin/env python3
"""W-0: is the island-GA gap the EXECUTOR or the SCHEDULE?

`route-search-feasibility-2026-08-27.md` left the search saturated at -$111,319 against our
shipped build, and `executor-gap-2026-08-27.md` tried to split executor quality from schedule
quality -- then **retracted** the efficiency figures that would have done it, because
`islandga.bound` models ongoing crops as producing continuously when the engine does not.
The banks survived the retraction; the attribution did not.

This measures the attribution with no bound at all. Encode **our own shipped route's
portfolio** as an island-GA genome and run it through the **library's** executor:

* if it banks near our $167,582 -> the executor is fine and the SEARCH was the problem;
* if it banks near the GA's $56,546 -> the executor is the multiplier its author calls it.

Both reference numbers were measured against `pass`, and `evaluate.bank_of` also plays an
idle opponent, so the comparison is like for like.

**The encoding is imperfect and the plan named this as a kill condition, so it is measured
rather than asserted.** The genome allocates one crop per tile for the season; our route
*reuses* melon tiles after harvest (position (2,0) is planted on day 0 and again on day 11).
Two encodings therefore bracket the uncertainty:

* `peak` -- matches the concurrent peak exactly (day 18: STRAWBERRY 33, WHEAT 27, 14 animal
  tiles, 74 of 75 tiles occupied), which is what the genome can express faithfully;
* `melon` -- converts 12 wheat tiles to melon with `melon2=1`, spending tiles the genome
  cannot recycle, to approximate our 20 melon plantings.

If the two bracket widely, the encoding is the finding and no attribution should be claimed.
"""
import json
import os
import statistics as st
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = os.path.join(REPO, "scratch", "ext", "kaggliculture-island-ga")
if not os.path.isdir(LIB):
    raise SystemExit("island-ga not present; clone it into scratch/ext/ first")
sys.path.insert(0, LIB)

from islandga.compiler import compile_spec          # noqa: E402
from islandga.evaluate import bank_of               # noqa: E402
from islandga.genome import species_envelope        # noqa: E402

#: Measured from `agent_route` on seed 7000, engine 1.32.7 (see module docstring).
#: BUY_LAND lands on days 6 and 11; peak crew is 12; the herd reaches 10 COW + 4 SHEEP.
OUR_BASE = {
    "ne": 6,
    "sw": 11,
    "se": None,
    "plateau": 12,
    "ramp_full": 6,
    "tomato_day": 8,          # inert: we allocate no tomato
    "melon2": 1,
    "sellpol": "daily",       # our route sells on harvest, every day
    "herd": [[0, "COW", 2], [0, "SHEEP", 2], [5, "COW", 4],
             [8, "SHEEP", 2], [9, "COW", 4]],
}

#: Concurrent peak, day 18: NW 24 / NE 25 / SW 25 tiles occupied, animals included.
ENCODINGS = {
    "peak": {
        "NW": {"WHEAT": 14, "STRAWBERRY": 4},
        "NE": {"WHEAT": 8, "STRAWBERRY": 11},
        "SW": {"WHEAT": 5, "STRAWBERRY": 18},
        "SE": {},
    },
    "melon": {
        "NW": {"WHEAT": 8, "STRAWBERRY": 4, "MELON": 6},
        "NE": {"WHEAT": 5, "STRAWBERRY": 11, "MELON": 3},
        "SW": {"WHEAT": 2, "STRAWBERRY": 18, "MELON": 3},
        "SE": {},
    },
}

SEEDS = (7000, 7003, 11, 16, 42, 3)

#: Reference points, both measured against an idle opponent.
OUR_ROUTE_BANK = 167_582        # agent_route, executor-gap-2026-08-27 section 2
GA_BEST_BANK = 56_546           # island-GA best genome under its own executor


def describe(genome):
    tiles = sum(sum(v.values()) for v in genome["prog"].values())
    crops = {}
    for quad in genome["prog"].values():
        for crop, n in quad.items():
            crops[crop] = crops.get(crop, 0) + n
    herd = {}
    for _, kind, n in genome["herd"]:
        herd[kind] = herd.get(kind, 0) + n
    return tiles, crops, herd


def main():
    print("Reference points, both vs an idle opponent:")
    print("   agent_route (our shipped route)      $%s" % format(OUR_ROUTE_BANK, ","))
    print("   island-GA best, its own executor     $%s" % format(GA_BEST_BANK, ","))
    print("   the gap to attribute                 $%s\n"
          % format(OUR_ROUTE_BANK - GA_BEST_BANK, ","))

    results = {}
    for name, prog in ENCODINGS.items():
        genome = dict(OUR_BASE)
        genome["prog"] = prog
        tiles, crops, herd = describe(genome)
        print("=== encoding '%s': %d crop tiles, %s, herd %s ==="
              % (name, tiles, crops, herd))
        try:
            bp = compile_spec(json.loads(json.dumps(genome)))
        except Exception as exc:
            print("   compile FAILED: %r -- the genome cannot express this portfolio" % exc)
            continue
        banks = []
        for seed in SEEDS:
            banks.append(bank_of(bp, seed))
        results[name] = banks
        print("   banks: %s" % ", ".join(format(b, ",.0f") for b in banks))
        print("   median $%s\n" % format(st.median(banks), ",.0f"))

    # The library's own strongest hand-written species, as a sanity anchor.
    print("=== anchor: the library's own `species_envelope` ===")
    bp = compile_spec(json.loads(json.dumps(species_envelope())))
    anchor = [bank_of(bp, s) for s in SEEDS]
    print("   median $%s\n" % format(st.median(anchor), ",.0f"))

    print("=== ATTRIBUTION ===")
    for name, banks in results.items():
        med = st.median(banks)
        share = (med - GA_BEST_BANK) / (OUR_ROUTE_BANK - GA_BEST_BANK) * 100
        print("   our portfolio, library executor ('%s'): $%s"
              % (name, format(med, ",.0f")))
        print("      -> recovers %.0f%% of the gap; the remaining %.0f%% is the executor"
              % (share, 100 - share))
    print("\nReading: a HIGH recovery means the library's executor can run a good schedule")
    print("and the search was at fault. A LOW recovery means the executor caps everything")
    print("and must be fixed before any further search is worth running.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
