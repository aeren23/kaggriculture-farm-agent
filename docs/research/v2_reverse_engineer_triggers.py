#!/usr/bin/env python3
"""V2 reverse-engineering pass 1: what triggers the top field's CARROT on/off decision?

W-F (docs/analyzes/route-fragmentation-and-liquidation-timing-2026-08-25.md) established
that 4 of the 5 true top-5 teams run genuinely reactive policies, and that CARROT is the
clearest visible symptom: the same team plants either ~0 or ~20-43 carrot tiles against
the SAME opponent, never in between. W-F sec 7 explicitly left the trigger unidentified.

This closes that question, because it is the smallest tractable entry point into the
whole reactive-policy question: a binary label with a clean split, on data already on
disk, whose answer is directly implementable as a guard-layer branch.

**Primary hypothesis, from the engine itself**: `PET_CAFE` is the ONLY shop whose demand
list is exactly `["CARROT"]`, and `FARMERS_MARKET` is the only other shop carrying CARROT
at all. Shops unlock every `townShopUnlockInterval` (3) days by a seeded draw WITH
replacement (1.32.7, `MAX_SHOP_INSTANCES = 8`), so a given game may unlock PET_CAFE
early, late, repeatedly, or never. If the field plants carrot exactly when a carrot sink
exists, that is the same architectural shape as our own YARN_STORE -> wool expert latch,
and directly portable.

Emits `v2_carrot_trigger.csv`: one row per (team, episode) with the label, the decision
turn, and the full shop-unlock timeline, so alternative hypotheses can be tested against
the same extraction without re-parsing 2.1 GB of replays.
"""
from __future__ import annotations

import csv
import glob
import json
import os
import statistics as st
from collections import Counter, defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUR_RAW = os.path.join(REPO, "replays", "submission-55727292", "replays_raw")
TOP5_DIR = os.path.join(REPO, "docs", "web-search", "top5_replays")
OUT_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "v2_carrot_trigger.csv")
OUR_NAME = "ali eren"
TURNS_PER_DAY = 24

TOP5_TEAMS = {
    "16644287": ("ryo_hasegawa", "#1", 3089.3),
    "16714457": ("crop_dusta", "#2", 3031.1),
    "16734551": ("junseok_lee", "#3", 2966.3),
    "16705390": ("subramanya_n", "#4", 2965.2),
    "16711376": ("arman_tuganbaev", "#5", 2911.8),
}

CARROT_SHOPS = ("PET_CAFE", "FARMERS_MARKET")


def find_seat(teams, key_words):
    cand = [i for i, n in enumerate(teams)
            if any(w in str(n).lower() for w in key_words if len(w) > 2)]
    return cand[0] if len(cand) == 1 else None


def our_seat(replay):
    teams = replay["info"]["TeamNames"]
    hits = [i for i, n in enumerate(teams) if OUR_NAME in str(n).lower()]
    return hits[0] if len(hits) == 1 else None


def shop_timeline(steps):
    """day -> tuple(unlocked_shops) sampled once per day (only changes at end of day)."""
    out = {}
    for t in range(0, len(steps), TURNS_PER_DAY):
        town = steps[t][0]["observation"].get("town") or {}
        out[t // TURNS_PER_DAY] = tuple(town.get("unlocked_shops") or ())
    return out


def first_shop_day(timeline, shop):
    """First day on which `shop` appears in the unlocked list; None if never."""
    for day in sorted(timeline):
        if shop in timeline[day]:
            return day
    return None


def shop_count_at_day(timeline, shop, day):
    shops = timeline.get(day) or timeline.get(max(timeline), ())
    return sum(1 for s in shops if s == shop)


def first_plant_turn(steps, seat, crop):
    for t in range(len(steps)):
        act = steps[t][seat].get("action") or {}
        if not isinstance(act, dict):
            continue
        cells = [act.get("farmer")] + list(act.get("hands") or [])
        for c in cells:
            if isinstance(c, list) and len(c) >= 2 and c[0] == "PLANT" and c[1] == crop:
                return t
    return None


def peak_tiles(steps, seat, product):
    peak = 0
    for t in range(0, len(steps), 4):
        farm = steps[t][0]["observation"]["farms"][seat]
        c = sum(1 for row in farm["tiles"] for tile in row
                if isinstance(tile, dict) and tile.get("crop") == product)
        if c > peak:
            peak = c
    return peak


def seed_orders(steps, seat, crop):
    total = 0
    for t in range(len(steps)):
        act = steps[t][seat].get("action") or {}
        if not isinstance(act, dict):
            continue
        for o in (act.get("market") or []):
            if isinstance(o, list) and len(o) >= 3 and o[0] == "BUY_SEED" and o[1] == crop:
                total += int(o[2])
    return total


def extract(path, team_key, key_words):
    try:
        replay = json.load(open(path, encoding="utf-8"))
    except Exception:
        return None
    teams = replay["info"]["TeamNames"]
    seat = our_seat(replay) if team_key == "ours" else find_seat(teams, key_words)
    if seat is None:
        return None
    steps = replay["steps"]
    timeline = shop_timeline(steps)

    carrot_peak = peak_tiles(steps, seat, "CARROT")
    fp = first_plant_turn(steps, seat, "CARROT")
    pet_day = first_shop_day(timeline, "PET_CAFE")
    fm_day = first_shop_day(timeline, "FARMERS_MARKET")
    last_day = max(timeline)
    final_shops = timeline[last_day]

    # PET_CAFE count as it was KNOWN at each checkpoint day. The season-final count is
    # only a usable decision rule if the information existed when the decision was made
    # -- otherwise the correlation is post-hoc and unimplementable. Checked explicitly.
    checkpoints = {}
    for cd in (6, 9, 12, 15, 18, 21):
        shops = timeline.get(cd, ())
        checkpoints[f"pet_cafe_count_d{cd}"] = sum(1 for s in shops if s == "PET_CAFE")

    return {
        "team": team_key,
        "episode": os.path.basename(path).split("-")[-1].replace(".json", ""),
        **checkpoints,
        "opponent": str(teams[1 - seat]).encode("ascii", "replace").decode(),
        "carrot_peak": carrot_peak,
        "carrot_on": int(carrot_peak >= 6),
        "carrot_seeds_bought": seed_orders(steps, seat, "CARROT"),
        "first_carrot_plant_turn": fp if fp is not None else -1,
        "first_carrot_plant_day": (fp // TURNS_PER_DAY) if fp is not None else -1,
        "pet_cafe_first_day": pet_day if pet_day is not None else -1,
        "farmers_market_first_day": fm_day if fm_day is not None else -1,
        "pet_cafe_final_count": sum(1 for s in final_shops if s == "PET_CAFE"),
        "farmers_market_final_count": sum(1 for s in final_shops if s == "FARMERS_MARKET"),
        "carrot_sink_first_day": min([d for d in (pet_day, fm_day) if d is not None], default=-1),
        "final_shops": "|".join(final_shops),
    }


def main():
    rows = []

    for tid, (key, rank, score) in TOP5_TEAMS.items():
        files = sorted(glob.glob(os.path.join(TOP5_DIR, f"team_{tid}", "replays_raw", "*.json")))
        words = key.split("_")
        for f in files:
            r = extract(f, key, words)
            if r:
                r["rank"] = rank
                rows.append(r)
        print(f"  {key}: {sum(1 for r in rows if r['team'] == key)} episodes")

    our_files = sorted(glob.glob(os.path.join(OUR_RAW, "*.json")))
    for f in our_files:
        r = extract(f, "ours", [])
        if r:
            r["rank"] = "us"
            rows.append(r)
    print(f"  ours: {sum(1 for r in rows if r['team'] == 'ours')} episodes")

    with open(OUT_CSV, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nwrote {OUT_CSV}  ({len(rows)} rows)\n")

    # ---- hypothesis test ----
    print("=" * 78)
    print("H1: carrot is planted iff a CARROT SINK (PET_CAFE or FARMERS_MARKET) unlocks")
    print("=" * 78)
    for team in list(dict.fromkeys(r["team"] for r in rows)):
        sub = [r for r in rows if r["team"] == team]
        on = [r for r in sub if r["carrot_on"]]
        off = [r for r in sub if not r["carrot_on"]]
        print(f"\n--- {team} (n={len(sub)}) : {len(on)} ON / {len(off)} OFF ---")
        # contingency: carrot ON vs carrot-sink-exists
        tab = Counter()
        for r in sub:
            has_sink = r["carrot_sink_first_day"] >= 0
            tab[(r["carrot_on"], has_sink)] += 1
        print(f"    ON & sink : {tab[(1, True)]:>2}   ON & no-sink : {tab[(1, False)]:>2}")
        print(f"   OFF & sink : {tab[(0, True)]:>2}  OFF & no-sink : {tab[(0, False)]:>2}")
        if on:
            lags = [r["first_carrot_plant_day"] - r["carrot_sink_first_day"]
                    for r in on if r["first_carrot_plant_day"] >= 0 and r["carrot_sink_first_day"] >= 0]
            if lags:
                print(f"    lag (first plant day - sink unlock day): "
                      f"mean={st.mean(lags):+.1f} min={min(lags):+d} max={max(lags):+d} n={len(lags)}")
            pk = [r["carrot_peak"] for r in on]
            print(f"    ON carrot peak: mean={st.mean(pk):.1f} min={min(pk)} max={max(pk)}")


if __name__ == "__main__":
    main()
