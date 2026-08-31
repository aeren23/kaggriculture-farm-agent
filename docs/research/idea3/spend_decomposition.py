#!/usr/bin/env python3
"""Decompose the OTHER half of the ledger: where the money goes.

Idea 3 started from a throughput gap that dissolved on re-measurement -- tiles planted are
187 for us against 173/178/208 for the top three, crew is 12 for everyone, quadrants 3 for
everyone, and the portfolio is close (strawberry 34 against 32/35/32). What survives is a
spend gap, visible only once live is compared with live:

    Ryo #3          inflow 127,772   bank 113,612   net spend ~17,160
    Subramanya #2   inflow 120,247   bank  98,138   net spend ~25,109
    ours (live)     inflow 116,092   bank  85,345   net spend ~30,747
    Crop Dusta #1   inflow 179,779   bank 109,640   net spend ~73,139

Our inflow is only $11.7k under Ryo's while our spend is $13.6k over it. This script splits
the spend, because the project has decomposed revenue many times and outgo never.

Spend is taken from **summed negative money deltas**, which is exact. Purchase counts come
from successful state changes where possible (hires from `hires_today`, land from
`unlocked_quadrants`) and from orders otherwise, with that difference marked.
"""
import csv
import glob
import json
import os
import statistics as st

from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TPD = 24


def ledger(steps, seat):
    """Exact inflow/outflow from money deltas, plus state-derived purchase counts."""
    inflow = outflow = 0.0
    prev = None
    hires_by_day, quads = {}, {}
    seeds = animals = products = 0
    for turn, step in enumerate(steps):
        try:
            farm = step[0]["observation"]["farms"][seat]
        except (KeyError, IndexError, TypeError):
            continue
        money = farm.get("money")
        if prev is not None and money is not None:
            if money > prev:
                inflow += money - prev
            elif money < prev:
                outflow += prev - money
        prev = money
        day = turn // TPD
        hires_by_day[day] = max(hires_by_day.get(day, 0), int(farm.get("hires_today", 0) or 0))
        quads[day] = max(quads.get(day, 0), len(farm.get("unlocked_quadrants") or []))
        for order in ((step[seat].get("action") or {}).get("market") or []):
            if not (isinstance(order, list) and order):
                continue
            if order[0] == "BUY_SEED":
                seeds += 1
            elif order[0] == "BUY_ANIMAL":
                animals += 1
            elif order[0] == "BUY_PRODUCT":
                products += 1
    hires = sum(hires_by_day.values())
    # Hire cost is fib(n) per hand within a day, resetting daily -- reconstruct it exactly.
    hire_cost = sum(sum(kg._hire_cost(i) for i in range(n)) for n in hires_by_day.values())
    land_steps = max(quads.values()) - min(quads.values()) if quads else 0
    land_cost = sum((1000, 2000, 4000)[i] for i in range(min(land_steps, 3)))
    return {"inflow": inflow, "outflow": outflow, "hires": hires, "hire_cost": hire_cost,
            "land_cost": land_cost, "seed_orders": seeds, "animal_orders": animals,
            "product_orders": products,
            "bank": steps[-1][seat].get("reward") or 0}


def main():
    teams = {r["team_id"]: r["team_name"] for r in csv.DictReader(
        open(os.path.join(REPO, "data", "external", "episodes_fresh", "teams.csv"),
             encoding="utf-8", errors="replace"))}
    rows = {}
    for tid, label in (("16714457", "Crop Dusta #1"), ("16705390", "Subramanya #2"),
                       ("16644287", "Ryo #3")):
        name = teams.get(tid)
        acc = []
        for path in sorted(glob.glob(os.path.join(
                REPO, "docs", "web-search", "top5_replays", f"team_{tid}",
                "replays_raw", "*.json"))):
            replay = json.load(open(path, encoding="utf-8"))
            replay = replay if "steps" in replay else replay.get("replay", replay)
            names = list((replay.get("info") or {}).get("TeamNames") or [])
            if name in names:
                acc.append(ledger(replay["steps"], names.index(name)))
        if acc:
            rows[label + " [live]"] = acc

    acc = []
    for seed in (7000, 7003, 11, 16, 42, 3):
        env = make("kaggriculture", configuration={"seed": seed}, debug=False)
        env.run([os.path.join(REPO, "agent_route", "main.py"),
                 os.path.join(REPO, "agent_v48", "main.py")])
        acc.append(ledger(env.steps, 0))
    rows["ours [local vs v48]"] = acc

    fields = [("bank", "bank"), ("inflow", "inflow"), ("outflow", "outflow"),
              ("hires", "hires"), ("hire_cost", "hire $"), ("land_cost", "land $"),
              ("seed_orders", "seed ord"), ("animal_orders", "anml ord"),
              ("product_orders", "prod ord")]
    head = f"{'build':<24}{'n':>3}" + "".join(f"{lbl:>11}" for _, lbl in fields)
    print(head)
    print("-" * len(head))
    for label, acc in rows.items():
        line = f"{label:<24}{len(acc):>3}"
        for key, _ in fields:
            line += f"{st.median([a[key] for a in acc]):>11,.0f}"
        print(line)
    print("\nHire cost is reconstructed with the engine's own `_hire_cost` from the per-day")
    print("`hires_today` counter, so it is exact rather than inferred from orders.")
    print("Seed/animal/product columns are ORDER counts and over-state, as the engine")
    print("rejects them when money or shed space runs short.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
