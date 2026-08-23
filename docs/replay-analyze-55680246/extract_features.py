#!/usr/bin/env python3
"""Extract per-seat behavioural + health features from submission 55680246's live replays.

One row per (episode, seat) into `episode_features.csv`, plus one row per episode into
`episode_market.csv`. Written for the loss post-mortem: the question is not "how much did
we bank" but "what did the winner do that we did not", so both seats get identical
treatment and every metric is computed the same way for us and for the opponent.

Health metrics (`plost`/`alost`/no-op proxies) reuse `agent/telemetry.py`'s own predicates
verbatim rather than re-deriving them -- W-1 of `docs/plans/step3-adopt-public-agent.md`
was nearly reported wrong because a hand-rolled PLANT->WEED diff disagreed with the real
function, so the real function is the only one this project trusts.

Our seat is resolved per episode from `info.TeamNames`, never assumed to be 0.
"""
import csv
import glob
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)

from agent.telemetry import (  # noqa: E402
    _count_animals_lost,
    _count_plants_lost,
    _count_idle_turns,
)

RAW = os.path.join(REPO, "replays", "submission-55680246", "replays_raw")
OUT_FEATURES = os.path.join(HERE, "episode_features.csv")
OUT_MARKET = os.path.join(HERE, "episode_market.csv")

OUR_NAME_FRAGMENT = "ali eren"
TURNS_PER_DAY = 24
CROPS = ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY")
ANIMALS = ("COW", "SHEEP", "GOOSE", "CHICKEN", "PIG")
PRODUCTS = ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY",
            "MILK", "WOOL", "EGG", "FERTILIZER")
MILESTONE_DAYS = (5, 10, 15, 20, 25)

# The adopted agent's own expert-selection rule, applied to the observed town state.
# Duplicated rather than imported so this script keeps working if agent_route/ moves.
E279_DECISION_STEP = 168


def selected_expert(steps):
    """Replay `_e279_selected_expert`'s rule against the recorded town state.

    The live agent latches its choice at step 168 from the shops unlocked by then, so
    reading the same field at the same step reproduces the decision exactly.
    """
    idx = min(E279_DECISION_STEP, len(steps) - 1)
    town = steps[idx][0]["observation"].get("town") or {}
    shops = tuple(str(v) for v in (town.get("unlocked_shops") or []))
    dominated = (len(shops) >= 2 and shops[0] == "ICE_CREAM_SHOP"
                 and shops[1] == "YARN_STORE")
    return "high" if "YARN_STORE" in shops and not dominated else "low"


def _animal_species(tile):
    """Species name for an occupied animal structure tile, else None.

    The engine stores this as a bare string (`{"kind": "PASTURE", "animal": "COW"}`),
    not a nested dict -- an earlier version of this function assumed a dict and silently
    reported zero animals in every episode, caught by CLAUDE.md rule 6.
    """
    if not isinstance(tile, dict):
        return None
    animal = tile.get("animal")
    return str(animal) if animal else None


def _count_board(farm):
    """(plant tiles by crop, animal tiles by species, weed tiles) for one farm."""
    plants, animals, weeds = Counter(), Counter(), 0
    for row in farm["tiles"]:
        for tile in row:
            if not isinstance(tile, dict):
                continue
            kind = tile.get("kind")
            if kind == "PLANT":
                crop = tile.get("crop") or tile.get("plant") or "UNKNOWN"
                plants[str(crop)] += 1
            elif kind == "WEED":
                weeds += 1
            species = _animal_species(tile)
            if species:
                animals[species] += 1
    return plants, animals, weeds


def extract(episode_id, replay):
    """Return (feature rows for both seats, one market row) for a single replay."""
    steps = replay["steps"]
    teams = replay.get("info", {}).get("TeamNames") or []
    rewards = replay.get("rewards") or []
    hits = [i for i, n in enumerate(teams) if OUR_NAME_FRAGMENT in str(n).lower()]
    mirror = len(hits) == 2
    our_seat = hits[0] if hits else None
    expert = selected_expert(steps)

    market_row = {"episode_id": episode_id, "expert": expert,
                  "turns": len(steps), "mirror": int(mirror)}
    for product in PRODUCTS:
        series = [s[0]["observation"]["market"]["prices"].get(product)
                  for s in steps]
        series = [p for p in series if p is not None]
        inv = [s[0]["observation"]["market"]["inventory"].get(product)
               for s in steps]
        inv = [i for i in inv if i is not None]
        if series:
            market_row[f"price_{product.lower()}_start"] = series[0]
            market_row[f"price_{product.lower()}_min"] = min(series)
            market_row[f"price_{product.lower()}_max"] = max(series)
            market_row[f"price_{product.lower()}_end"] = series[-1]
        if inv:
            market_row[f"inv_{product.lower()}_start"] = inv[0]
            market_row[f"inv_{product.lower()}_end"] = inv[-1]

    rows = []
    for seat in (0, 1):
        plants_planted = Counter()
        sell_units = Counter()
        sell_orders = Counter()
        buy_animal = Counter()
        plost = alost = idle = 0
        peak_crew = 0
        hires_by_day = {}
        peak_animals = 0
        peak_plants = 0
        peak_by_crop = Counter()
        peak_by_species = Counter()
        final_weeds = 0
        money_by_day = {}
        first_land_day = None
        revenue = 0

        for t, step in enumerate(steps):
            obs = step[0]["observation"]
            farm = obs["farms"][seat]
            day = t // TURNS_PER_DAY
            money_by_day[day] = farm["money"]
            hires_by_day[day] = max(hires_by_day.get(day, 0),
                                    farm.get("hires_today", 0))
            peak_crew = max(peak_crew, len(farm.get("hands") or []))

            plants, animals, weeds = _count_board(farm)
            peak_animals = max(peak_animals, sum(animals.values()))
            peak_plants = max(peak_plants, sum(plants.values()))
            for crop, count in plants.items():
                peak_by_crop[crop] = max(peak_by_crop[crop], count)
            for species, count in animals.items():
                peak_by_species[species] = max(peak_by_species[species], count)
            final_weeds = weeds

            action = step[seat].get("action") or {}
            idle += _count_idle_turns(action)

            for order in (action.get("market") or []):
                if not isinstance(order, list) or not order:
                    continue
                op = order[0]
                if op == "SELL" and len(order) >= 2:
                    sell_orders[str(order[1])] += 1
                    if len(order) >= 3:
                        try:
                            sell_units[str(order[1])] += int(order[2])
                        except (TypeError, ValueError):
                            pass
                elif op == "BUY_LAND" and first_land_day is None:
                    first_land_day = day
                elif op == "BUY_ANIMAL" and len(order) >= 2:
                    buy_animal[str(order[1])] += 1

            for unit in [action.get("farmer") or []] + list(action.get("hands") or []):
                if (isinstance(unit, list) and len(unit) > 1
                        and unit[0] == "PLANT" and unit[1] in CROPS):
                    plants_planted[unit[1]] += 1

            if t == 0:
                continue
            farm_before = steps[t - 1][0]["observation"]["farms"][seat]
            is_boundary = t % TURNS_PER_DAY == 0
            plost += _count_plants_lost(farm_before, farm, is_boundary)
            alost += _count_animals_lost(farm_before, farm)
            delta = farm["money"] - farm_before["money"]
            if delta > 0 and any(o and o[0] == "SELL"
                                 for o in (action.get("market") or [])
                                 if isinstance(o, list)):
                revenue += delta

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
            "team": teams[seat] if seat < len(teams) else "",
            "opponent": teams[1 - seat] if len(teams) == 2 else "",
            "expert": expert,
            "result": result,
            "final_money": final_money,
            "opp_money": opp_money,
            "margin": (final_money - opp_money
                       if final_money is not None and opp_money is not None else None),
            "peak_crew": peak_crew,
            "total_hires": sum(hires_by_day.values()),
            "mean_hires_per_day": round(
                sum(hires_by_day.values()) / max(1, len(hires_by_day)), 2),
            "plants_lost_unwatered": plost,
            "animals_lost_unfed": alost,
            "idle_unit_turns": idle,
            "peak_plant_tiles": peak_plants,
            "peak_animal_tiles": peak_animals,
            "final_weed_tiles": final_weeds,
            "tiles_planted_total": sum(plants_planted.values()),
            "first_land_day": first_land_day,
            "sell_revenue": revenue,
            "sell_orders_total": sum(sell_orders.values()),
            "sell_units_total": sum(sell_units.values()),
        }
        for day in MILESTONE_DAYS:
            row[f"money_day{day}"] = money_by_day.get(day)
        for crop in CROPS:
            row[f"planted_{crop.lower()}"] = plants_planted.get(crop, 0)
            row[f"peaktiles_{crop.lower()}"] = peak_by_crop.get(crop, 0)
        for species in ANIMALS:
            row[f"bought_{species.lower()}"] = buy_animal.get(species, 0)
            row[f"peakherd_{species.lower()}"] = peak_by_species.get(species, 0)
        for product in PRODUCTS:
            row[f"sold_units_{product.lower()}"] = sell_units.get(product, 0)
        rows.append(row)
    return rows, market_row


def main():
    files = sorted(glob.glob(os.path.join(RAW, "*.json")))
    feature_rows, market_rows = [], []
    for n, path in enumerate(files, 1):
        episode_id = os.path.basename(path).split("-")[1]
        with open(path, encoding="utf-8") as fh:
            replay = json.load(fh)
        rows, market = extract(episode_id, replay)
        feature_rows.extend(rows)
        market_rows.append(market)
        del replay
        if n % 10 == 0:
            print(f"  parsed {n}/{len(files)}")

    with open(OUT_FEATURES, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(feature_rows[0].keys()))
        writer.writeheader()
        writer.writerows(feature_rows)
    keys = sorted({k for row in market_rows for k in row})
    lead = ["episode_id", "expert", "turns", "mirror"]
    keys = lead + [k for k in keys if k not in lead]
    with open(OUT_MARKET, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=keys)
        writer.writeheader()
        writer.writerows(market_rows)
    print(f"episode_features.csv: {len(feature_rows)} rows")
    print(f"episode_market.csv:   {len(market_rows)} rows")


if __name__ == "__main__":
    main()
