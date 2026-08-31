#!/usr/bin/env python3
"""Idea 3: re-measure the throughput gap against the top, from STATE not from actions.

The gap that motivates this idea -- hires 289-303 against our 277, first land day 5 against
6, tiles 199 against 187 -- came from an earlier script of mine that counted **actions**.
`docs/research/idea4/findings.md` then established that action counting over-states: the
engine rejects PLANT requests when seeds run short, and its atomic validation drops *all*
requests for a crop when a turn's demand exceeds seeds held. 21 of 142 seats over-stated
melon, worst case 11 requested against 7 planted. The corpus's own `plants_*` columns have
the same defect.

So the gap has to be re-derived from state before anything is built on it:

* **hires** -- `farm["hires_today"]` is the engine's own counter, incremented inside
  `_do_hire` only when the money check passes. Summing its per-day maximum counts hires that
  actually happened; counting `HIRE` orders does not.
* **first land day** -- `len(farm["unlocked_quadrants"])` growing, not `BUY_LAND` orders.
* **tiles planted** -- the `(y, x, crop, planted_day)` set from idea 4, which counts every
  planting event including replants and excludes every rejected request.

Comparison caveat, stated because it cannot be removed: the top teams' figures come from
their **live** replays and ours from **local** runs. For bank that mixing would be serious;
for crew and land it is much weaker, since neither depends on the shared market the way
price does. It is still a difference and is repeated wherever the result is quoted.
"""
import glob
import json
import os
import statistics as st
import sys

from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
TPD = 24
CROPS = {"WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY"}
SEEDS = (7000, 7003, 11, 16, 42, 3)


def state_metrics(steps, seat):
    """Hires, first land day and plantings, all read from farm state."""
    hires_by_day, quadrants_by_day = {}, {}
    plantings, animals = set(), set()
    for turn, step in enumerate(steps):
        try:
            farm = step[0]["observation"]["farms"][seat]
        except (KeyError, IndexError, TypeError):
            continue
        day = turn // TPD
        hires_by_day[day] = max(hires_by_day.get(day, 0), int(farm.get("hires_today", 0) or 0))
        quadrants_by_day[day] = max(quadrants_by_day.get(day, 0),
                                    len(farm.get("unlocked_quadrants") or []))
        for y, row in enumerate(farm.get("tiles") or []):
            for x, cell in enumerate(row):
                if not isinstance(cell, dict):
                    continue
                if cell.get("kind") == "PLANT" and cell.get("crop") in CROPS:
                    plantings.add((y, x, cell.get("crop"), cell.get("planted_day")))
                elif cell.get("animal"):
                    animals.add((y, x, cell.get("animal"), cell.get("placed_day")))
    first_land = next((d for d in sorted(quadrants_by_day)
                       if quadrants_by_day[d] > quadrants_by_day[min(quadrants_by_day)]), None)
    return {
        "hires": sum(hires_by_day.values()),
        "peak_crew": max((len(s[0]["observation"]["farms"][seat].get("hands") or [])
                          for s in steps if s[0]["observation"].get("farms")), default=0),
        "first_land_day": first_land,
        "tiles_planted": len(plantings),
        "animals_placed": len(animals),
        "quadrants": max(quadrants_by_day.values()) if quadrants_by_day else 0,
    }


def action_hires(steps, seat):
    """The old, over-stating measure -- kept so the two can be shown side by side."""
    return sum(1 for step in steps
               for o in ((step[seat].get("action") or {}).get("market") or [])
               if isinstance(o, list) and o and o[0] == "HIRE")


def main():
    teams = {}
    for path in glob.glob(os.path.join(REPO, "data", "external", "episodes_fresh",
                                       "teams.csv")):
        import csv
        for r in csv.DictReader(open(path, encoding="utf-8", errors="replace")):
            teams[r["team_id"]] = r["team_name"]

    rows = {}
    for tid, label in (("16714457", "Crop Dusta #1"), ("16705390", "Subramanya #2"),
                       ("16644287", "Ryo Hasegawa #3")):
        name = teams.get(tid)
        acc, acts = [], []
        for path in sorted(glob.glob(os.path.join(
                REPO, "docs", "web-search", "top5_replays", f"team_{tid}",
                "replays_raw", "*.json"))):
            replay = json.load(open(path, encoding="utf-8"))
            replay = replay if "steps" in replay else replay.get("replay", replay)
            names = list((replay.get("info") or {}).get("TeamNames") or [])
            if name not in names:
                continue
            seat = names.index(name)
            acc.append(state_metrics(replay["steps"], seat))
            acts.append(action_hires(replay["steps"], seat))
        if acc:
            rows[label] = (acc, acts)

    for label, opponent in (("ours vs mirror", os.path.join(REPO, "agent_route", "main.py")),
                            ("ours vs v48", os.path.join(REPO, "agent_v48", "main.py"))):
        acc, acts = [], []
        for seed in SEEDS:
            env = make("kaggriculture", configuration={"seed": seed}, debug=False)
            env.run([os.path.join(REPO, "agent_route", "main.py"), opponent])
            acc.append(state_metrics(env.steps, 0))
            acts.append(action_hires(env.steps, 0))
        rows[label] = (acc, acts)

    fields = ("hires", "peak_crew", "first_land_day", "tiles_planted",
              "animals_placed", "quadrants")
    head = f"{'build':<20}{'n':>4}" + "".join(f"{f[:12]:>15}" for f in fields) + f"{'HIRE orders':>13}"
    print("All figures from FARM STATE, not from action counts.\n")
    print(head)
    print("-" * len(head))
    for label, (acc, acts) in rows.items():
        line = f"{label:<20}{len(acc):>4}"
        for f in fields:
            vals = [a[f] for a in acc if a[f] is not None]
            line += f"{st.median(vals):>15.1f}" if vals else f"{'-':>15}"
        line += f"{st.median(acts):>13.0f}"
        print(line)
    print("\nThe last column is the OLD action-based hire count. Where it exceeds the")
    print("state-derived `hires`, that difference is orders the engine refused.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
