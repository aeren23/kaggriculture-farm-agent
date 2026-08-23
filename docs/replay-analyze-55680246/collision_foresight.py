#!/usr/bin/env python3
"""Is the opponent's sell collision visible early enough to act on?

The loss taxonomy says collision decides the game, but a decisive cause is only useful
if it is observable BEFORE the money is committed. `farms[opp]` is public every turn --
tiles, hands, money -- so this measures how early the opponent's melon and milk
commitment can be read off it, and how well that early reading predicts when they
actually dump.

Emits `collision_foresight.csv`: opponent melon tiles / cow count sampled at each of a
few candidate decision days, against their eventual sell centre and our realized price.
"""
import csv
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
RAW = os.path.join(REPO, "replays", "submission-55680246", "replays_raw")
OUT = os.path.join(HERE, "collision_foresight.csv")

OUR_NAME_FRAGMENT = "ali eren"
TURNS_PER_DAY = 24
# Our own melon selling starts day 10 and centres on day 13, so a signal is only
# actionable if it is readable before that -- hence the sampling days stop at 9.
PROBE_DAYS = (3, 5, 7, 9, 11)


def board_counts(farm):
    """(melon tiles, all plant tiles, cow tiles, all animal tiles) for one farm."""
    melon = plants = cows = animals = 0
    for row in farm["tiles"]:
        for tile in row:
            if not isinstance(tile, dict):
                continue
            if tile.get("kind") == "PLANT":
                plants += 1
                if str(tile.get("crop")) == "MELON":
                    melon += 1
            animal = tile.get("animal")
            if animal:
                animals += 1
                if str(animal) == "COW":
                    cows += 1
    return melon, plants, cows, animals


def sell_centre(steps, seat, product):
    """Day-weighted centre of one seat's SELL volume for `product`, or None."""
    units = day_units = 0
    for turn, step in enumerate(steps):
        action = step[seat].get("action") or {}
        for order in (action.get("market") or []):
            if (not isinstance(order, list) or len(order) < 3
                    or order[0] != "SELL" or str(order[1]) != product):
                continue
            try:
                n = int(order[2])
            except (TypeError, ValueError):
                continue
            if n > 0:
                units += n
                day_units += (turn // TURNS_PER_DAY) * n
    return (day_units / units) if units else None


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
        if len(hits) != 1:
            del replay
            continue
        our, opp = hits[0], 1 - hits[0]

        row = {"episode_id": episode_id, "our_seat": our,
               "opponent": teams[opp]}
        for day in PROBE_DAYS:
            turn = min(day * TURNS_PER_DAY, len(steps) - 1)
            farm = steps[turn][0]["observation"]["farms"][opp]
            melon, plants, cows, animals = board_counts(farm)
            row[f"opp_melon_d{day}"] = melon
            row[f"opp_plants_d{day}"] = plants
            row[f"opp_cows_d{day}"] = cows
            row[f"opp_animals_d{day}"] = animals
            row[f"opp_money_d{day}"] = farm["money"]
        row["opp_melon_centre"] = sell_centre(steps, opp, "MELON")
        row["our_melon_centre"] = sell_centre(steps, our, "MELON")
        row["opp_milk_centre"] = sell_centre(steps, opp, "MILK")
        row["our_milk_centre"] = sell_centre(steps, our, "MILK")
        row["our_money"] = rewards[our] if our < len(rewards) else None
        row["opp_money"] = rewards[opp] if opp < len(rewards) else None
        if row["our_money"] is not None and row["opp_money"] is not None:
            row["result"] = ("win" if row["our_money"] > row["opp_money"]
                             else "loss" if row["our_money"] < row["opp_money"]
                             else "tie")
        rows.append(row)
        del replay
        if n % 20 == 0:
            print(f"  parsed {n}/{len(files)}")

    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"collision_foresight.csv: {len(rows)} rows")


if __name__ == "__main__":
    main()
