#!/usr/bin/env python3
"""W-5 follow-up: exact CARE coverage, ours vs the live field, and its idle budget.

Section F of `w5_frontrun_damage.py` found opponents issue ~1.9x our CARE actions
while holding ~12% fewer animals.  That was a raw action count and could not tell
redundant CARE (the engine no-ops a second CARE on an already-cared animal) from
real coverage.  This script resolves each CARE to the tile the acting unit was
standing on, so it counts *distinct animal-days actually cared for*.

It also prices the opportunity: how many of our un-cared animal-days had an idle
(PASS) unit-action available on the same day, which is the budget a hypothetical
"idle hand -> CARE" guard would draw on.

Engine facts this relies on (verified in kaggriculture.py):
  * CARE requires the unit to stand on the animal tile and no-ops if
    `cared_today` is already set.
  * `pending_care_bonus` increments only when the animal is BOTH cared and fed
    that day, and is consumed on the next production day -- so an un-cared
    animal-day is directly forgone yield.

Measurement only.  No source file is modified.
"""
from __future__ import annotations

import collections
import glob
import json
import os
import statistics
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(REPO, "replays", "submission-55680246", "replays_raw")
OUR = "ali eren"
TPD = 24


def load():
    for path in sorted(glob.glob(os.path.join(RAW, "*.json"))):
        with open(path, encoding="utf-8") as fh:
            r = json.load(fh)
        teams = r.get("info", {}).get("TeamNames") or []
        hits = [i for i, n in enumerate(teams) if OUR in str(n).lower()]
        if not hits or len(hits) == 2:
            continue
        yield os.path.basename(path).split("-")[1], r, hits[0]


def unit_positions(farm):
    """idx 0 = farmer, idx 1+ = hands, as (x, y) tuples."""
    out = [tuple(farm.get("farmer") or (0, 0))]
    for h in (farm.get("hands") or []):
        out.append(tuple(h))
    return out


def animal_tiles(farm):
    tiles = farm.get("tiles") or []
    out = set()
    for y, row in enumerate(tiles):
        for x, tile in enumerate(row):
            if isinstance(tile, dict) and tile.get("animal"):
                out.add((x, y))
    return out


def analyse(steps, seat):
    n = len(steps)
    cared_days = 0          # animal-days with a successful CARE
    fed_days = 0
    animal_days = 0
    idle_on_uncared = 0     # PASS actions available on days with uncared animals
    uncared_days = 0
    per_day = []
    for d in range(n // TPD):
        t0 = d * TPD
        farms = steps[t0][0]["observation"].get("farms") or []
        if seat >= len(farms):
            continue
        animals = animal_tiles(farms[seat])
        if not animals:
            continue
        cared, fed, idle = set(), set(), 0
        for h in range(TPD):
            t = t0 + h
            if t >= n:
                break
            act = steps[t][seat].get("action") or {}
            if not isinstance(act, dict):
                continue
            farms_t = steps[t][0]["observation"].get("farms") or []
            if seat >= len(farms_t):
                continue
            pos = unit_positions(farms_t[seat])
            units = ([act["farmer"]] if act.get("farmer") else [["PASS"]]) + list(
                act.get("hands") or [])
            for idx, u in enumerate(units):
                op = u[0] if isinstance(u, list) and u else "PASS"
                if op == "PASS":
                    idle += 1
                    continue
                if op not in ("CARE", "FEED"):
                    continue
                if idx >= len(pos):
                    continue
                p = pos[idx]
                if p not in animals:
                    continue
                (cared if op == "CARE" else fed).add(p)
        animal_days += len(animals)
        cared_days += len(cared)
        fed_days += len(fed)
        miss = len(animals) - len(cared)
        if miss > 0:
            uncared_days += miss
            idle_on_uncared += idle
        per_day.append((d, len(animals), len(cared), len(fed), idle))
    return dict(animal_days=animal_days, cared_days=cared_days, fed_days=fed_days,
                uncared_days=uncared_days, idle_on_uncared=idle_on_uncared,
                per_day=per_day)


def main():
    eps = list(load())
    print("Loaded %d competitive replays\n" % len(eps))
    agg = {"us": collections.Counter(), "opp": collections.Counter()}
    cov = {"us": [], "opp": []}
    hour_hist = {"us": collections.Counter(), "opp": collections.Counter()}
    for eid, r, seat in eps:
        steps = r["steps"]
        for s in (0, 1):
            who = "us" if s == seat else "opp"
            a = analyse(steps, s)
            for k in ("animal_days", "cared_days", "fed_days", "uncared_days",
                      "idle_on_uncared"):
                agg[who][k] += a[k]
            if a["animal_days"]:
                cov[who].append(a["cared_days"] / a["animal_days"])
        # when in the day do PASS actions sit, for us?
        for t in range(len(steps)):
            act = steps[t][seat].get("action") or {}
            if not isinstance(act, dict):
                continue
            units = ([act["farmer"]] if act.get("farmer") else []) + list(
                act.get("hands") or [])
            for u in units:
                if (u[0] if isinstance(u, list) and u else "PASS") == "PASS":
                    hour_hist["us"][t % TPD] += 1

    print("=" * 78)
    print("CARE / FEED COVERAGE (distinct animal-days with a successful action)")
    print("=" * 78)
    print("  %-5s%14s%14s%14s%12s" % ("", "animal-days", "CARE cover", "FEED cover",
                                      "per-ep cared"))
    for who in ("us", "opp"):
        c = agg[who]
        ad = c["animal_days"] or 1
        print("  %-5s%14d%13.1f%%%13.1f%%%12.0f"
              % (who, c["animal_days"], c["cared_days"] / ad * 100,
                 c["fed_days"] / ad * 100, c["cared_days"] / len(eps)))
    print("\n  per-episode CARE coverage: us mean %.1f%% (sd %.1f) | opp mean %.1f%% (sd %.1f)"
          % (statistics.mean(cov["us"]) * 100, statistics.pstdev(cov["us"]) * 100,
             statistics.mean(cov["opp"]) * 100, statistics.pstdev(cov["opp"]) * 100))

    print("\n" + "=" * 78)
    print("THE IDLE BUDGET -- can a guard pay for the missing CARE?")
    print("=" * 78)
    c = agg["us"]
    print("  our un-cared animal-days per episode      : %8.0f"
          % (c["uncared_days"] / len(eps)))
    print("  opponents' un-cared animal-days per episode: %8.0f"
          % (agg["opp"]["uncared_days"] / len(eps)))
    print("  our idle (PASS) unit-actions on those days: %8.0f"
          % (c["idle_on_uncared"] / len(eps)))
    print("  idle actions available per missing CARE   : %8.1f"
          % (c["idle_on_uncared"] / max(1, c["uncared_days"])))
    print("\n  when our idle sits, by hour of day (PASS count per episode):")
    row = "    "
    for h in range(TPD):
        row += "%s:%d " % (h, hour_hist["us"][h] // len(eps))
        if h % 8 == 7:
            print(row)
            row = "    "
    if row.strip():
        print(row)


if __name__ == "__main__":
    main()
