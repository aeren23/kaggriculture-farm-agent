#!/usr/bin/env python3
"""What does each seat leave on the table at the buzzer?

`reward = farms[player]["money"]`, so **unsold stock scores exactly zero** and a tile still
growing on day 29 is capital that never converted. Both players face a forced liquidation, and
the one who starts it late sells into the other's dump -- or does not sell at all.

This audits the last week of a replay from the side that cannot be overstated: **money deltas**.
Per-product attribution breaks down at the end of a season precisely because liquidation bundles
several goods into one turn, which is what makes a single-product revenue curve look like it
stops days before the selling actually does. Daily money movement has no such blind spot.

Reported per seat:

* money gained per day over the closing days, and the day the earning actually stops;
* what is still in the shed at the final step, valued at the final posted price -- an **upper
  bound**, since liquidating it would walk the price down its own glut curve;
* what is still standing on the board: plants that never yielded, and animals still held.

Step alignment is the one measured in `money_ledger.py`: `steps[t]["observation"]` is the state
AFTER `steps[t]["action"]`, so a day's earnings are `money[day_end] - money[day_start]`.

    python endgame_audit.py <replay.json> [more replays...] [--days N]
"""
import json
import os
import sys
from collections import Counter

TURNS_PER_DAY = 24
GOODS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
         "EGG", "MILK", "WOOL", "FERTILIZER")


def audit(replay, seat, tail_days):
    steps = replay["steps"]
    last = len(steps) - 1

    def money(t):
        return float(steps[t][0]["observation"]["farms"][seat]["money"])

    total_days = (len(steps) + TURNS_PER_DAY - 1) // TURNS_PER_DAY
    daily = []
    for day in range(max(0, total_days - tail_days), total_days):
        start = min(day * TURNS_PER_DAY, last)
        end = min((day + 1) * TURNS_PER_DAY - 1, last)
        daily.append((day, money(end) - money(start)))

    # the last day on which this seat earned anything at all
    stopped = None
    for day in range(total_days - 1, -1, -1):
        start = min(day * TURNS_PER_DAY, last)
        end = min((day + 1) * TURNS_PER_DAY - 1, last)
        if money(end) - money(start) > 0.5:
            stopped = day
            break

    obs = steps[last][seat].get("observation") or {}
    shed = dict((obs.get("private") or {}).get("shed") or {})
    inventories = (obs.get("private") or {}).get("inventories") or []
    held = Counter()
    for inv in inventories:
        for k, v in (inv or {}).items():
            held[k] += int(v or 0)

    prices = ((steps[last][0]["observation"].get("market") or {}).get("prices") or {})
    stranded = {k: int(v or 0) for k, v in shed.items() if int(v or 0) > 0 and k in GOODS}
    for k, v in held.items():
        if k in GOODS and v:
            stranded[k] = stranded.get(k, 0) + v
    stranded_value = sum(n * float(prices.get(g, 0) or 0) for g, n in stranded.items())

    farm = steps[last][0]["observation"]["farms"][seat]
    standing = Counter()
    animals = Counter()
    for row in farm.get("tiles") or []:
        for cell in row:
            if not isinstance(cell, dict):
                continue
            if cell.get("kind") == "PLANT":
                standing[cell.get("crop")] += 1
            if "animal" in cell:
                animals[cell.get("animal")] += 1

    return {"daily": daily, "stopped": stopped, "final": money(last),
            "stranded": stranded, "stranded_value": stranded_value,
            "standing": standing, "animals": animals}


def main():
    argv = sys.argv[1:]
    tail = 8
    paths = []
    i = 0
    while i < len(argv):
        if argv[i] == "--days" and i + 1 < len(argv):
            tail = int(argv[i + 1])
            i += 2
            continue
        paths.append(argv[i])
        i += 1
    if not paths:
        raise SystemExit(__doc__.strip().splitlines()[-1])

    for path in paths:
        replay = json.load(open(path, encoding="utf-8"))
        names = [str(n) for n in ((replay.get("info") or {}).get("TeamNames")
                                  or ["seat0", "seat1"])]
        a, b = audit(replay, 0, tail), audit(replay, 1, tail)

        print("\n=== %s ===" % os.path.basename(path))
        print("    %-26s %14s      %-26s %14s"
              % (names[0][:24], format(a["final"], ",.0f"),
                 names[1][:24], format(b["final"], ",.0f")))

        head = "    %-7s%16s%16s%16s" % ("day", names[0][:14], names[1][:14], "difference")
        print("\n" + head)
        print("    " + "-" * (len(head) - 4))
        for (day, x), (_, y) in zip(a["daily"], b["daily"]):
            print("    %-7s%16s%16s%16s"
                  % ("d%d" % day, format(x, "+,.0f"), format(y, "+,.0f"),
                     format(y - x, "+,.0f")))
        print("    %-7s%16s%16s" % ("stops", "d%s" % a["stopped"], "d%s" % b["stopped"]))

        print("\n    left unsold at the buzzer (scores zero; value is an upper bound)")
        for label, r in ((names[0][:24], a), (names[1][:24], b)):
            items = ", ".join("%s %d" % (g, n) for g, n in sorted(r["stranded"].items(),
                                                                 key=lambda kv: -kv[1]))
            print("      %-26s %10s   %s"
                  % (label, format(r["stranded_value"], ",.0f"), items or "nothing"))

        print("\n    still on the board at the buzzer")
        for label, r in ((names[0][:24], a), (names[1][:24], b)):
            print("      %-26s plants %-30s animals %s"
                  % (label,
                     ", ".join("%s %d" % (c, n) for c, n in r["standing"].most_common()) or "-",
                     ", ".join("%s %d" % (c, n) for c, n in r["animals"].most_common()) or "-"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
