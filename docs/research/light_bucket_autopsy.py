#!/usr/bin/env python3
"""Where does the margin go in the melon-LIGHT bucket?

That bucket is our one big consistency hole: 5W-8L, 38.5%, against 74.4% in the
melon-heavy bucket. Route selection cannot fix it -- nine early-signal rules were tested
on n=65 and every one of them LOSES games, because the light bucket cannot be identified
early enough or precisely enough to switch into (`docs/research/early_signals.csv`).

But the losses are close: seven of eight are inside $6,263 and four inside $2,514. A
bucket we lose by a few thousand is a different problem from a bucket we are outclassed
in, and it is worth knowing which.

This walks the replays and compares, per episode, what each side actually banked and
where -- product by product, plus the health counters and the market prices both sides
sold into. Same disk discipline as `early_signal_probe.py`: download, reduce, delete.

Revenue attribution is the money-reconciliation method validated in
`docs/replay-analyze-55784274/revenue_decomp.py`: a seat's money moves only through the
market queue, so `money[t+1] - money[t] + spend` is exact per step. Per-product split is
apportioned across multi-product steps, so `single_share` is reported with it.
"""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KAGGLE = os.path.join(REPO, ".venv", "Scripts", "kaggle.exe")
WORK = os.path.join(REPO, "replays", "_light_autopsy")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "light_bucket.csv")
OUR = "ali eren"
PRODUCTS = ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY",
            "MILK", "WOOL", "EGG", "FERTILIZER")
LAND_COST = {1: 1000, 2: 2000, 3: 4000}


def _fib_hire(n):
    a, b = 1, 1
    for _ in range(max(0, n - 1)):
        a, b = b, a + b
    return a


def seat_revenue(steps, seat):
    """-> (revenue by product, total, single-product share) for one seat."""
    revenue = Counter()
    single = total = 0.0
    for t in range(len(steps) - 1):
        obs = steps[t][0]["observation"]
        nxt = steps[t + 1][0]["observation"]
        prices = obs["market"]["prices"]
        delta = nxt["farms"][seat]["money"] - obs["farms"][seat]["money"]
        action = steps[t][seat].get("action") or {}
        orders = [o for o in (action.get("market") or []) if isinstance(o, list) and o]
        spend = 0.0
        sells = []
        hires_before = obs["farms"][seat].get("hires_today", 0)
        seen = 0
        for order in orders:
            op = order[0]
            if op == "SELL" and len(order) >= 3:
                price = prices.get(str(order[1]))
                if price is not None:
                    try:
                        sells.append((str(order[1]), int(order[2]), float(price)))
                    except (TypeError, ValueError):
                        pass
            elif op == "HIRE":
                seen += 1
                spend += _fib_hire(hires_before + seen)
            elif op == "BUY_LAND":
                quads = len(obs["farms"][seat].get("unlocked_quadrants") or [])
                spend += LAND_COST.get(quads, 4000)
            elif op in ("BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL") and len(order) >= 2:
                qty = 1
                if len(order) >= 3:
                    try:
                        qty = int(order[2])
                    except (TypeError, ValueError):
                        qty = 1
                price = prices.get(str(order[1]))
                if price is not None:
                    spend += qty * float(price)
        if not sells:
            continue
        step_revenue = delta + spend
        if step_revenue <= 0:
            continue
        weights = [(item, qty * price) for item, qty, price in sells]
        total_w = sum(w for _, w in weights)
        if total_w <= 0:
            continue
        for item, w in weights:
            revenue[item] += step_revenue * (w / total_w)
        total += step_revenue
        if len({i for i, _, _ in sells}) == 1:
            single += step_revenue
    return revenue, total, (single / total if total else 0.0)


def analyse(path):
    with open(path, encoding="utf-8") as fh:
        replay = json.load(fh)
    steps = replay["steps"]
    teams = replay.get("info", {}).get("TeamNames") or []
    rewards = replay.get("rewards") or []
    hits = [i for i, n in enumerate(teams) if OUR in str(n).lower()]
    if len(hits) != 1:
        return None
    us, them = hits[0], 1 - hits[0]

    our_rev, our_total, our_single = seat_revenue(steps, us)
    their_rev, their_total, _ = seat_revenue(steps, them)

    def plantings(seat):
        counter = Counter()
        for step in steps:
            action = step[seat].get("action") or {}
            for unit in [action.get("farmer")] + list(action.get("hands") or []):
                if isinstance(unit, list) and len(unit) > 1 and unit[0] == "PLANT":
                    counter[unit[1]] += 1
        return counter

    def weeds(seat):
        farm = steps[-1][0]["observation"]["farms"][seat]
        return sum(1 for row in farm["tiles"] for t in row
                   if isinstance(t, dict) and t.get("kind") == "WEED")

    ours_p, theirs_p = plantings(us), plantings(them)
    row = {
        "episode_id": os.path.basename(path).split("-")[1],
        "opponent": str(teams[them]).encode("ascii", "replace").decode("ascii"),
        "margin": round(float(rewards[us] or 0) - float(rewards[them] or 0)),
        "our_bank": round(float(rewards[us] or 0)),
        "their_bank": round(float(rewards[them] or 0)),
        "our_rev_total": round(our_total),
        "their_rev_total": round(their_total),
        "single_share": round(our_single, 3),
        "our_weeds": weeds(us), "their_weeds": weeds(them),
    }
    for product in PRODUCTS:
        row[f"our_{product.lower()}"] = round(our_rev.get(product, 0))
        row[f"their_{product.lower()}"] = round(their_rev.get(product, 0))
    for crop in ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY"):
        row[f"ourplant_{crop.lower()}"] = ours_p.get(crop, 0)
        row[f"theirplant_{crop.lower()}"] = theirs_p.get(crop, 0)
    return row


def main():
    ids = [line.strip() for line in sys.stdin if line.strip().isdigit()]
    os.makedirs(WORK, exist_ok=True)
    rows = []
    for n, episode in enumerate(ids, 1):
        path = os.path.join(WORK, f"episode-{episode}-replay.json")
        if not os.path.exists(path) or os.path.getsize(path) < 1000:
            subprocess.run([KAGGLE, "competitions", "replay", episode, "-q", "-p", WORK],
                           capture_output=True)
        try:
            row = analyse(path)
        except Exception as exc:
            print(f"  {episode}: {type(exc).__name__}")
            row = None
        finally:
            if os.path.exists(path):
                os.remove(path)
        if row:
            rows.append(row)
            print(f"  [{n}/{len(ids)}] {episode} margin {row['margin']:>+9,d}", flush=True)
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nwrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
