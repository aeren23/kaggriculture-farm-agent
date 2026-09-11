#!/usr/bin/env python3
"""Triage candidate agents by BOARD SHAPE, not by novelty.

Measured 2026-09-11: every public package this project has pulled — `shop-router-0909`,
`soil`, `moon`, `two-coins`, `shape-the-shop`, `public-state-router` — plants the **same
board**: ~162 wheat / 31 carrot / 12 melon / 33 strawberry, 238–240 tiles, land on days 6 and
11. They are one lineage, and swapping between them is worth low single-digit thousands of
bank. Meanwhile the top of the live board contains agents on a structurally different plan —
`Otter Vibe` (ladder 3017) plants **141** tiles, **zero** carrot, 66 fewer wheat, and buys land
on day **5**.

So "is this notebook new?" is the wrong scan filter; the useful one is **"is this a different
board?"**. This runs each candidate for one self-play episode, profiles what it actually
plants, and reports its distance from a reference build — so a candidate that is merely
another sibling of what we already run can be dropped in a minute instead of measured for
twenty.

A candidate that scores SAME-LINEAGE is not worthless — it may still win on margin, which is
what `tools/bench/paired_measure.py` is for. It just isn't a new *direction*, and only a new
direction moves us off the plateau this lineage sits on.

    python board_shape_scan.py <reference main.py> <candidate main.py> [more...] [--seed N]
"""
import os
import sys
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from kaggle_environments import make                      # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

CROPS = ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY")
#: total-planting difference at which two builds stop being the same plan. The lineage above
#: spans 238-240 tiles across six packages, so anything inside ~10 is noise, not a decision.
SAME_LINEAGE_TILES = 12


def shape(path, seed):
    """One self-play episode; what the build actually plants, read from the tile grid."""
    env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": int(seed)})
    env.reset(2)
    env.run([path, path])

    plants = set()
    hands = {}
    land = []
    quads = 1
    for turn, step in enumerate(env.steps):
        farm = step[0]["observation"]["farms"][0]
        day = turn // 24
        hands[day] = max(hands.get(day, 0), len(farm.get("hands") or []))
        now = len(farm.get("unlocked_quadrants") or [])
        if now > quads:
            land.append(day)
            quads = now
        for y, row in enumerate(farm.get("tiles") or []):
            for x, cell in enumerate(row):
                if isinstance(cell, dict) and cell.get("kind") == "PLANT":
                    plants.add((y, x, cell.get("crop"), cell.get("planted_day")))

    crops = Counter(c for _, _, c, _ in plants)
    return {
        "name": os.path.basename(os.path.dirname(path)) or path,
        "bank": float(env.state[0].reward or 0),
        "crops": crops, "total": sum(crops.values()),
        "crew_mean": sum(hands.values()) / max(1, len(hands)),
        "crew_peak": max(hands.values()) if hands else 0,
        "land": land,
    }


def distance(ref, cand):
    """Per-crop absolute tile difference, plus land-day difference."""
    crop_delta = sum(abs(cand["crops"].get(c, 0) - ref["crops"].get(c, 0)) for c in CROPS)
    land_delta = 0
    for a, b in zip(ref["land"] + [99, 99], cand["land"] + [99, 99]):
        land_delta += abs(a - b)
    return crop_delta, land_delta


def main():
    argv = sys.argv[1:]
    seed = 4002
    args = []
    i = 0
    while i < len(argv):
        if argv[i] == "--seed" and i + 1 < len(argv):
            seed = int(argv[i + 1])
            i += 2
            continue
        args.append(argv[i])
        i += 1
    if len(args) < 2:
        raise SystemExit(__doc__.strip().splitlines()[-1])

    ref = shape(args[0], seed)
    rows = [shape(p, seed) for p in args[1:]]

    head = ("%-26s%11s%7s%7s%7s%7s%7s%8s%8s%9s"
            % ("build", "bank", "WHEAT", "CARROT", "MELON", "STRAW", "total", "crew", "land",
               "verdict"))
    print("seed %d, self-play\n" % seed)
    print(head)
    print("-" * len(head))

    def line(r, verdict):
        print("%-26s%11s%7d%7d%7d%7d%7d%4.1f/%-3d%8s%9s"
              % (r["name"][:24], format(r["bank"], ",.0f"),
                 r["crops"].get("WHEAT", 0), r["crops"].get("CARROT", 0),
                 r["crops"].get("MELON", 0), r["crops"].get("STRAWBERRY", 0), r["total"],
                 r["crew_mean"], r["crew_peak"],
                 ",".join(str(d) for d in r["land"]) or "-", verdict))

    line(ref, "REFERENCE")
    broken = []
    for r in rows:
        crop_delta, land_delta = distance(ref, r)
        # A build that fails to load plants nothing and banks its starting money, which
        # scores as maximally "DIFFERENT" -- the most misleading verdict this scan can
        # give, and the same "no effect vs never ran" trap that has caught this project
        # repeatedly. Call it what it is instead.
        if r["total"] == 0:
            verdict = "BROKEN"
            broken.append(r["name"])
        elif crop_delta <= SAME_LINEAGE_TILES and land_delta == 0:
            verdict = "SAME"
        else:
            verdict = "DIFFERENT"
        line(r, verdict)

    print("\nper-crop tile distance from the reference, and land-day distance:")
    for r in rows:
        crop_delta, land_delta = distance(ref, r)
        print("   %-26s crops %3d tiles   land %2d days" % (r["name"][:24], crop_delta, land_delta))

    if broken:
        print("\nBROKEN: %s planted nothing and banked the starting money -- the build did not"
              % ", ".join(broken))
        print("load. Check for a missing data file or a different entry point before reading")
        print("anything into its shape.")

    print("\nThe bank column is ONE self-play seed and is not a performance signal -- read it")
    print("only as evidence the build ran. Measured 2026-09-11: a candidate that banked 136,842")
    print("here against our 130,726 then lost 0-20 by a median of $11,586 on the paired bench.")

    print("\nSAME means another sibling of the build we already run -- it can still win on")
    print("margin (measure it with tools/bench/paired_measure.py), but it is not a new plan.")
    print("DIFFERENT is the one worth reading closely; see tools/replay/board_profile.py for")
    print("what the live top of the board plants.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
