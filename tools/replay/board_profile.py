#!/usr/bin/env python3
"""What does an agent actually farm and sell? A board profile from one replay.

`behavioural_identity.py` answers *is this the same agent as one we have*. When the answer is
no — and for the current top of the board it often is — the next question is *what does it do
instead*, and that is this script. It reads one seat of one replay and reports the shape of the
season: crops planted, herd bought, crew size, land timing, units sold per good, the day each
good was first sold, and the realized price per unit.

Two readings that have already cost this project time, both encoded here:

* **Issued SELL orders are not filled sales.** A sell into an empty shed silently shorts, so a
  units column built from the action stream is an upper bound. It is still useful for comparing
  two agents on the *same* episode, which is what this is for, but do not read it as revenue.
* **Realized price is the posted price at the moment the order was issued**, so a large order's
  own market impact is not divided out. Treat the $/unit column as an upper bound too.

Positions are read from the tile grid, not inferred from actions, so a planting that silently
no-opped does not appear.

    python board_profile.py <replay.json> <seat> [<replay.json> <seat> ...]
"""
import json
import os
import sys
from collections import Counter, defaultdict

CROPS = ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY")
GOODS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
         "EGG", "MILK", "WOOL", "FERTILIZER")


def profile(path, seat):
    replay = json.load(open(path, encoding="utf-8"))
    steps = replay["steps"]
    names = (replay.get("info") or {}).get("TeamNames") or []
    rewards = replay.get("rewards") or []

    plants = set()
    animals = Counter()
    hires = 0
    hands_by_day = {}
    land_days = []
    prev_quads = 1
    sold = Counter()
    revenue = defaultdict(float)
    first_sale = {}

    for turn, step in enumerate(steps):
        obs = step[seat].get("observation") or {}
        farms = obs.get("farms") or []
        prices = (obs.get("market") or {}).get("prices") or {}

        if len(farms) > seat:
            farm = farms[seat]
            day = turn // 24
            hands_by_day[day] = max(hands_by_day.get(day, 0), len(farm.get("hands") or []))
            quads = len(farm.get("unlocked_quadrants") or [])
            if quads > prev_quads:
                land_days.append(day)
                prev_quads = quads
            for y, row in enumerate(farm.get("tiles") or []):
                for x, cell in enumerate(row):
                    if isinstance(cell, dict) and cell.get("kind") == "PLANT":
                        plants.add((y, x, cell.get("crop"), cell.get("planted_day")))

        action = step[seat].get("action")
        if not isinstance(action, dict):
            continue
        for order in (action.get("market") or []):
            if not (isinstance(order, list) and order):
                continue
            if order[0] == "HIRE":
                hires += 1
            elif order[0] == "BUY_ANIMAL" and len(order) > 1:
                animals[order[1]] += int(order[2]) if len(order) > 2 else 1
            elif order[0] == "SELL" and len(order) > 2:
                good, n = order[1], int(order[2])
                sold[good] += n
                revenue[good] += float(prices.get(good, 0) or 0) * n
                first_sale.setdefault(good, turn // 24)

    crops = Counter(c for _, _, c, _ in plants)
    return {
        "team": names[seat] if seat < len(names) else "?",
        "bank": float(rewards[seat] or 0) if seat < len(rewards) else 0.0,
        "crops": crops, "animals": animals, "hires": hires,
        "crew_mean": sum(hands_by_day.values()) / max(1, len(hands_by_day)),
        "crew_peak": max(hands_by_day.values()) if hands_by_day else 0,
        "land_days": land_days, "sold": sold, "revenue": revenue,
        "first_sale": first_sale,
    }


def show(rows):
    head = "%-24s%11s%8s%8s%8s%8s%7s%7s%9s%8s" % (
        "team", "bank", "WHEAT", "CARROT", "MELON", "STRAW", "COW", "SHEEP", "crew", "land")
    print(head)
    print("-" * len(head))
    for r in rows:
        print("%-24s%11s%8d%8d%8d%8d%7d%7d%5.1f/%2d%8s"
              % (r["team"].encode("ascii", "replace").decode()[:22],
                 format(r["bank"], ",.0f"),
                 r["crops"].get("WHEAT", 0), r["crops"].get("CARROT", 0),
                 r["crops"].get("MELON", 0), r["crops"].get("STRAWBERRY", 0),
                 r["animals"].get("COW", 0), r["animals"].get("SHEEP", 0),
                 r["crew_mean"], r["crew_peak"],
                 ",".join(str(d) for d in r["land_days"]) or "-"))

    print("\nfirst sale day per good")
    head2 = "%-24s" % "team" + "".join("%7s" % g[:6] for g in GOODS)
    print(head2)
    print("-" * len(head2))
    for r in rows:
        line = "%-24s" % r["team"].encode("ascii", "replace").decode()[:22]
        for g in GOODS:
            line += "%7s" % r["first_sale"].get(g, "-")
        print(line)

    print("\nrealized $/unit (upper bound -- posted price at order time)")
    print(head2)
    print("-" * len(head2))
    for r in rows:
        line = "%-24s" % r["team"].encode("ascii", "replace").decode()[:22]
        for g in GOODS:
            n = r["sold"].get(g, 0)
            line += "%7s" % (("%.0f" % (r["revenue"][g] / n)) if n else "-")
        print(line)


def main():
    args = sys.argv[1:]
    if len(args) < 2 or len(args) % 2:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    rows = []
    for i in range(0, len(args), 2):
        path, seat = args[i], int(args[i + 1])
        if not os.path.exists(path):
            print("missing: %s" % path)
            continue
        rows.append(profile(path, seat))
    show(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
