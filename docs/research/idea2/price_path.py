#!/usr/bin/env python3
"""Idea 2: project the PRICE path of each premium good, from board state plus town drain.

Idea 1 established that the opponent's remaining production is computable from their visible
board. This turns that into the quantity a liquidation policy actually needs: **where the
price is going**, per product, per day.

Everything in the chain is observable or in the engine:

    inventory(d+1) = inventory(d) + supply_us(d) + supply_them(d) - town_drain(d)
    price(d)       = kg.market_price(product, inventory(d))

* `inventory` and `town.unlocked_shops` are in the observation every turn.
* `supply_*` comes from `supply_forecast.project_by_day` on each visible board.
* `town_drain` is the engine's own rule: every `townShopSellInterval` (4) steps each unlocked
  shop instance consumes its products -- doubled where a shop wants only one -- and every
  `townCenterSellInterval` (24) steps the centre takes one of each.
* the price function is the engine's, never re-implemented here.

**Baseline is persistence**, i.e. "the price stays where it is today". For a price forecast
that is the honest thing to beat; beating the sample mean would not be.

Two approximations are stated rather than hidden: production is credited to the market on
the day it is harvested (the recorded routes sell on harvest -- their shed is empty at every
hour), and shop unlocks are frozen at their day-D set, so the drain is a lower bound.
"""
import glob
import json
import os
import statistics as st
import sys
from collections import defaultdict

from kaggle_environments.envs.kaggriculture import kaggriculture as kg

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "idea1"))
from supply_forecast import TRACKED, project_by_day  # noqa: E402

TURNS_PER_DAY = 24
SEASON_DAYS = 30
SHOP_INTERVAL = 4
CENTRE_INTERVAL = 24


def drain_per_day(unlocked_shops):
    """Units of each product the town removes per day, at the day-D shop set."""
    per_day = defaultdict(int)
    shop_ticks = TURNS_PER_DAY // SHOP_INTERVAL
    for shop in unlocked_shops or []:
        products = kg.SHOPS.get(shop)
        if not products:
            continue
        multiplier = 2 if len(products) == 1 else 1
        for product in products:
            per_day[product] += multiplier * shop_ticks
    for product in kg.TOWN_CENTER_PRODUCTS:
        per_day[product] += TURNS_PER_DAY // CENTRE_INTERVAL
    return per_day


def project_prices(obs_farms, market, town, day):
    """Projected price per product per future day, from the boards and the town."""
    supply = defaultdict(lambda: defaultdict(int))
    for farm in obs_farms:
        for product, by_day in project_by_day(farm, day).items():
            for d, units in by_day.items():
                supply[product][d] += units
    drain = drain_per_day(town.get("unlocked_shops") or [])
    out = defaultdict(dict)
    for product in TRACKED:
        inventory = float((market.get("inventory") or {}).get(product, 0))
        for d in range(day + 1, SEASON_DAYS + 1):
            inventory += supply[product].get(d, 0) - drain.get(product, 0)
            out[product][d] = kg.market_price(product, int(round(inventory)))
    return out


def actual_prices(steps):
    """Observed closing price per product per day."""
    out = defaultdict(dict)
    for turn, step in enumerate(steps):
        prices = (step[0]["observation"].get("market") or {}).get("prices") or {}
        for product, price in prices.items():
            out[product][turn // TURNS_PER_DAY] = price
    return out


def load(path):
    replay = json.load(open(path, encoding="utf-8"))
    return replay if "steps" in replay else replay.get("replay", replay)


def main():
    paths = sorted(glob.glob("docs/web-search/top5_replays/*/replays_raw/*.json"))
    if not paths:
        raise SystemExit("no replays found")

    horizons = (3, 5, 8)
    call_days = (10, 12, 15, 18)
    err = {(p, cd, h): [] for p in TRACKED for cd in call_days for h in horizons}
    persist = {(p, cd, h): [] for p in TRACKED for cd in call_days for h in horizons}

    for path in paths:
        steps = load(path)["steps"]
        actual = actual_prices(steps)
        for call_day in call_days:
            idx = min(call_day * TURNS_PER_DAY + TURNS_PER_DAY - 1, len(steps) - 1)
            obs = steps[idx][0]["observation"]
            projected = project_prices(obs["farms"], obs.get("market") or {},
                                       obs.get("town") or {}, call_day)
            for product in TRACKED:
                today = actual[product].get(call_day)
                if today is None:
                    continue
                for h in horizons:
                    target_day = call_day + h
                    truth = actual[product].get(target_day)
                    if truth is None:
                        continue
                    err[(product, call_day, h)].append(
                        abs(projected[product].get(target_day, today) - truth))
                    persist[(product, call_day, h)].append(abs(today - truth))

    print("Price forecast made on day D, scored h days ahead, against persistence.")
    print("skill = 1 - MAE(model)/MAE(persistence). Positive means the board and the town")
    print("drain together say something 'the price will not move' does not.\n")
    for product in TRACKED:
        print(f"=== {product} ===")
        print(f"{'call day':>9}" + "".join(f"{'+' + str(h) + 'd MAE':>12}{'persist':>9}{'skill':>8}"
                                           for h in horizons))
        for call_day in call_days:
            line = f"{call_day:>9}"
            for h in horizons:
                e = err[(product, call_day, h)]
                p = persist[(product, call_day, h)]
                if not e:
                    line += f"{'-':>12}{'-':>9}{'-':>8}"
                    continue
                me, mp = st.mean(e), st.mean(p)
                skill = (1 - me / mp) * 100 if mp else float("nan")
                line += f"{me:>12.0f}{mp:>9.0f}{skill:>7.0f}%"
            print(line)
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
