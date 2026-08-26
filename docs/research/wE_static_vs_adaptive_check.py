#!/usr/bin/env python3
"""W-E: is the field's land-allocation "target" (12.6 melon, 12.1 carrot, 31.2
strawberry tiles) a STATIC per-team constant, or does it vary PER GAME depending on
seed/opponent/market conditions -- in which case step8's plan to hardcode a fixed
target into our own static route (W-B.1) is measuring the wrong thing?

This is the user's explicit concern: our whole agent_route/main.py is a *recorded,
static* route (two fixed action tables, one latch at day 7). W-C's top-5 tile counts
were reported as PER-TEAM MEANS. If the underlying per-episode numbers vary a lot, and
that variance correlates with something observable (opponent identity/rating, market
state), then "12.1 carrot tiles" is not a portable constant -- it's the average of a
context-dependent decision, and copying it statically may not capture the same value
(or could be actively wrong in some matchups).

Method: for each top-5 team's own replays (already pulled in W-C, docs/web-search/
top5_replays/), and separately for OUR OWN replays (submission 55727292), compute the
PEAK concurrent tile count per product PER EPISODE (not averaged away), then:
  1. report within-team dispersion (stdev, coefficient of variation, min-max range)
  2. correlate per-episode tile count against the opponent faced that episode
  3. compare that dispersion against OUR OWN dispersion as a "known-static" baseline
     -- our route is a fixed table modulo one binary day-7 latch, so if top-5 varies
     no more than we do, that's evidence FOR "static route", not against it.
"""
from __future__ import annotations

import glob
import json
import os
import statistics as st
from collections import defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUR_RAW = os.path.join(REPO, "replays", "submission-55727292", "replays_raw")
TOP5_DIR = os.path.join(REPO, "docs", "web-search", "top5_replays")
OUR_NAME = "ali eren"
PRODUCTS = ("MELON", "CARROT", "STRAWBERRY", "WHEAT")

TOP5_TEAMS = {
    "16644287": "Ryo Hasegawa (#1, 3089.3)",
    "16714457": "Crop Dusta (#2, 3031.1)",
    "16734551": "junseok lee (#3, 2966.3)",
    "16705390": "Subramanya N (#4, 2965.2)",
    "16711376": "Arman Tuganbaev (#5, 2911.8)",
}


def tile_product(tile):
    if not isinstance(tile, dict):
        return None
    return tile.get("crop")


def peak_tile_counts(steps, seat):
    """Peak concurrent tile count per product across the whole episode."""
    peaks = defaultdict(int)
    for t in range(0, len(steps), 4):  # sample every 4 steps -- peak is stable, this is 4x faster
        farm = steps[t][0]["observation"]["farms"][seat]
        counts = defaultdict(int)
        for row in farm["tiles"]:
            for tile in row:
                prod = tile_product(tile)
                if prod in PRODUCTS:
                    counts[prod] += 1
        for prod, c in counts.items():
            if c > peaks[prod]:
                peaks[prod] = c
    return dict(peaks)


def our_seat(replay):
    teams = replay["info"]["TeamNames"]
    hits = [i for i, n in enumerate(teams) if OUR_NAME in str(n).lower()]
    return hits[0] if len(hits) == 1 else None


def opp_name(replay, own_seat):
    teams = replay["info"]["TeamNames"]
    return teams[1 - own_seat]


def analyze_team(team_id, label, team_seat_is_named=None):
    files = sorted(glob.glob(os.path.join(TOP5_DIR, f"team_{team_id}", "replays_raw", "*.json")))
    per_product = defaultdict(list)  # product -> [(peak, opponent_name), ...]
    used = 0
    for f in files:
        try:
            r = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        teams = r["info"]["TeamNames"]
        # the team-of-interest's own seat: the one whose name matches this team's label
        # (top5_replays are pulled from THIS team's own submission history, so one seat
        # is always them; find it by elimination against the well-known field-bot names
        # is unreliable -- instead assume seat presence via label substring match)
        own_key = label.split(" (")[0].lower()
        cand = [i for i, n in enumerate(teams) if own_key.split()[0] in str(n).lower() or own_key.split()[-1] in str(n).lower()]
        if len(cand) != 1:
            continue
        seat = cand[0]
        steps = r["steps"]
        peaks = peak_tile_counts(steps, seat)
        opp = opp_name(r, seat)
        for prod in PRODUCTS:
            per_product[prod].append((peaks.get(prod, 0), opp))
        used += 1
    return per_product, used


def analyze_ours():
    files = sorted(glob.glob(os.path.join(OUR_RAW, "*.json")))
    per_product = defaultdict(list)
    used = 0
    for f in files:
        try:
            r = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        seat = our_seat(r)
        if seat is None:
            continue
        steps = r["steps"]
        peaks = peak_tile_counts(steps, seat)
        opp = opp_name(r, seat)
        for prod in PRODUCTS:
            per_product[prod].append((peaks.get(prod, 0), opp))
        used += 1
    return per_product, used


def report(label, per_product, used):
    print(f"\n=== {label}  (n={used} episodes) ===")
    for prod in PRODUCTS:
        vals = [v for v, _ in per_product[prod]]
        if not vals or all(v == 0 for v in vals):
            print(f"  {prod:10s}: all zero / no data")
            continue
        mean = st.mean(vals)
        sd = st.pstdev(vals) if len(vals) > 1 else 0.0
        cv = (sd / mean) if mean else 0.0
        print(f"  {prod:10s}: mean={mean:5.1f}  sd={sd:4.1f}  cv={cv:4.2f}  "
              f"min={min(vals):3d}  max={max(vals):3d}  n={len(vals)}")
        # opponent breakdown: group by distinct opponent, show per-opponent mean
        by_opp = defaultdict(list)
        for v, opp in per_product[prod]:
            by_opp[opp].append(v)
        if len(by_opp) > 1:
            lines = []
            for opp, vs in sorted(by_opp.items(), key=lambda kv: -len(kv[1])):
                if len(vs) >= 2:
                    lines.append(f"{opp}: mean={st.mean(vs):.1f} (n={len(vs)})")
            if lines:
                print(f"             by-opponent (n>=2): " + " | ".join(lines[:6]))


def main():
    print("W-E -- static vs adaptive land-allocation check")
    print("=" * 70)
    print("Question: does the field's tile-count 'target' vary per-episode with")
    print("opponent/seed (adaptive), or hold roughly constant (static, like our own")
    print("recorded-route agent)? Peak concurrent tile counts, PER EPISODE, not")
    print("pre-averaged.")

    ours, ours_n = analyze_ours()
    report("OUR OWN AGENT (agent_route, known ~static: 2 fixed tables + 1 day-7 latch)", ours, ours_n)

    for tid, label in TOP5_TEAMS.items():
        pp, n = analyze_team(tid, label)
        report(label, pp, n)


if __name__ == "__main__":
    main()
