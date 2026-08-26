#!/usr/bin/env python3
"""Per-product sell-timing trace for both seats: who sells when, and at what price.

Built for the one hypothesis the feature table points at -- our production is identical
in wins and losses, so the outcome is decided by realized price, and realized price on a
shared market is decided by sell *timing* relative to the opponent. This script is the
only way to see that: it needs the per-turn order stream, which the aggregate table
deliberately does not carry.

Emits `sell_timing.csv`: one row per (episode, seat, product) with the day-weighted
centre of that seat's selling, the price it actually realized, and the opponent's own
centre for the same product -- so "sold second into a crash" becomes a number.
"""
import csv
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
RAW = os.path.join(REPO, "replays", "submission-55727292", "replays_raw")
OUT = os.path.join(HERE, "sell_timing.csv")

OUR_NAME_FRAGMENT = "ali eren"
TURNS_PER_DAY = 24
TRACKED = ("MILK", "STRAWBERRY", "WOOL", "MELON", "WHEAT", "CARROT", "EGG")


def seat_sales(steps, seat, product):
    """(units, revenue-weighted price sum, day-weighted units) for one seat/product.

    Units come from the submitted SELL orders; the price used is the market price in
    force on the turn the order was submitted, which is what the engine charges against.
    Orders the engine rejected are indistinguishable here, so this is an upper bound on
    volume -- stated rather than silently assumed.
    """
    units = 0
    price_units = 0.0
    day_units = 0.0
    first_day = None
    last_day = None
    for turn, step in enumerate(steps):
        action = step[seat].get("action") or {}
        price = step[0]["observation"]["market"]["prices"].get(product)
        if price is None:
            continue
        for order in (action.get("market") or []):
            if (not isinstance(order, list) or len(order) < 3
                    or order[0] != "SELL" or str(order[1]) != product):
                continue
            try:
                n = int(order[2])
            except (TypeError, ValueError):
                continue
            if n <= 0:
                continue
            day = turn // TURNS_PER_DAY
            units += n
            price_units += price * n
            day_units += day * n
            first_day = day if first_day is None else min(first_day, day)
            last_day = day if last_day is None else max(last_day, day)
    return units, price_units, day_units, first_day, last_day


def main():
    files = sorted(glob.glob(os.path.join(RAW, "*.json")))
    rows = []
    for n, path in enumerate(files, 1):
        episode_id = os.path.basename(path).split("-")[1]
        with open(path, encoding="utf-8") as fh:
            replay = json.load(fh)
        steps = replay["steps"]
        teams = replay.get("info", {}).get("TeamNames") or []
        rewards = replay.get("rewards") or []
        hits = [i for i, t in enumerate(teams)
                if OUR_NAME_FRAGMENT in str(t).lower()]
        mirror = len(hits) == 2
        our_seat = hits[0] if hits else None

        for product in TRACKED:
            per_seat = {s: seat_sales(steps, s, product) for s in (0, 1)}
            prices = [s[0]["observation"]["market"]["prices"].get(product)
                      for s in steps]
            prices = [p for p in prices if p is not None]
            for seat in (0, 1):
                units, price_units, day_units, first_day, last_day = per_seat[seat]
                o_units, o_price_units, o_day_units, _, _ = per_seat[1 - seat]
                mean_price = price_units / units if units else None
                centre = day_units / units if units else None
                o_centre = o_day_units / o_units if o_units else None
                final_money = rewards[seat] if seat < len(rewards) else None
                opp_money = rewards[1 - seat] if len(rewards) == 2 else None
                result = ""
                if final_money is not None and opp_money is not None:
                    result = ("win" if final_money > opp_money
                              else "loss" if final_money < opp_money else "tie")
                rows.append({
                    "episode_id": episode_id,
                    "seat": seat,
                    "is_ours": int(mirror or seat == our_seat),
                    "mirror": int(mirror),
                    "product": product,
                    "result": result,
                    "units_sold": units,
                    "mean_sell_price": round(mean_price, 2) if mean_price else None,
                    "sell_centre_day": round(centre, 2) if centre is not None else None,
                    "first_sell_day": first_day,
                    "last_sell_day": last_day,
                    "opp_units_sold": o_units,
                    "opp_sell_centre_day": (round(o_centre, 2)
                                            if o_centre is not None else None),
                    "centre_lead_days": (round(o_centre - centre, 2)
                                         if centre is not None
                                         and o_centre is not None else None),
                    "combined_units": units + o_units,
                    "price_start": prices[0] if prices else None,
                    "price_min": min(prices) if prices else None,
                    "price_end": prices[-1] if prices else None,
                })
        del replay
        if n % 10 == 0:
            print(f"  parsed {n}/{len(files)}")

    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"sell_timing.csv: {len(rows)} rows")


if __name__ == "__main__":
    main()
