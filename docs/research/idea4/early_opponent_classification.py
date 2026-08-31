#!/usr/bin/env python3
"""Idea 4: can the opponent's melon commitment be read EARLY from cumulative plantings?

The standing finding is that an opponent "is not classifiable above the 72% base rate until
day 12". That was computed from **concurrent** tile counts, and melon-heavy builds replant
about 1.41x, so an instantaneous count genuinely carries little signal.

Cumulative plantings are a different quantity and they are fully observable: every PLANT
tile carries its own `crop` and `planted_day`, and both farms are visible to both players
every turn. Walking the episode and collecting the set of
`(y, x, crop, planted_day)` therefore recovers **every planting event**, including tiles that
were later harvested and replanted, with no diffing and no inference.

The action stream is NOT the same quantity and must not be used as an equality gate. The
engine rejects PLANT requests when seeds run short, and its atomic validation drops *all*
requests for a crop when the turn's demand exceeds the seeds held -- so the action stream
contains plantings that never happened. Measured here: 21 of 142 seats disagree, always with
`tiles < actions`, by as much as 11 requests against 7 actual plantings.

That also corrects a foundational number. The dataset's own `features.py` builds
`plants_<crop>` by counting PLANT **actions**, so every melon-19 / melon-12 bucket boundary
this project has used is a count of *requests*, not of plantings. Tiles are the right
quantity, and -- decisively for this idea -- tiles are the only one an agent can observe:
we see the opponent's board every turn, never their action list.

The gate here is therefore the mechanically necessary relation `tiles <= actions`.
"""
import glob
import json
import os
import statistics as st
from collections import Counter, defaultdict

CROPS = {"WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY"}
TURNS_PER_DAY = 24
#: Live buckets from `rps-cycle-and-the-55784274-drop-2026-08-26.md`.
HEAVY_MIN = 19
LIGHT_MAX = 12


def plantings_from_tiles(steps, seat):
    """Every planting event as (crop, planted_day), from the tile grid alone."""
    events = set()
    for step in steps:
        try:
            tiles = step[0]["observation"]["farms"][seat]["tiles"]
        except (KeyError, IndexError, TypeError):
            continue
        for y, row in enumerate(tiles):
            for x, cell in enumerate(row):
                if isinstance(cell, dict) and cell.get("kind") == "PLANT":
                    crop = cell.get("crop")
                    if crop in CROPS:
                        events.add((y, x, crop, cell.get("planted_day")))
    return [(c, d) for _, _, c, d in events]


def plantings_from_actions(steps, seat):
    """Independent count from the action stream, for the integrity gate."""
    counts = Counter()
    for turn, step in enumerate(steps):
        action = step[seat].get("action") or {}
        units = [action.get("farmer")] + list(action.get("hands") or [])
        for unit in units:
            if unit and unit[0] == "PLANT" and len(unit) > 1 and unit[1] in CROPS:
                counts[unit[1]] += 1
    return counts


def load(path):
    replay = json.load(open(path, encoding="utf-8"))
    return replay if "steps" in replay else replay.get("replay", replay)


def main():
    paths = sorted(glob.glob("docs/web-search/top5_replays/*/replays_raw/*.json"))
    if not paths:
        raise SystemExit("no replays found under docs/web-search/top5_replays/")

    seats = []          # one entry per (episode, seat)
    gate_ok = gate_bad = 0
    rejected = []       # (requests, plantings) for seats where the engine refused some
    for path in paths:
        replay = load(path)
        steps = replay["steps"]
        for seat in (0, 1):
            tile_events = plantings_from_tiles(steps, seat)
            by_crop = Counter(c for c, _ in tile_events)
            action_counts = plantings_from_actions(steps, seat)
            # Gate: a planting cannot exist without a request, so tiles <= actions.
            tiles_n, acts_n = by_crop.get("MELON", 0), action_counts.get("MELON", 0)
            if tiles_n <= acts_n:
                gate_ok += 1
                if tiles_n < acts_n:
                    rejected.append((acts_n, tiles_n))
            else:
                gate_bad += 1
                print(f"  IMPOSSIBLE {os.path.basename(path)} seat{seat}: "
                      f"tiles={tiles_n} > actions={acts_n}")
            cum = defaultdict(int)
            for crop, day in tile_events:
                if crop == "MELON" and day is not None:
                    cum[int(day)] += 1
            seats.append({"final": by_crop.get("MELON", 0), "by_day": cum,
                          "straw": by_crop.get("STRAWBERRY", 0)})

    print(f"\nGATE (tiles <= actions, mechanically necessary): "
          f"{gate_ok} hold, {gate_bad} violated, n={len(seats)} seats")
    if gate_bad:
        print("  A violation is impossible -- the parser is wrong. Stop here.")
        return 1
    if rejected:
        worst = max(rejected, key=lambda r: r[0] - r[1])
        over = sum(a - t for a, t in rejected)
        print(f"  {len(rejected)} of {len(seats)} seats issued melon PLANT requests the "
              f"engine refused: {over} requests in total, worst seat {worst[0]} "
              f"requested / {worst[1]} planted.")
        print("  => the corpus's `plants_melon` column, which counts ACTIONS, "
              "over-counts by exactly this.")

    labelled = [s for s in seats if s["final"] >= HEAVY_MIN or s["final"] <= LIGHT_MAX]
    heavy = [s for s in labelled if s["final"] >= HEAVY_MIN]
    print(f"\nfinal melon plantings: median {st.median([s['final'] for s in seats])}, "
          f"range {min(s['final'] for s in seats)}-{max(s['final'] for s in seats)}")
    print(f"labelled seats: {len(labelled)}  (HEAVY >={HEAVY_MIN}: {len(heavy)}, "
          f"LIGHT <={LIGHT_MAX}: {len(labelled) - len(heavy)}), "
          f"{len(seats) - len(labelled)} in the ambiguous 13-18 band")
    base = max(len(heavy), len(labelled) - len(heavy)) / len(labelled)
    print(f"base rate (always guess the majority): {base * 100:.1f}%\n")

    print("Accuracy of a cumulative-melon threshold rule, by the day the call is made.")
    print("The threshold is chosen per day to maximise accuracy -- an optimistic ceiling,")
    print("not a deployable rule, which is the right way to ask 'is the signal there at all'.\n")
    print(f"{'day':>4}{'best acc':>10}{'threshold':>11}{'vs base':>10}"
          f"{'HEAVY mean':>12}{'LIGHT mean':>12}")
    print("-" * 59)
    for day in range(0, 16):
        cums = []
        for s in labelled:
            c = sum(n for d, n in s["by_day"].items() if d <= day)
            cums.append((c, s["final"] >= HEAVY_MIN))
        best, best_thr = 0.0, None
        for thr in range(0, max(c for c, _ in cums) + 2):
            acc = sum(1 for c, is_heavy in cums if (c >= thr) == is_heavy) / len(cums)
            if acc > best:
                best, best_thr = acc, thr
        hm = st.mean([c for c, h in cums if h]) if any(h for _, h in cums) else 0
        lm = st.mean([c for c, h in cums if not h]) if any(not h for _, h in cums) else 0
        print(f"{day:>4}{best * 100:>9.1f}%{best_thr:>11}{(best - base) * 100:>+9.1f}pp"
              f"{hm:>12.1f}{lm:>12.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
