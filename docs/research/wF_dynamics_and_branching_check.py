#!/usr/bin/env python3
"""W-F: does the field vary sell/liquidation timing and herd (animal) size per game,
and does any top-5 team run a finer-grained seed/opponent-based strategy switch than
our own single binary HIGH/LOW day-7 latch?

Follow-up to W-E (docs/analyzes/static-vs-adaptive-field-allocation-2026-08-25.md),
which found CARROT tile count is a bimodal, opponent-conditioned on/off decision for
4 of 5 top teams while MELON/STRAWBERRY are close to static. The user asked whether the
same kind of adaptivity shows up in (a) animal herd size / buy timing, (b) sell /
liquidation timing, and (c) whether the field uses something more granular than a
binary branch latch to pick between strategies per game -- since if so, that is where
the real value is (a static route can never capture live adaptation, however well its
constants are tuned).

Three checks, same replay set as W-E (71 true top-5 replays + our own 86):

  A) Route-family clustering: sha256 the action stream at several turn prefixes
     (day 1, day 4, day 7 -- our own latch point, day 10, day 16, end), count how many
     DISTINCT hash values appear within one team's own games at each prefix. 1 distinct
     value = fully static up to that point. >1 = there is a branch point; check WHEN
     (which prefix is the first to show >1) and whether branch membership correlates
     with the opponent faced.
  B) Animal herd dynamics: peak concurrent COW/SHEEP/GOOSE held per episode (engine
     ground truth: tile["animal"] on PASTURE/COOP tiles, `kaggriculture.py` line ~215),
     cv within team, opponent breakdown, bimodality check the same way W-E did for
     carrot.
  C) Sell/liquidation timing: for each major product, the fraction of that episode's
     total sold units executed in the last quarter of the season (days 23-29) vs the
     first quarter (days 0-6), per episode -- cv within team tells us whether *when*
     they liquidate is itself reactive.
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import statistics as st
from collections import Counter, defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUR_RAW = os.path.join(REPO, "replays", "submission-55727292", "replays_raw")
TOP5_DIR = os.path.join(REPO, "docs", "web-search", "top5_replays")
OUR_NAME = "ali eren"
TURNS_PER_DAY = 24
ANIMALS = ("COW", "SHEEP", "GOOSE")
SELL_PRODUCTS = ("WHEAT", "MELON", "STRAWBERRY", "CARROT", "WOOL", "MILK", "EGG", "TOMATO")
PREFIXES = (24, 96, 168, 240, 384, 719)  # day 1, 4, 7(our latch), 10, 16, end

TOP5_TEAMS = {
    "16644287": "Ryo Hasegawa (#1, 3089.3)",
    "16714457": "Crop Dusta (#2, 3031.1)",
    "16734551": "junseok lee (#3, 2966.3)",
    "16705390": "Subramanya N (#4, 2965.2)",
    "16711376": "Arman Tuganbaev (#5, 2911.8)",
}


def find_seat(teams, label_or_frag):
    frag_words = label_or_frag.split(" (")[0].lower().split()
    cand = [i for i, n in enumerate(teams)
            if any(w in str(n).lower() for w in frag_words if len(w) > 2)]
    return cand[0] if len(cand) == 1 else None


def our_seat(replay):
    teams = replay["info"]["TeamNames"]
    hits = [i for i, n in enumerate(teams) if OUR_NAME in str(n).lower()]
    return hits[0] if len(hits) == 1 else None


def opp_name(teams, own_seat):
    return teams[1 - own_seat]


# ---------- A) route clustering ----------

def stream_hashes(steps, seat):
    digest = hashlib.sha256()
    out = {}
    for turn, step in enumerate(steps):
        if not turn:
            continue
        action = step[seat].get("action") or {}
        digest.update(json.dumps(action, sort_keys=True, separators=(",", ":")).encode())
        digest.update(b"\0")
        if turn in PREFIXES:
            out[turn] = digest.hexdigest()[:16]
        if turn > max(PREFIXES):
            break
    return out


# ---------- B) animal herd dynamics ----------

def peak_animal_counts(steps, seat):
    peaks = defaultdict(int)
    for t in range(0, len(steps), 4):
        farm = steps[t][0]["observation"]["farms"][seat]
        counts = defaultdict(int)
        for row in farm["tiles"]:
            for tile in row:
                if isinstance(tile, dict) and tile.get("animal") in ANIMALS:
                    counts[tile["animal"]] += 1
        for a, c in counts.items():
            if c > peaks[a]:
                peaks[a] = c
    return dict(peaks)


def buy_animal_orders(steps, seat):
    n = 0
    for t in range(len(steps)):
        act = steps[t][seat].get("action") or {}
        for o in (act.get("market") or []):
            if isinstance(o, list) and len(o) >= 1 and o[0] == "BUY_ANIMAL":
                n += 1
    return n


# ---------- C) sell / liquidation timing ----------

def sell_quarter_fractions(steps, seat):
    """For each product: (units sold in days 0-6, days 23-29, total)."""
    early = Counter()
    late = Counter()
    total = Counter()
    for t in range(len(steps)):
        day = t // TURNS_PER_DAY
        act = steps[t][seat].get("action") or {}
        for o in (act.get("market") or []):
            if isinstance(o, list) and len(o) >= 3 and o[0] == "SELL" and o[1] in SELL_PRODUCTS:
                try:
                    u = int(o[2])
                except (TypeError, ValueError):
                    continue
                if u <= 0:
                    continue
                total[o[1]] += u
                if day <= 6:
                    early[o[1]] += u
                if day >= 23:
                    late[o[1]] += u
    return early, late, total


def load_replays(files, label):
    out = []
    for f in files:
        try:
            r = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        teams = r["info"]["TeamNames"]
        seat = find_seat(teams, label) if label != "__ours__" else our_seat(r)
        if seat is None:
            continue
        out.append((r, seat, opp_name(teams, seat)))
    return out


def analyze_group(label, entries):
    print(f"\n{'=' * 78}\n{label}  (n={len(entries)} episodes)\n{'=' * 78}")

    # --- A: route clustering ---
    hash_by_prefix = defaultdict(list)  # prefix -> [(hash, opp), ...]
    for r, seat, opp in entries:
        hs = stream_hashes(r["steps"], seat)
        for p in PREFIXES:
            if p in hs:
                hash_by_prefix[p].append((hs[p], opp))
    print("  -- route-family clustering (distinct action-stream hashes) --")
    for p in PREFIXES:
        vals = hash_by_prefix[p]
        if not vals:
            continue
        distinct = Counter(h for h, _ in vals)
        day = p // TURNS_PER_DAY
        print(f"  turn {p:4d} (day {day:2d}): {len(distinct)} distinct families "
              f"across {len(vals)} episodes  -- sizes: {sorted(distinct.values(), reverse=True)}")
        if 1 < len(distinct) <= 6:
            by_fam_opp = defaultdict(list)
            for h, opp in vals:
                by_fam_opp[h].append(opp)
            for h, opps in sorted(by_fam_opp.items(), key=lambda kv: -len(kv[1])):
                opp_counts = Counter(opps)
                print(f"      family {h}: n={len(opps)}  opponents={dict(opp_counts)}")

    # --- B: animal herd dynamics ---
    print("  -- animal herd peak concurrent count (bimodality / opponent check) --")
    per_animal = defaultdict(list)
    buy_orders = []
    for r, seat, opp in entries:
        peaks = peak_animal_counts(r["steps"], seat)
        for a in ANIMALS:
            per_animal[a].append((peaks.get(a, 0), opp))
        buy_orders.append(buy_animal_orders(r["steps"], seat))
    for a in ANIMALS:
        vals = [v for v, _ in per_animal[a]]
        if not vals or all(v == 0 for v in vals):
            print(f"    {a:8s}: all zero")
            continue
        mean = st.mean(vals)
        sd = st.pstdev(vals) if len(vals) > 1 else 0.0
        cv = (sd / mean) if mean else 0.0
        print(f"    {a:8s}: mean={mean:5.1f} sd={sd:4.1f} cv={cv:4.2f} "
              f"min={min(vals)} max={max(vals)} vals={vals}")
    if buy_orders:
        print(f"    BUY_ANIMAL orders/ep: mean={st.mean(buy_orders):.1f} "
              f"sd={(st.pstdev(buy_orders) if len(buy_orders) > 1 else 0):.1f} "
              f"vals={buy_orders}")

    # --- C: sell/liquidation timing ---
    print("  -- sell timing: late-season share of units sold (days 23-29 / total) --")
    for prod in SELL_PRODUCTS:
        fracs = []
        for r, seat, opp in entries:
            early, late, total = sell_quarter_fractions(r["steps"], seat)
            if total[prod] > 0:
                fracs.append(late[prod] / total[prod])
        if len(fracs) < 3:
            continue
        mean = st.mean(fracs)
        sd = st.pstdev(fracs) if len(fracs) > 1 else 0.0
        print(f"    {prod:10s}: n={len(fracs):2d}  late-share mean={mean:.2f} sd={sd:.2f} "
              f"min={min(fracs):.2f} max={max(fracs):.2f}")


def main():
    print("W-F -- animal/sell-timing dynamics + route-branch-count check")

    our_files = sorted(glob.glob(os.path.join(OUR_RAW, "*.json")))
    our_entries = load_replays(our_files, "__ours__")
    analyze_group("OUR OWN AGENT (known-static baseline, 1 binary day-7 latch)", our_entries)

    for tid, label in TOP5_TEAMS.items():
        files = sorted(glob.glob(os.path.join(TOP5_DIR, f"team_{tid}", "replays_raw", "*.json")))
        entries = load_replays(files, label)
        analyze_group(label, entries)


if __name__ == "__main__":
    main()
