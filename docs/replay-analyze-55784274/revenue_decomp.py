#!/usr/bin/env python3
"""Exact per-product realized sell revenue for both seats, from raw replays.

Method: money reconciliation, not shed simulation.

A seat's money changes ONLY through the market queue, so for every step
    money[t+1] - money[t] = sell_revenue - buy_cost - hire_cost - land_cost
and every term on the right except `sell_revenue` is directly readable from the
action's own market orders. That makes per-step sell revenue exact without having to
know how much of each order the engine actually executed.

Two earlier attempts at this are recorded here because both produced wrong numbers:

  1. Counting ORDER quantities. The engine silently clamps a SELL to what is available,
     so order quantities overstate volume -- the same error that mis-sized the P-3
     floor-guard opportunity (CLAUDE.md rule 9).
  2. Clamping orders against the observed shed. The shed reads EMPTY for goods harvested
     this turn: unit actions resolve before the market queue, so a HARVEST -> DROP -> SELL
     chain inside one turn sells stock that is not in the shed at observation time. This
     under-counted milk by 92% (280 ordered -> 22 "executed") before it was caught by the
     rule 6 sanity check.

Within a step, revenue is attributed across that step's SELL orders in proportion to
`quantity x price`. `single_product_share` reports the fraction of revenue that came
from steps selling exactly one product, where the attribution is exact rather than
apportioned -- read the per-product split with that number in view.
"""
import csv
import glob
import json
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
RAW = os.path.join(REPO, "replays", "submission-55784274", "replays_raw")
OUT = os.path.join(HERE, "revenue_by_product.csv")

OUR_NAME_FRAGMENT = "ali eren"
PRODUCTS = ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY",
            "MILK", "WOOL", "EGG", "FERTILIZER")
E279_DECISION_STEP = 168
LAND_COST_BY_UNLOCKED = {1: 1000, 2: 2000, 3: 4000}


def selected_expert(steps):
    """Replay the agent's own expert-selection rule against the recorded town state."""
    idx = min(E279_DECISION_STEP, len(steps) - 1)
    town = steps[idx][0]["observation"].get("town") or {}
    shops = tuple(str(v) for v in (town.get("unlocked_shops") or []))
    dominated = (len(shops) >= 2 and shops[0] == "ICE_CREAM_SHOP"
                 and shops[1] == "YARN_STORE")
    return "high" if "YARN_STORE" in shops and not dominated else "low"


def _fib_hire_cost(n):
    """Cost of the n-th hand hired today: 1, 1, 2, 3, 5, 8, 13, 21, ..."""
    a, b = 1, 1
    for _ in range(max(0, n - 1)):
        a, b = b, a + b
    return a


def _step_spend(obs, seat, orders, prices):
    """Total non-sell money the seat commits this step, and its SELL orders."""
    spend = 0.0
    sells = []
    hires_before = obs["farms"][seat].get("hires_today", 0)
    hire_seen = 0
    for order in orders:
        op = order[0]
        if op == "SELL" and len(order) >= 3:
            try:
                qty = int(order[2])
            except (TypeError, ValueError):
                continue
            price = prices.get(str(order[1]))
            if price is not None:
                sells.append((str(order[1]), qty, float(price)))
        elif op == "HIRE":
            hire_seen += 1
            spend += _fib_hire_cost(hires_before + hire_seen)
        elif op == "BUY_LAND":
            quads = len(obs["farms"][seat].get("unlocked_quadrants") or [])
            spend += LAND_COST_BY_UNLOCKED.get(quads, 4000)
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
    return spend, sells


def decompose(episode_id, replay):
    """Return one row per seat: realized revenue and implied units, per product."""
    steps = replay["steps"]
    teams = replay.get("info", {}).get("TeamNames") or []
    rewards = replay.get("rewards") or []
    hits = [i for i, n in enumerate(teams) if OUR_NAME_FRAGMENT in str(n).lower()]
    mirror = len(hits) == 2
    our_seat = hits[0] if hits else None
    expert = selected_expert(steps)

    rows = []
    for seat in (0, 1):
        revenue = Counter()
        units = Counter()
        rev_single = 0.0
        rev_all = 0.0
        unreconciled = 0.0

        for t in range(len(steps) - 1):
            obs = steps[t][0]["observation"]
            nxt = steps[t + 1][0]["observation"]
            prices = obs["market"]["prices"]
            delta = nxt["farms"][seat]["money"] - obs["farms"][seat]["money"]

            action = steps[t][seat].get("action") or {}
            orders = [o for o in (action.get("market") or [])
                      if isinstance(o, list) and o]
            spend, sells = _step_spend(obs, seat, orders, prices)
            if not sells:
                continue

            step_revenue = delta + spend
            if step_revenue <= 0:
                # Spend estimate swamped the sale (buy markups are not modelled here).
                unreconciled += abs(step_revenue)
                continue

            price_of = {item: price for item, _, price in sells}
            weights = [(item, qty * price) for item, qty, price in sells]
            total_w = sum(w for _, w in weights)
            if total_w <= 0:
                continue
            for item, w in weights:
                share = step_revenue * (w / total_w)
                revenue[item] += share
                price = price_of[item]
                if price:
                    units[item] += share / price
            rev_all += step_revenue
            if len({item for item, _, _ in sells}) == 1:
                rev_single += step_revenue

        final_money = rewards[seat] if seat < len(rewards) else None
        opp_money = rewards[1 - seat] if len(rewards) == 2 else None
        result = ""
        if final_money is not None and opp_money is not None:
            result = ("win" if final_money > opp_money
                      else "loss" if final_money < opp_money else "tie")
        row = {
            "episode_id": episode_id,
            "seat": seat,
            "is_ours": int(mirror or seat == our_seat),
            "mirror": int(mirror),
            "opponent": teams[1 - seat] if len(teams) == 2 else "",
            "expert": expert,
            "result": result,
            "final_money": final_money,
            "margin": (final_money - opp_money
                       if final_money is not None and opp_money is not None else None),
            "revenue_total": round(sum(revenue.values())),
            "single_product_share": round(rev_single / rev_all, 4) if rev_all else "",
            "unreconciled": round(unreconciled),
        }
        for product in PRODUCTS:
            key = product.lower()
            row[f"rev_{key}"] = round(revenue.get(product, 0))
            row[f"units_{key}"] = round(units.get(product, 0), 1)
            row[f"avgprice_{key}"] = (round(revenue[product] / units[product], 2)
                                      if units.get(product) else "")
        rows.append(row)
    return rows


def main():
    files = sorted(glob.glob(os.path.join(RAW, "*.json")))
    out_rows = []
    for n, path in enumerate(files, 1):
        episode_id = os.path.basename(path).split("-")[1]
        with open(path, encoding="utf-8") as fh:
            replay = json.load(fh)
        out_rows.extend(decompose(episode_id, replay))
        del replay
        if n % 10 == 0:
            print(f"  parsed {n}/{len(files)}")
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(out_rows[0].keys()))
        writer.writeheader()
        writer.writerows(out_rows)
    print(f"revenue_by_product.csv: {len(out_rows)} rows")


if __name__ == "__main__":
    main()
