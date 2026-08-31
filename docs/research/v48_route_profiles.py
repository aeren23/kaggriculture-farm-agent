#!/usr/bin/env python3
"""Do v48's six routes differ on an axis our day-8 opponent classifier can inform?

The proposal was to feed our opponent classifier into `v48.fast_route_router`, which picks
among six routes at steps 88 / 120 / 153 / 185 / 216 (step 216 is day 9, and the classifier
is 99% accurate at day 8) using only `town.unlocked_shops` -- the town, never the opponent.

**This is the precondition check, run before building anything.** Our classifier reports the
opponent's MELON bucket. `agent_v48/README.md` profiles all six routes at melon 11, which
would make the classifier's output useless for choosing among them. If the routes really are
identical on melon and differ only in shop-targeting, the idea dies here in an hour instead
of consuming three weeks.

Routes are decoded as DATA ONLY -- `json.loads(zlib.decompress(b85decode(...)))` on the
`_V48_ROUTES` literal. Nothing from the adopted package is executed, imported or modified.
"""
import base64
import json
import os
import zlib
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
V48 = os.path.join(REPO, "agent_v48", "main.py")
CROPS = ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY")
ANIMALS = ("COW", "SHEEP", "GOOSE", "CHICKEN", "PIG")
DIVERGENCE = (88, 120, 153, 185, 216)


def extract_routes():
    """Pull the `_V48_ROUTES` blob out of the source and decode it as data.

    The payload is split across hundreds of short quoted chunks joined by implicit
    concatenation, with an extra `(` between `b85decode(` and the first literal. Both are
    defects `scan_all_routes.py` had to be fixed for, and taking only the first literal
    yields a truncated stream that zlib rejects with Error -5. So every string literal
    between `b85decode(` and its matching close paren is collected and joined.
    """
    src = open(V48, encoding="utf-8").read()
    idx = src.index("_V48_ROUTES")
    i = src.index("b85decode(", idx) + len("b85decode(")
    depth = 1
    chunks = []
    while i < len(src) and depth:
        ch = src[i]
        if ch == "'" or ch == '"':
            j = i + 1
            while j < len(src) and src[j] != ch:
                j += 2 if src[j] == "\\" else 1
            chunks.append(src[i + 1:j])
            i = j + 1
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        i += 1
    blob = "".join(chunks)
    print("joined %d string literals, %d chars of payload" % (len(chunks), len(blob)))
    return json.loads(zlib.decompress(base64.b85decode(blob)).decode("utf-8"))


def profile(table):
    """Plantings, herd purchases, land and hires from one recorded action table."""
    plants, animals = Counter(), Counter()
    lands, hires = [], 0
    for turn, step in enumerate(table):
        if not isinstance(step, dict):
            continue
        units = [step.get("farmer")] + list(step.get("hands") or [])
        for unit in units:
            if unit and len(unit) > 1 and unit[0] == "PLANT" and unit[1] in CROPS:
                plants[unit[1]] += 1
        for order in (step.get("market") or []):
            if not (isinstance(order, list) and order):
                continue
            if order[0] == "BUY_ANIMAL" and len(order) > 1:
                animals[order[1]] += int(order[2]) if len(order) > 2 else 1
            elif order[0] == "BUY_LAND":
                lands.append(turn // 24)
            elif order[0] == "HIRE":
                hires += 1
    return plants, animals, lands, hires


def main():
    routes = extract_routes()
    if isinstance(routes, dict):
        items = sorted(routes.items())
    else:
        items = [(str(i), r) for i, r in enumerate(routes)]
    print("decoded %d routes from _V48_ROUTES\n" % len(items))

    head = ("%-16s%7s%8s%8s%8s%8s%7s%7s%7s%8s"
            % ("route", "turns", "WHEAT", "CARROT", "MELON", "STRAW", "COW", "SHEEP", "hires",
               "land"))
    print(head)
    print("-" * len(head))
    profiles = {}
    for name, table in items:
        if not isinstance(table, list):
            print("%-16s (not an action list: %s)" % (name, type(table).__name__))
            continue
        plants, animals, lands, hires = profile(table)
        profiles[name] = plants
        print("%-16s%7d%8d%8d%8d%8d%7d%7d%7d%8s"
              % (name, len(table), plants.get("WHEAT", 0), plants.get("CARROT", 0),
                 plants.get("MELON", 0), plants.get("STRAWBERRY", 0),
                 animals.get("COW", 0), animals.get("SHEEP", 0), hires,
                 ",".join(str(d) for d in sorted(set(lands))) or "-"))

    if len(profiles) > 1:
        print("\n=== spread across routes, per crop ===")
        for crop in CROPS:
            vals = [p.get(crop, 0) for p in profiles.values()]
            lo, hi = min(vals), max(vals)
            verdict = "IDENTICAL" if lo == hi else "differs by %d" % (hi - lo)
            print("   %-11s min %3d  max %3d   %s" % (crop, lo, hi, verdict))

        print("\n=== where do the routes actually diverge? ===")
        names = [n for n, t in items if isinstance(t, list)]
        base = dict(items)[names[0]]
        for step in DIVERGENCE:
            distinct = set()
            for name in names:
                table = dict(items)[name]
                if step < len(table):
                    distinct.add(json.dumps(table[step], sort_keys=True))
            print("   step %3d (day %2d): %d distinct actions among %d routes"
                  % (step, step // 24, len(distinct), len(names)))

    print("\nThe classifier reports the opponent's MELON bucket. If MELON reads IDENTICAL")
    print("above, that output cannot inform this choice and the idea is dead here.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
