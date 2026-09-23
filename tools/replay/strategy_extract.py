#!/usr/bin/env python3
"""What a seat DID, day by day, in one replay: the strategy under the ledger.

`ledger_batch.py` answers *how much* each seat earned per product. This answers *how*: for every
seat of every compact replay it re-simulates the episode (`resim_ledger`, verified against the
recorded money trace) and records, per day,

* the town's shop list (engine `_end_of_day` draws one; recorded, not inferred),
* animals bought per species, crops planted, hires, land purchases,
* units sold / bought and money per product (every market fill at its exact price),
* units harvested per product,

plus the hour-level timing of melon sales (the town-centre race). One JSON line per episode.

    python strategy_extract.py <compact dir> <out.jsonl> [--ratings chosen.json] [--workers N]

`--ratings` is a ladder_crawl episode list; it adds each seat's rating before the game.
"""
import argparse
import glob
import gzip
import json
import os
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

TURNS_PER_DAY = 24


def extract(path):
    import resim_ledger as rl
    from kaggle_environments.envs.kaggriculture import kaggriculture as kg

    with gzip.open(path, "rt", encoding="utf-8") as fh:
        rec = json.load(fh)
    shops_by_day = {}
    orig_eod = kg._end_of_day

    def recording_eod(state, env, day):
        orig_eod(state, env, day)
        shops_by_day[day + 1] = list(state[0].observation.town.get("unlocked_shops") or [])

    kg._end_of_day = recording_eod
    try:
        ctx, ver = rl.resimulate(rec)
    finally:
        kg._end_of_day = orig_eod

    seats = []
    for seat in (0, 1):
        d = {"sold": defaultdict(lambda: defaultdict(float)), "sold_rev": defaultdict(lambda: defaultdict(float)),
             "bought": defaultdict(lambda: defaultdict(float)), "bought_cost": defaultdict(lambda: defaultdict(float)),
             "animals": defaultdict(lambda: defaultdict(int)), "planted": defaultdict(lambda: defaultdict(int)),
             "harvest": defaultdict(lambda: defaultdict(float)), "hires": defaultdict(int), "land_days": [],
             "melon_sales": []}
        seats.append(d)
    for step, seat, _slot, op, item, price in ctx.units:
        day, hour = divmod(step, TURNS_PER_DAY)
        s = seats[seat]
        if op == "SELL":
            s["sold"][item][day] += 1
            s["sold_rev"][item][day] += price
            if item == "MELON":
                s["melon_sales"].append((day, hour, price))
        elif op == "BUY_PRODUCT":
            s["bought"][item][day] += 1
            s["bought_cost"][item][day] += price
        elif op == "BUY_ANIMAL":
            s["animals"][item][day] += 1
    for step, seat, op, _cost in ctx.atomic:
        day = step // TURNS_PER_DAY
        if op == "HIRE":
            seats[seat]["hires"][day] += 1
        elif op == "BUY_LAND":
            seats[seat]["land_days"].append(day)
    for step, seat, crop in ctx.plantings:
        seats[seat]["planted"][crop][step // TURNS_PER_DAY] += 1
    for step, seat, item, units in ctx.harvest:
        seats[seat]["harvest"][item][step // TURNS_PER_DAY] += units

    def plain(x):
        if isinstance(x, dict):
            return {str(k): plain(v) for k, v in x.items()}
        return x

    census = {str(d): c for d, c in ctx.census}
    return {"episode": rec.get("episode"), "teams": rec.get("teams"), "rewards": rec.get("rewards"),
            "verified": ver["verified"], "shops_by_day": {str(k): v for k, v in shops_by_day.items()},
            "census": census, "seats": [plain(s) for s in seats]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--ratings")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    ratings = {}
    if args.ratings:
        for e in json.load(open(args.ratings, encoding="utf-8")):
            ratings[int(e["id"])] = {int(a["seat"]): a["before"] for a in e["agents"]}
    paths = sorted(glob.glob(os.path.join(args.src, "*.json.gz")))
    done = set()
    if os.path.exists(args.out):
        with open(args.out, encoding="utf-8") as fh:
            done = {json.loads(line).get("episode") for line in fh}
    todo = [p for p in paths if int(os.path.basename(p).split(".")[0]) not in done]
    print("%d replays, %d already extracted, %d to go" % (len(paths), len(done), len(todo)))
    with ProcessPoolExecutor(max_workers=args.workers) as pool, open(args.out, "a", encoding="utf-8") as out:
        futs = {pool.submit(extract, p): p for p in todo}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                row = f.result()
            except Exception as exc:                      # reported, never dropped silently
                print("  %s: %s" % (os.path.basename(futs[f]), exc))
                continue
            row["ratings"] = ratings.get(int(row["episode"] or 0), {})
            out.write(json.dumps(row) + "\n")
            out.flush()
            if i % 10 == 0:
                print("  %d/%d" % (i, len(todo)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
