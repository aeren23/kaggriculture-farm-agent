#!/usr/bin/env python3
"""How a seat tends its crops: at what age it waters, fertilizes and harvests, and for how much.

For each compact replay, re-simulates the episode and inspects every unit action against the tile
it lands on (state before the step): FERTILIZE by crop and plant age, HARVEST by crop, age and
units collected, WATER by crop. Aggregated over all seats of the given replays (or per team).

    python crop_practice.py <compact dir> [--limit 30] [--team NAME]
"""
import argparse
import glob
import gzip
import json
import os
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def one(path):
    import resim_ledger as rl
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        rec = json.load(fh)
    teams = rec.get("teams") or ["seat0", "seat1"]
    tally = {t: defaultdict(Counter) for t in teams}
    holder = {}

    def hook(step, seat, action):
        ctx = holder.get("ctx")
        farms = rl._CTX.farms if rl._CTX is not None else None
        if farms is None or not isinstance(action, dict):
            return action
        farm = farms[seat]
        day = step // 24
        units = [farm["farmer"]] + list(farm.get("hands") or [])
        acts = [action.get("farmer")] + list(action.get("hands") or [])
        t = tally[teams[seat]]
        for pos, a in zip(units, acts):
            if not isinstance(a, list) or not a or a[0] not in ("FERTILIZE", "HARVEST", "WATER"):
                continue
            tile = farm["tiles"][pos[1]][pos[0]]
            if not (isinstance(tile, dict) and tile.get("kind") == "PLANT"):
                if a[0] == "HARVEST" and isinstance(tile, dict) and "animal" in tile:
                    t["animal_harvest"][tile["animal"]] += int(tile.get("yield_units", 0))
                continue
            crop, age = tile["crop"], day - tile["planted_day"]
            if a[0] == "FERTILIZE":
                t["fert"][(crop, age)] += 1
            elif a[0] == "WATER":
                t["water"][crop] += 1
            else:
                t["harv_n"][(crop, age)] += 1
                t["harv_u"][(crop, age)] += int(tile.get("yield_units", 0))
        return action

    ctx, ver = rl.resimulate(rec, override_actions=hook)
    return {t: {k: {str(kk): vv for kk, vv in v.items()} for k, v in d.items()} for t, d in tally.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--limit", type=int, default=30)
    ap.add_argument("--team", default="")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    paths = sorted(glob.glob(os.path.join(args.src, "*.json.gz")))[:args.limit]
    total = defaultdict(Counter)
    seats = 0
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for res in pool.map(one, paths):
            for team, d in res.items():
                if args.team and team != args.team:
                    continue
                seats += 1
                for k, v in d.items():
                    total[k].update(v)
    print("seats", seats)
    print("FERTILIZE per seat by (crop, age):")
    for k, v in sorted(total["fert"].items(), key=lambda kv: -kv[1])[:20]:
        print("   %-24s %5.1f" % (k, v / seats))
    print("HARVEST per seat by (crop, age): count, mean units")
    for k, v in sorted(total["harv_n"].items(), key=lambda kv: -kv[1])[:24]:
        print("   %-24s %5.1f   %.2f" % (k, v / seats, total["harv_u"][k] / v))
    print("WATER per seat by crop:", {k: round(v / seats) for k, v in total["water"].items()})
    print("animal harvest units per seat:", {k: round(v / seats) for k, v in total["animal_harvest"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
