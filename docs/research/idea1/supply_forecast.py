#!/usr/bin/env python3
"""Idea 1: forecast the opponent's future market supply from their VISIBLE board.

The insight that makes this cheap: we do not have to *predict* the opponent's supply
statistically, we can largely **compute** it. Both farms are visible to both players every
turn, and the tiles carry everything the engine needs to resolve production:

* a `PLANT` tile carries `crop`, `planted_day`, `yield_units` and `max_lifespan_step`;
* a `PASTURE`/`COOP` tile carries `animal` and `placed_day`.

Combined with the engine's own `CROPS` / `ANIMALS` tables (`first_yield_day`, `interval`,
`max_yield`, `ongoing`, `product`), the standing board at day D determines how many units of
each product it will still yield, and roughly when. `yield_units` is read straight off the
tile rather than re-derived, so the accumulation rules never have to be re-implemented.

What this is for: the market is the only state the two players share, ~100 units of standing
oversupply moves strawberry from $188 to $52, and the approved architecture grafts an
opponent-aware liquidation layer onto an adopted route's production. This forecast is that
layer's input.

What this script measures is whether the forecast is any good, honestly:
its projection at day D against the opponent's ACTUAL selling over days D+1..30, scored
against a baseline that just predicts the sample mean. A forecast that cannot beat "assume
everyone is average" is not worth wiring into an agent.

Known and expected limitation: the projection sees only what is *already planted*, so it is
a lower bound that tightens as D grows. Measuring where it becomes usable is the point.
"""
import glob
import json
import statistics as st
from collections import defaultdict

from kaggle_environments.envs.kaggriculture import kaggriculture as kg

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

TURNS_PER_DAY = 24
SEASON_DAYS = 30
#: The premium goods whose price actually moves, from the market analysis.
TRACKED = ("STRAWBERRY", "MELON", "MILK", "WOOL")
CROP_PRODUCT = {"STRAWBERRY": "STRAWBERRY", "MELON": "MELON"}
ANIMAL_PRODUCT = {a: spec["product"] for a, spec in kg.ANIMALS.items()}


def project_by_day(farm, day):
    """Same projection as `project_from_board`, but broken out by the day units arrive.

    Production is attributed to the day the crop or animal yields. Turning that into
    *market* supply assumes the holder sells on harvest, which is what the recorded routes
    measurably do -- their shed is empty at every hour of every day (`w3-p2-timing-lever`).
    """
    out = defaultdict(lambda: defaultdict(int))
    for row in farm.get("tiles") or []:
        for cell in row:
            if not isinstance(cell, dict):
                continue
            kind = cell.get("kind")
            if kind == "PLANT":
                crop = cell.get("crop")
                product = CROP_PRODUCT.get(crop)
                if product is None:
                    continue
                spec = kg.CROPS[crop]
                planted = cell.get("planted_day", 0) or 0
                held = int(cell.get("yield_units", 0) or 0)
                if held:
                    out[product][day + 1] += held
                if spec["ongoing"]:
                    raw_life = int(cell.get("max_lifespan_step", -1) or -1)
                    lifespan_day = SEASON_DAYS if raw_life < 0 else raw_life // TURNS_PER_DAY
                    first = planted + spec["first_yield_day"]
                    step = max(1, spec["interval"])
                    used = 0 if day < first else (day - first) // step + 1
                    budget = max(0, spec["max_yield"] - used)
                    produced = 0
                    d = max(first, day + 1)
                    while d <= min(lifespan_day, SEASON_DAYS) and produced < budget:
                        out[product][d] += 1
                        produced += 1
                        d += step
                else:
                    ready = planted + spec["first_yield_day"]
                    if ready > day:
                        out[product][ready] += 1
            elif kind in ("PASTURE", "COOP"):
                animal = cell.get("animal")
                product = ANIMAL_PRODUCT.get(animal)
                if product is None or product not in TRACKED:
                    continue
                spec = kg.ANIMALS[animal]
                placed = cell.get("placed_day", 0) or 0
                first = placed + spec["first_yield_day"]
                step = max(1, spec["interval"])
                per_production = 1 + int(cell.get("pending_care_bonus", 0) or 0)
                d = max(first, day + 1)
                while d <= SEASON_DAYS:
                    out[product][d] += per_production
                    d += step
    return out


def project_from_board(farm, day):
    """Units of each tracked product the STANDING board will still yield after `day`.

    Reads `yield_units` off the tile rather than re-deriving accumulation, and bounds
    ongoing crops by the engine's own `max_yield` (a lifetime cap on productions, not a
    rate -- see CLAUDE.md) and by `max_lifespan_step`.
    """
    out = defaultdict(int)
    for row in farm.get("tiles") or []:
        for cell in row:
            if not isinstance(cell, dict):
                continue
            kind = cell.get("kind")
            if kind == "PLANT":
                crop = cell.get("crop")
                product = CROP_PRODUCT.get(crop)
                if product is None:
                    continue
                spec = kg.CROPS[crop]
                planted = cell.get("planted_day", 0) or 0
                out[product] += int(cell.get("yield_units", 0) or 0)
                if spec["ongoing"]:
                    # `max_lifespan_step` is -1 on ongoing crops, meaning "no limit" -- it
                    # is a sentinel, and reading it as a step number was the bug that made
                    # STRAWBERRY project 0.0 units at every horizon.
                    raw_life = int(cell.get("max_lifespan_step", -1) or -1)
                    lifespan_day = SEASON_DAYS if raw_life < 0 else raw_life // TURNS_PER_DAY
                    first = planted + spec["first_yield_day"]
                    step = max(1, spec["interval"])
                    # `max_yield` is a LIFETIME cap on productions (CLAUDE.md), so subtract
                    # the ones whose scheduled day has already passed.
                    used = 0 if day < first else (day - first) // step + 1
                    budget = max(0, spec["max_yield"] - used)
                    remaining = 0
                    d = max(first, day + 1)
                    while d <= min(lifespan_day, SEASON_DAYS) and remaining < budget:
                        remaining += 1
                        d += step
                    out[product] += remaining
                elif planted + spec["first_yield_day"] > day:
                    out[product] += 1          # not yet harvestable, still to come
            elif kind in ("PASTURE", "COOP"):
                animal = cell.get("animal")
                product = ANIMAL_PRODUCT.get(animal)
                if product is None or product not in TRACKED:
                    continue
                spec = kg.ANIMALS[animal]
                placed = cell.get("placed_day", 0) or 0
                first = placed + spec["first_yield_day"]
                step = max(1, spec["interval"])
                # Animals produce indefinitely while fed (`max_held` is a concurrent cap,
                # not a lifetime one), and CARE multiplies output -- measured 12 -> 39 for
                # a cow over 30 days. The tile exposes `pending_care_bonus`, so use it
                # rather than assuming one unit per production.
                per_production = 1 + int(cell.get("pending_care_bonus", 0) or 0)
                d = max(first, day + 1)
                while d <= SEASON_DAYS:
                    out[product] += per_production
                    d += step
    return out


def actual_sales_after(steps, seat, day):
    """Units the seat ordered SOLD after `day`, per product.

    SELL orders can exceed what the shed holds, so this over-counts in the same way the
    corpus's `plants_*` columns do. It is used only as a *relative* target across seats,
    and the caveat is repeated wherever the result is quoted.
    """
    out = defaultdict(int)
    for turn, step in enumerate(steps):
        if turn // TURNS_PER_DAY <= day:
            continue
        action = step[seat].get("action") or {}
        for order in action.get("market") or []:
            if isinstance(order, list) and len(order) > 2 and order[0] == "SELL":
                if order[1] in TRACKED:
                    try:
                        out[order[1]] += int(order[2])
                    except (TypeError, ValueError):
                        pass
    return out


def load(path):
    replay = json.load(open(path, encoding="utf-8"))
    return replay if "steps" in replay else replay.get("replay", replay)


def main():
    paths = sorted(glob.glob("docs/web-search/top5_replays/*/replays_raw/*.json"))
    if not paths:
        raise SystemExit("no replays found")

    days = (5, 8, 10, 12, 15, 18, 20)
    rows = {d: [] for d in days}          # (projected, actual) per product per seat
    for path in paths:
        steps = load(path)["steps"]
        for seat in (0, 1):
            for day in days:
                idx = min(day * TURNS_PER_DAY + TURNS_PER_DAY - 1, len(steps) - 1)
                try:
                    farm = steps[idx][0]["observation"]["farms"][seat]
                except (KeyError, IndexError, TypeError):
                    continue
                proj = project_from_board(farm, day)
                act = actual_sales_after(steps, seat, day)
                rows[day].append({p: (proj.get(p, 0), act.get(p, 0)) for p in TRACKED})

    print("Forecast made at day D from the opponent's standing board, scored against their")
    print("actual selling over days D+1..30. Baseline = predict the sample mean.\n")
    for product in TRACKED:
        print(f"=== {product} ===")
        print(f"{'day':>4}{'n':>5}{'proj mean':>11}{'actual mean':>13}"
              f"{'MAE cal':>9}{'baseline MAE':>14}{'skill':>9}{'corr':>8}")
        for day in days:
            pairs = [r[product] for r in rows[day]]
            if not pairs:
                continue
            proj = [p for p, _ in pairs]
            act = [a for _, a in pairs]
            mean_act = st.mean(act)
            base = st.mean([abs(mean_act - a) for a in act])
            # Leave-one-out calibration of ONE scalar per (product, day): the board ranks
            # opponents well but reads levels low, and a single scale is the smallest
            # correction that fixes that. Fitting it leave-one-out keeps the score honest.
            cal_err = []
            for i in range(len(pairs)):
                rest = pairs[:i] + pairs[i + 1:]
                num = sum(p * a for p, a in rest)
                den = sum(p * p for p, _ in rest)
                k = (num / den) if den else 0.0
                cal_err.append(abs(k * pairs[i][0] - pairs[i][1]))
            mae_cal = st.mean(cal_err)
            skill = (1 - mae_cal / base) * 100 if base else float("nan")
            try:
                corr = st.correlation(proj, act)
            except (st.StatisticsError, ValueError):
                corr = float("nan")
            print(f"{day:>4}{len(pairs):>5}{st.mean(proj):>11.1f}{mean_act:>13.1f}"
                  f"{mae_cal:>9.1f}{base:>14.1f}{skill:>8.0f}%{corr:>8.2f}")
        print()
    print("skill = 1 - MAE/baselineMAE. Positive means the board tells us something the")
    print("population mean does not. Negative means it does not, and would be a NO-GO for")
    print("wiring this into an agent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
