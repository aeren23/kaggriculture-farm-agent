#!/usr/bin/env python3
"""Do the opponent's EARLY public signals predict which route beats them?

The live post-mortem established a rock-paper-scissors cycle we cannot currently exploit:
melon-20 tables win 62-69% against melon-HEAVY opponents and 12-38% against melon-LIGHT;
melon-12 inverts it. Choosing correctly is worth 20-30 points of win rate. The blocker was
timing -- we commit our own melon on **day 1**, and an opponent's melon acreage is not
classifiable above its 72% base rate until **day 12**.

`boatlee/v21-r1` routes around that blocker by reading something else entirely. Its
selector never looks at the opponent's crops; it reads their **cash behaviour**:

    if step == 1 and opponent_hires >= 4 and opponent_money <= 20:  -> route "mutoy"

plus the unlocked-shop sequence at steps ~144/200, and the opponent's spend rate
(`previous_money - current_money >= 100`) at step 217.

Cash is visible from step 1. Crops are not. So this asks the only question that matters
before adopting the idea: **on OUR live opponents, do those early cash signals separate
the melon-heavy population from the melon-light one?** If they do not, the mechanism is
real but useless to us, and that is worth knowing in an hour rather than a week.

Disk-aware by construction: replays are ~30 MB each and this repo has run out of disk
twice this week, so episodes are downloaded, reduced to a row, and **deleted immediately**.
"""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KAGGLE = os.path.join(REPO, ".venv", "Scripts", "kaggle.exe")
WORK = os.path.join(REPO, "replays", "_early_probe")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "early_signals.csv")
OUR_NAME_FRAGMENT = "ali eren"
CROPS = ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY")
TURNS_PER_DAY = 24

FIELDS = ["episode_id", "opponent", "result", "margin",
          "opp_melon_plantings", "bucket",
          "opp_money_step1", "opp_hires_step1", "boatlee_gate",
          "opp_money_day1", "opp_money_day2", "opp_money_day3",
          "opp_spend_day1_to_3", "opp_hires_day1", "opp_plantings_day1",
          "shops_first2", "shops_first3"]


def features(path):
    """Reduce one replay to a single row of early signals plus the outcome."""
    with open(path, encoding="utf-8") as fh:
        replay = json.load(fh)
    steps = replay["steps"]
    teams = replay.get("info", {}).get("TeamNames") or []
    rewards = replay.get("rewards") or []
    hits = [i for i, n in enumerate(teams) if OUR_NAME_FRAGMENT in str(n).lower()]
    if len(hits) != 1:
        return None                       # mirror match: no distinct opponent
    us, them = hits[0], 1 - hits[0]

    def farm_at(step_index):
        idx = min(step_index, len(steps) - 1)
        return steps[idx][0]["observation"]["farms"][them]

    def money_at(step_index):
        return float(farm_at(step_index).get("money", 0) or 0)

    melon = 0
    plantings_day1 = 0
    for turn_index, step in enumerate(steps):
        action = step[them].get("action") or {}
        for unit in [action.get("farmer")] + list(action.get("hands") or []):
            if isinstance(unit, list) and len(unit) > 1 and unit[0] == "PLANT":
                if unit[1] == "MELON":
                    melon += 1
                if unit[1] in CROPS and turn_index < TURNS_PER_DAY * 2:
                    plantings_day1 += 1

    money_1 = money_at(1)
    hires_1 = int(farm_at(1).get("hires_today", 0) or 0)
    m_day1, m_day2, m_day3 = (money_at(TURNS_PER_DAY * d) for d in (1, 2, 3))
    town = steps[min(len(steps) - 1, TURNS_PER_DAY * 9)][0]["observation"].get("town") or {}
    shops = [str(s) for s in (town.get("unlocked_shops") or [])]

    our_bank = rewards[us] if us < len(rewards) else 0
    their_bank = rewards[them] if them < len(rewards) else 0
    return {
        "episode_id": os.path.basename(path).split("-")[1],
        "opponent": str(teams[them]).encode("ascii", "replace").decode("ascii"),
        "result": "win" if our_bank > their_bank else "loss" if our_bank < their_bank else "tie",
        "margin": round(float(our_bank or 0) - float(their_bank or 0)),
        "opp_melon_plantings": melon,
        "bucket": "heavy" if melon >= 19 else "light" if melon <= 12 else "mid",
        "opp_money_step1": round(money_1),
        "opp_hires_step1": hires_1,
        # boatlee/v21-r1's literal step-1 gate.
        "boatlee_gate": int(hires_1 >= 4 and money_1 <= 20),
        "opp_money_day1": round(m_day1),
        "opp_money_day2": round(m_day2),
        "opp_money_day3": round(m_day3),
        "opp_spend_day1_to_3": round(m_day1 - m_day3),
        "opp_hires_day1": int(farm_at(TURNS_PER_DAY).get("hires_today", 0) or 0),
        "opp_plantings_day1": plantings_day1,
        "shops_first2": "|".join(shops[:2]),
        "shops_first3": "|".join(shops[:3]),
    }


def main():
    ids = [line.strip() for line in sys.stdin if line.strip().isdigit()]
    if not ids:
        raise SystemExit("pipe episode ids on stdin, one per line")
    os.makedirs(WORK, exist_ok=True)
    rows = []
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
    have = {r["episode_id"] for r in rows}

    for n, episode in enumerate(ids, 1):
        if episode in have:
            continue
        path = os.path.join(WORK, f"episode-{episode}-replay.json")
        if not os.path.exists(path) or os.path.getsize(path) < 1000:
            subprocess.run([KAGGLE, "competitions", "replay", episode, "-q", "-p", WORK],
                           capture_output=True)
        try:
            row = features(path)
        except Exception as exc:
            print(f"  {episode}: unreadable ({type(exc).__name__})")
            row = None
        finally:
            # Delete immediately: 30 MB each, and this repo has hit 0 bytes free twice.
            if os.path.exists(path):
                os.remove(path)
        if row:
            rows.append(row)
            print(f"  [{n}/{len(ids)}] {episode} melon={row['opp_melon_plantings']:>2d} "
                  f"({row['bucket']:5s}) money@1=${row['opp_money_step1']:>6,d} "
                  f"hires@1={row['opp_hires_step1']} gate={row['boatlee_gate']} "
                  f"-> {row['result']}", flush=True)

    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nwrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
