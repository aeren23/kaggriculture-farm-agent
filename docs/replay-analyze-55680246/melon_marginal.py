#!/usr/bin/env python3
"""Marginal economics of our melon block: what does the Nth melon unit actually fetch?

⚠ **SUPERSEDED 2026-08-24 for any decision about the melon block** — see
`docs/plans/step5-w3-melon-block-analysis.md` §1. Two problems, both found while scoping
W-3, both biasing the numbers below downward:

1. `env.steps[t][agent]["observation"]` reflects the state AFTER that index's action, so
   the `price` recorded here for each SELL is the price *after* that sale already pushed
   it down. Melon's glut curve is the steepest in the game (`sq`/3.60), so the bias is
   worst at exactly the high-volume turns the "marginal units are worthless" reading
   rested on: **+4.5% on total gross, up to +7.7% in the 80-100u band**.
2. Even corrected, a quoted price is not realized revenue — the engine walks the price
   down unit by unit *inside* one order. `agent/market.py::cumulative_sell_revenue`
   reproduces that walk exactly and is what the superseding analysis uses.

Separately, these are **contested live games**; they do not describe the melon block in
isolation (uncontested it is worth $26,458 against $15,765 contested, a 1.7x swing driven
entirely by the opponent). The per-turn/per-band *shape* below is still a real
observation about live play. The absolute per-unit figures should not be reused.


CLAUDE.md records melon season absorption as ~70 units at `townCenterSellInterval = 24`
(the live setting, confirmed 83/83 in these replays) while we sell a fixed 120 units in
every game. That is a rule-9 question -- a quantity claim used at a different quantity --
so this measures the realized price unit by unit instead of assuming either figure.

Emits `melon_marginal.csv`: one row per (episode, seat, sell event) with the market price
in force, the cumulative units that seat had already sold, and the episode's outcome.
"""
import csv
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
RAW = os.path.join(REPO, "replays", "submission-55680246", "replays_raw")
OUT = os.path.join(HERE, "melon_marginal.csv")

OUR_NAME_FRAGMENT = "ali eren"
TURNS_PER_DAY = 24
PRODUCT = "MELON"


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
        our_seat = hits[0]
        result = ""
        if len(rewards) == 2:
            result = ("win" if rewards[our_seat] > rewards[1 - our_seat]
                      else "loss" if rewards[our_seat] < rewards[1 - our_seat]
                      else "tie")

        for seat in (0, 1):
            cumulative = 0
            for turn, step in enumerate(steps):
                action = step[seat].get("action") or {}
                for order in (action.get("market") or []):
                    if (not isinstance(order, list) or len(order) < 3
                            or order[0] != "SELL" or str(order[1]) != PRODUCT):
                        continue
                    try:
                        units = int(order[2])
                    except (TypeError, ValueError):
                        continue
                    if units <= 0:
                        continue
                    market = step[0]["observation"]["market"]
                    rows.append({
                        "episode_id": episode_id,
                        "seat": seat,
                        "is_ours": int(seat == our_seat),
                        "result": result,
                        "turn": turn,
                        "day": turn // TURNS_PER_DAY,
                        "units": units,
                        "cum_units_before": cumulative,
                        "price": market["prices"].get(PRODUCT),
                        "market_inventory": market["inventory"].get(PRODUCT),
                    })
                    cumulative += units
        del replay
        if n % 20 == 0:
            print(f"  parsed {n}/{len(files)}")

    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"melon_marginal.csv: {len(rows)} rows")


if __name__ == "__main__":
    main()
