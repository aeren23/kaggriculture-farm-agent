#!/usr/bin/env python3
"""P3a — build a headroom-gated variant of a base agent, without touching its route.

P1 found that we keep selling a good after its price has already collapsed: 239 strawberry and
139 milk units sold at $1 in our worst live episode, 0 in our best. It also found the exact
condition, and that it is the engine's own documented one -- market inventory caps at +62
(strawberry) / +76 (milk) / +59 (wool) above baseline, and the price is $1 from there on.

The obvious guard would read `obs["town"]["unlocked_shops"]` and condition on the buyer count,
since that is what P1 measured (+0.661 with bank). **The inventory reading is strictly better
for a selling decision**: the draw only matters because it sets the drain, and current inventory
is the integrated result of the draw AND both players' supply so far. The shop count is the
earlier signal and belongs to an allocation policy (P3b), not to this one.

So the guard is small and purely subtractive on the market channel:

* clamp each of our SELL orders to the headroom remaining under that good's threshold, so we
  sell right up to the cliff and never over it;
* never touch WHEAT or EGG -- their curves are effectively flat and cannot be crashed;
* release everything from `DUMP_DAY`, because unsold inventory scores exactly zero;
* release everything when our own shed is near `shedCapacity`, because the end-of-day transfer
  silently discards the overflow -- withholding a sale must never cost us the goods.

Nothing about the route, the plantings, the herd or the hire curve is altered, which keeps this
inside the only layer whose edits have ever survived measurement in this project.

    python p3_build_headroom_guard.py <base main.py> <output dir> [margin] [dump_day]
"""
import os
import re
import sys

GUARD = '''

# ---------------------------------------------------------------------------
# P3a headroom guard -- appended by docs/research/field_scan_2026-09-05/
# p3_build_headroom_guard.py. Additive only: it clamps our own SELL quantities
# to the market headroom under each good's standing-oversupply threshold, and
# releases unconditionally at the endgame or when our shed is nearly full.
# ---------------------------------------------------------------------------
_P3_BASE_ENTRY = %(base)s

#: units of standing oversupply above the market baseline at which the price
#: reaches the $1 floor. Verified against seven live replays in
#: docs/analyzes/p1-the-shop-draw-is-the-variance-2026-09-07.md -- inventory
#: caps at exactly these values and the price is $1 from there.
_P3_THRESHOLD = {"STRAWBERRY": 62, "MILK": 76, "WOOL": 59, "MELON": 158,
                 "TOMATO": 529, "CARROT": 842}
_P3_BASELINE = 10000
_P3_MARGIN = %(margin)d        # stop this many units short of the cliff
_P3_DUMP_DAY = %(dump_day)d    # from here, sell everything: unsold scores zero
_P3_SHED_CAP = 100
_P3_SHED_RELEASE = 82          # shed this full -> stop withholding, overflow is discarded


def _p3_shed_total(obs):
    shed = (obs.get("private") or {}).get("shed") or {}
    try:
        return sum(int(v or 0) for v in shed.values())
    except Exception:
        return 0


def _p3_clamp(obs, action):
    """Clamp our SELL orders to the remaining headroom under each threshold."""
    if not isinstance(action, dict):
        return action
    orders = action.get("market")
    if not orders:
        return action
    try:
        day = int(obs.get("day", 0) or 0)
    except Exception:
        return action
    if day >= _P3_DUMP_DAY or _p3_shed_total(obs) >= _P3_SHED_RELEASE:
        return action

    inventory = ((obs.get("market") or {}).get("inventory") or {})
    out = []
    for order in orders:
        if not (isinstance(order, list) and len(order) > 2 and order[0] == "SELL"):
            out.append(order)
            continue
        good = order[1]
        cap = _P3_THRESHOLD.get(good)
        if cap is None:                     # WHEAT, EGG, FERTILIZER: no crashable curve
            out.append(order)
            continue
        try:
            excess = float(inventory.get(good, _P3_BASELINE) or _P3_BASELINE) - _P3_BASELINE
            want = int(order[2])
        except (TypeError, ValueError):
            out.append(order)
            continue
        headroom = int(cap - _P3_MARGIN - excess)
        if headroom >= want:
            out.append(order)
        elif headroom > 0:
            out.append([order[0], good, headroom] + list(order[3:]))
        # headroom <= 0: drop the order entirely, the next unit clears at $1

    new = dict(action)
    new["market"] = out
    return new


def _p3_entry(obs, configuration=None):
    """The submitted entry point: base agent, then the headroom clamp."""
    try:
        action = _P3_BASE_ENTRY(obs)
    except TypeError:
        action = _P3_BASE_ENTRY(obs, configuration)
    try:
        return _p3_clamp(obs, action)
    except Exception:
        return action                        # a guard must never lose a turn
'''


def find_entry(source):
    """The last top-level `def` is what `get_last_callable` will pick from the base."""
    names = re.findall(r"^def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", source, re.M)
    if not names:
        raise SystemExit("no top-level def found in the base agent")
    return names[-1]


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    base_path, out_dir = sys.argv[1], sys.argv[2]
    margin = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    dump_day = int(sys.argv[4]) if len(sys.argv) > 4 else 28

    source = open(base_path, encoding="utf-8").read()
    entry = find_entry(source)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "main.py")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(source)
        fh.write(GUARD % {"base": entry, "margin": margin, "dump_day": dump_day})

    written = open(out, encoding="utf-8").read()
    last = find_entry(written)
    if last != "_p3_entry":
        raise SystemExit("last callable is %r, not _p3_entry -- the wrapper would be bypassed"
                         % last)
    print("base   : %s   (entry %s)" % (base_path, entry))
    print("written: %s   margin=%d dump_day=%d" % (out, margin, dump_day))
    print("last top-level def is _p3_entry -- the wrapper will be the one Kaggle calls")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
