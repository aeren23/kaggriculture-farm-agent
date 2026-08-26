#!/usr/bin/env python3
"""W-B.0: the mandatory land-use economics gate for step8-close-the-field-gap.md.

Answers: is a melon tile's full season (melon, day 0-10, then replanted WHEAT for the
remaining ~20 days) worth more or less than a strawberry tile, or a carrot tile, over
the same season? This gates W-B.1 (the melon->strawberry/carrot field-plan surgery) --
if melon+wheat already wins, W-B.1 is closed before a line of surgery code is written.

Method: a single generic tile-lifecycle tracker walks every (x, y) position turn by
turn and emits (product, start_day, end_day, units_harvested) segments, using the
exact harvest semantics already established and verified this session:
  - ongoing crop (ROMATO/STRAWBERRY): same position, same product, yield_units drops
    to exactly 0 while the tile persists -> harvest of the prior yield_units; segment
    continues (still occupied by the same crop, now regrowing).
  - one-time crop (WHEAT/CARROT/MELON): position becomes literally None -> harvest of
    the last known yield_units; segment ENDS (tile now empty).
  - WEED transition: death, not a harvest; segment ends crediting nothing for that
    tile's final growth cycle (it was lost, not sold).
  - a different product appears at the same position: previous segment force-closed,
    new segment starts.

Revenue attribution: shed is pooled, so a specific harvest can't be traced to a
specific later SELL order. Uses the same method as
`docs/plans/step5-w3-melon-block-analysis.md`'s original melon/tomato/wheat table:
units harvested x that episode's own season-mean REALIZED sell price for the product
(volume-weighted, from real SELL orders in the same replay).

Our own melon-chain tiles (melon -> WHEAT) are measured from OUR replays (we run this
land use for real). Strawberry and carrot are measured from the TRUE TOP-5's own real
replays (pulled 2026-08-25) rather than modeled, since we don't run them ourselves.
"""
from __future__ import annotations

import glob
import json
import os
import statistics as st
from collections import Counter, defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUR_RAW = os.path.join(REPO, "replays", "submission-55727292", "replays_raw")
TOP5_DIR = os.path.join(REPO, "docs", "web-search", "top5_replays")
OUR_NAME = "ali eren"
TURNS_PER_DAY = 24


def our_seat(replay):
    teams = replay["info"]["TeamNames"]
    hits = [i for i, n in enumerate(teams) if OUR_NAME in str(n).lower()]
    if len(hits) != 1:
        return None
    return hits[0]


def opp_seat_in_topteam_file(replay):
    """The top-5 team's own seat in a replay it played (i.e. NOT us, if we're in it;
    otherwise seat 0 by convention -- these are the team's own submission replays, so
    at most one seat is ever "us" and it's almost never present at all)."""
    teams = replay["info"]["TeamNames"]
    for i, n in enumerate(teams):
        if OUR_NAME not in str(n).lower():
            return i
    return 0


def tile_product(tile):
    if not isinstance(tile, dict):
        return None
    return tile.get("crop")


def season_mean_price(steps, seat, product):
    total_units, total_rev = 0, 0.0
    for t in range(len(steps)):
        act = steps[t][seat].get("action") or {}
        if not isinstance(act, dict):
            continue
        prices = (steps[max(0, t - 1)][0]["observation"].get("market") or {}).get("prices") or {}
        for o in (act.get("market") or []):
            if isinstance(o, list) and len(o) >= 3 and o[0] == "SELL" and o[1] == product:
                try:
                    u = int(o[2])
                except (TypeError, ValueError):
                    continue
                if u <= 0:
                    continue
                total_units += u
                total_rev += u * float(prices.get(product) or 0)
    return (total_rev / total_units) if total_units else None


def tile_lifecycle_segments_with_pos(steps, seat):
    """Walk every (x, y) tile through the whole episode and emit
    (position, product, start_day, end_day, units_harvested) for each occupancy,
    using the harvest semantics documented at the top of this file."""
    n = len(steps)
    state = {}
    segments = []

    def close(pos, end_day, credit=True):
        rec = state.pop(pos, None)
        if rec is None:
            return
        if credit and rec["units"] > 0:
            segments.append((pos, rec["product"], rec["start_day"],
                              max(rec["start_day"] + 1, end_day), rec["units"]))

    for t in range(n):
        day = t // TURNS_PER_DAY
        farm = steps[t][0]["observation"]["farms"][seat]
        for y, row in enumerate(farm["tiles"]):
            for x, tile in enumerate(row):
                pos = (x, y)
                prod = tile_product(tile)
                is_weed = isinstance(tile, dict) and tile.get("kind") == "WEED"
                if prod is not None:
                    yu = int(tile.get("yield_units", 0) or 0)
                    rec = state.get(pos)
                    if rec is None or rec["product"] != prod:
                        close(pos, day, credit=True)
                        state[pos] = {"product": prod, "start_day": day, "units": 0, "yield": yu}
                    else:
                        if yu < rec["yield"]:
                            rec["units"] += rec["yield"]
                        rec["yield"] = yu
                elif pos in state:
                    rec = state[pos]
                    if is_weed:
                        close(pos, day, credit=(rec["units"] > 0))
                    else:
                        rec["units"] += rec["yield"]
                        close(pos, day, credit=True)
    for pos in list(state):
        rec = state[pos]
        rec["units"] += rec["yield"]
        close(pos, n // TURNS_PER_DAY, credit=True)
    return segments


def merge_same_product_chain(segments, product, max_replant_gap=6):
    """Chain consecutive same-`product`, same-position segments (a one-time crop
    replanted repeatedly, e.g. WHEAT or CARROT) into one land-use instance spanning
    first-start to last-end -- INCLUDING the gap days between cycles, since idle
    replant-wait time is a real cost of dedicating that tile to this crop, not a free
    pass. Segments of other products at the same position break the chain."""
    by_pos = defaultdict(list)
    for pos, prod, s, e, u in segments:
        if prod == product:
            by_pos[pos].append((s, e, u))
    chains = []
    for pos, segs in by_pos.items():
        segs.sort()
        i = 0
        while i < len(segs):
            s0, e0, u0 = segs[i]
            total_units = u0
            last_end = e0
            j = i + 1
            while j < len(segs) and segs[j][0] - last_end <= max_replant_gap:
                s, e, u = segs[j]
                total_units += u
                last_end = e
                j += 1
            chains.append((last_end - s0, {product: total_units}))
            i = j
    return chains


def merge_melon_wheat(segments, max_replant_gap=6):
    """Group by position. Each MELON segment starts a chain; WHEAT is a ONE-TIME crop
    (`ongoing: False`), so the trace replants it repeatedly at the same tile after
    every harvest -- chain through ALL consecutive WHEAT segments at that position
    (not just the first), as long as the gap between them stays within
    `max_replant_gap` days (observed gaps in practice: 1-5 days, hand-scheduling
    slack, not abandonment). Stops at the first non-WHEAT segment or a gap too large."""
    by_pos = defaultdict(list)
    for pos, prod, s, e, u in segments:
        by_pos[pos].append((s, e, prod, u))
    chains = []
    for pos, segs in by_pos.items():
        segs.sort()
        i = 0
        while i < len(segs):
            s, e, prod, u = segs[i]
            if prod == "MELON":
                total_days = e - s
                units = {"MELON": u}
                j = i + 1
                last_end = e
                while (j < len(segs) and segs[j][2] == "WHEAT"
                       and segs[j][0] - last_end <= max_replant_gap):
                    ws, we, _, wu = segs[j]
                    total_days = we - s
                    units["WHEAT"] = units.get("WHEAT", 0) + wu
                    last_end = we
                    j += 1
                chains.append((total_days, units))
                i = max(j, i + 1)
            else:
                i += 1
    return chains


def report_land_use(label, day_unit_pairs, price_lookup):
    """day_unit_pairs: list of (tile_days, {product: units}). price_lookup: dict of
    product -> list of season-mean prices (one per episode) to average."""
    if not day_unit_pairs:
        print(f"  {label:<28} n=0 (no data)")
        return None
    tile_days = sum(d for d, _ in day_unit_pairs)
    n = len(day_unit_pairs)
    revenue = 0.0
    per_product_units = Counter()
    for days, units in day_unit_pairs:
        for prod, u in units.items():
            per_product_units[prod] += u
            px_list = price_lookup.get(prod) or []
            px = st.mean(px_list) if px_list else 0.0
            revenue += u * px
    dollars_per_tile_day = revenue / tile_days if tile_days else 0.0
    print(f"  {label:<28} n={n:>4}  tile-days={tile_days:>6}  "
          f"units={dict(per_product_units)}  revenue=${revenue:>10,.0f}  "
          f"=> ${dollars_per_tile_day:>7.2f}/tile-day")
    return dollars_per_tile_day


def main():
    print("=" * 78)
    print("W-B.0 -- land-use economics gate")
    print("=" * 78)

    # --- (a) MELON + wheat second life, from OUR OWN replays ---
    our_files = sorted(glob.glob(os.path.join(OUR_RAW, "*.json")))[:20]
    melon_chains_all = []
    our_prices = defaultdict(list)
    used = 0
    for f in our_files:
        d = json.load(open(f, encoding="utf-8"))
        seat = our_seat(d)
        if seat is None:
            continue
        steps = d["steps"]
        segs = tile_lifecycle_segments_with_pos(steps, seat)
        chains = merge_melon_wheat(segs)
        melon_chains_all.extend(chains)
        for prod in ("MELON", "WHEAT", "STRAWBERRY", "CARROT"):
            px = season_mean_price(steps, seat, prod)
            if px:
                our_prices[prod].append(px)
        used += 1
    print(f"\n[our replays used: {used}]")

    # --- (b) WHEAT alone (control): native wheat tiles only -- exclude any position
    #         whose chain was already claimed by a melon+wheat chain above ---
    melon_wheat_positions = set()
    for f in our_files:
        d = json.load(open(f, encoding="utf-8"))
        seat = our_seat(d)
        if seat is None:
            continue
        segs = tile_lifecycle_segments_with_pos(d["steps"], seat)
        for pos, prod, s, e, u in segs:
            if prod == "MELON":
                melon_wheat_positions.add(pos)
    wheat_alone_all = []
    for f in our_files:
        d = json.load(open(f, encoding="utf-8"))
        seat = our_seat(d)
        if seat is None:
            continue
        steps = d["steps"]
        segs = tile_lifecycle_segments_with_pos(steps, seat)
        wheat_only_segs = [(pos, prod, s, e, u) for pos, prod, s, e, u in segs
                            if prod == "WHEAT" and pos not in melon_wheat_positions]
        wheat_alone_all.extend(merge_same_product_chain(wheat_only_segs, "WHEAT"))

    # --- (c)/(d) STRAWBERRY and CARROT, from the TRUE TOP-5's own real replays.
    #     CARROT is one-time (like WHEAT) so it gets replanted repeatedly at the same
    #     tile -- chain it the same way as the wheat control, gaps included, so it is
    #     not unfairly credited only for its growing days. STRAWBERRY is ongoing and
    #     already comes out as one continuous segment per planting; chaining it too is
    #     harmless (segments are already gapless) and keeps the treatment uniform. ---
    team_dirs = [d for d in os.listdir(TOP5_DIR) if d.startswith("team_")] if os.path.isdir(TOP5_DIR) else []
    straw_all, carrot_all = [], []
    top5_prices = defaultdict(list)
    top5_used = 0
    for td in team_dirs:
        files = glob.glob(os.path.join(TOP5_DIR, td, "replays_raw", "*.json"))
        for f in files:
            d = json.load(open(f, encoding="utf-8"))
            seat = opp_seat_in_topteam_file(d)
            steps = d["steps"]
            segs = tile_lifecycle_segments_with_pos(steps, seat)
            straw_all.extend(merge_same_product_chain(segs, "STRAWBERRY"))
            carrot_all.extend(merge_same_product_chain(segs, "CARROT"))
            for prod in ("STRAWBERRY", "CARROT", "MELON", "WHEAT"):
                px = season_mean_price(steps, seat, prod)
                if px:
                    top5_prices[prod].append(px)
            top5_used += 1
    print(f"[top-5 replays used: {top5_used}]\n")

    print("Realized season-mean $/unit, for reference:")
    for prod in ("MELON", "WHEAT", "STRAWBERRY", "CARROT"):
        ours = our_prices.get(prod) or []
        theirs = top5_prices.get(prod) or []
        print(f"  {prod:<12} ours(n={len(ours)}): "
              f"${st.mean(ours):.1f}" if ours else f"  {prod:<12} ours: n/a", end="")
        print(f"   top5(n={len(theirs)}): ${st.mean(theirs):.1f}" if theirs else "   top5: n/a")

    print("\nLand-use value, $/tile-day (higher is better):")
    prices_for_x = {"MELON": our_prices.get("MELON", []), "WHEAT": our_prices.get("WHEAT", [])}
    prices_for_wheat_alone = {"WHEAT": our_prices.get("WHEAT", [])}
    prices_for_straw = {"STRAWBERRY": top5_prices.get("STRAWBERRY", [])}
    prices_for_carrot = {"CARROT": top5_prices.get("CARROT", [])}

    x = report_land_use("X = MELON + wheat 2nd life (OURS)", melon_chains_all, prices_for_x)
    w = report_land_use("WHEAT alone, no melon (OURS, control)", wheat_alone_all, prices_for_wheat_alone)
    y = report_land_use("Y = STRAWBERRY (TRUE TOP-5)", straw_all, prices_for_straw)
    z = report_land_use("Z = CARROT (TRUE TOP-5)", carrot_all, prices_for_carrot)

    print("\n" + "=" * 78)
    print("VERDICT")
    print("=" * 78)
    vals = {"X (melon+wheat)": x, "wheat-alone control": w, "Y (strawberry)": y, "Z (carrot)": z}
    for k, v in sorted(vals.items(), key=lambda kv: -(kv[1] or -1e9)):
        print(f"  {k:<24} ${v:.2f}/tile-day" if v is not None else f"  {k:<24} n/a")


if __name__ == "__main__":
    main()
