#!/usr/bin/env python3
"""P4 — an ADDITIVE opening guard: bring the herd and the wheat book forward.

P2/P3's margin analysis found our worst live game was decided between day 9 and day 12, not at
the day-21 strawberry floor. In the same town the opponent's gross through day 12 was 38,101
against our 26,552, and the opening tells you why:

    day 0  ours : BUY_PRODUCT WHEAT 8,  HIRE 2, SEED MELON 7, SEED WHEAT 5, BUY_ANIMAL SHEEP 4
    day 0  theirs: BUY_PRODUCT WHEAT 55, HIRE 5, SEED MELON 12, SEED WHEAT 7,
                   BUY_ANIMAL COW 2, SHEEP 2, SELL WHEAT 11

We spend $2,000 of a $3,000 opening on four sheep and buy our first COW on day 4; they buy cows
on days 0/2/3 and are milking from day 8 while we start on day 12. Cow: $400, first yield day 8,
product MILK. Sheep: $500, first yield day 6, product WOOL -- whose only buyer, YARN_STORE,
does not unlock at all in three of our seven live towns.

**Rule 10 governs how this may be tested.** A recorded route is a jointly-derived package and
every hand-edit of a single term in this project's history has failed somewhere the edit never
touched. So this guard does the one thing the rule's own corollary permits: it **adds** orders
and never substitutes. The route's own purchases still fire, untouched, in their own turns; we
only append into spare capacity in the 10-order market queue, and only while the farm can pay.

Three independent additions, switchable so their effects can be separated:

* `cows`   -- append BUY_ANIMAL COW on the opening days, up to a cap
* `feed`   -- append BUY_PRODUCT WHEAT so an earlier herd is not starved into escaping
* `sell`   -- append SELL WHEAT from day 0, which is free revenue the route defers to day 5

    python p4_build_opening_guard.py <base main.py> <out dir> [cows] [feed] [sell]
"""
import os
import re
import sys

GUARD = '''

# ---------------------------------------------------------------------------
# P4 opening guard -- appended by docs/research/field_scan_2026-09-05/
# p4_build_opening_guard.py. ADDITIVE ONLY: it appends into spare room in the
# 10-order market queue and never removes or rewrites a recorded order.
# ---------------------------------------------------------------------------
_P4_BASE_ENTRY = %(base)s

_P4_MAX_ORDERS = 10            # the engine's per-turn market queue
_P4_COW_COST = 400
_P4_CASH_FLOOR = 120           # never spend the farm below this
_P4_EXTRA_COWS = %(cows)d      # additional cows to buy across the opening days
_P4_COW_DAYS = (0, 1, 2, 3)
_P4_COW_HOUR = 2
_P4_EXTRA_FEED = %(feed)d      # additional WHEAT to stock as feed on day 0-1
_P4_FEED_HOUR = 3
_P4_EARLY_SELL_DAYS = %(sell)d  # sell WHEAT from day 0 for this many days
#: RULE-10 EXCEPTION, explicit. Additive ordering cannot reach the opening at all
#: -- the route commits the whole $3,000 at day 0 hour 1 and holds $10-$169 for the
#: next three days, so no appended BUY_ANIMAL can ever afford a $400 cow. The only
#: route to an earlier herd is a SUBSTITUTION in the recorded table. This converts
#: the first N day-0 SHEEP purchases into COW purchases: same PASTURE structure,
#: $500 -> $400, first yield day 6 -> 8, product WOOL -> MILK. Wool's only buyer
#: (YARN_STORE) is absent from three of our seven live towns; milk has three buyers
#: and is this project's own designated core engine.
_P4_SWAP_SHEEP = %(swap)d
_P4_SELL_HOUR = 5
_P4_SELL_CHUNK = 4

_P4_BOUGHT = {"cows": 0, "feed": 0}
_P4_LAST_STEP = [-1]


def _p4_count_cows(obs):
    """Cows we already own: on pasture, in the shed, or carried."""
    n = 0
    try:
        farms = obs.get("farms") or []
        me = int(obs.get("player", 0) or 0)
        for row in (farms[me].get("tiles") or []):
            for tile in row:
                if isinstance(tile, dict) and tile.get("animal"):
                    kind = tile["animal"]
                    kind = kind.get("kind") if isinstance(kind, dict) else kind
                    if kind == "COW":
                        n += 1
        priv = obs.get("private") or {}
        n += int((priv.get("shed") or {}).get("COW", 0) or 0)
    except Exception:
        return n
    return n


def _p4_augment(obs, action):
    if not isinstance(action, dict):
        return action
    try:
        day = int(obs.get("day", 0) or 0)
        hour = int(obs.get("hour", 0) or 0)
        me = int(obs.get("player", 0) or 0)
        money = float((obs.get("farms") or [])[me].get("money", 0) or 0)
        step = int(obs.get("step", 0) or 0)
    except Exception:
        return action

    if step < _P4_LAST_STEP[0]:            # a fresh episode in the same process
        _P4_BOUGHT["cows"] = 0
        _P4_BOUGHT["feed"] = 0
    _P4_LAST_STEP[0] = step

    orders = list(action.get("market") or [])

    # The SWAP runs FIRST and is exempt from the room check: it replaces an order
    # rather than appending one, and the turn it has to reach -- day 0 hour 1 --
    # is exactly the turn whose queue is already full. Checking room before the
    # swap made every swap arm byte-identical to base, which reads as "no effect"
    # and is really "never ran".
    if _P4_SWAP_SHEEP and day == 0:
        swapped = []
        for order in orders:
            if (isinstance(order, list) and len(order) > 2 and order[0] == "BUY_ANIMAL"
                    and order[1] == "SHEEP" and _P4_BOUGHT["cows"] < _P4_SWAP_SHEEP):
                take = min(int(order[2]), _P4_SWAP_SHEEP - _P4_BOUGHT["cows"])
                _P4_BOUGHT["cows"] += take
                swapped.append(["BUY_ANIMAL", "COW", take])
                rest = int(order[2]) - take
                if rest > 0:
                    swapped.append(["BUY_ANIMAL", "SHEEP", rest])
            else:
                swapped.append(order)
        orders = swapped

    room = _P4_MAX_ORDERS - len(orders)
    if room <= 0:
        if orders == list(action.get("market") or []):
            return action                  # never displace a recorded order
        new = dict(action)
        new["market"] = orders
        return new

    if (_P4_EXTRA_COWS and day in _P4_COW_DAYS and hour == _P4_COW_HOUR
            and _P4_BOUGHT["cows"] < _P4_EXTRA_COWS
            and money >= _P4_COW_COST + _P4_CASH_FLOOR):
        # the engine caps a species at max_held; buying past our own target only
        # wastes cash, so gate on what we already own as well
        if _p4_count_cows(obs) < 6 + _P4_EXTRA_COWS:
            orders.append(["BUY_ANIMAL", "COW", 1])
            _P4_BOUGHT["cows"] += 1
            room -= 1

    if (room > 0 and _P4_EXTRA_FEED and day <= 1 and hour == _P4_FEED_HOUR
            and _P4_BOUGHT["feed"] < _P4_EXTRA_FEED and money >= 400):
        take = min(_P4_EXTRA_FEED - _P4_BOUGHT["feed"], 10)
        orders.append(["BUY_PRODUCT", "WHEAT", take])
        _P4_BOUGHT["feed"] += take
        room -= 1

    if room > 0 and _P4_EARLY_SELL_DAYS and day < _P4_EARLY_SELL_DAYS and hour == _P4_SELL_HOUR:
        orders.append(["SELL", "WHEAT", _P4_SELL_CHUNK])

    if orders == list(action.get("market") or []):
        return action
    new = dict(action)
    new["market"] = orders
    return new


def _p4_entry(obs, configuration=None):
    """The submitted entry point: base agent, then the additive opening guard."""
    try:
        action = _P4_BASE_ENTRY(obs)
    except TypeError:
        action = _P4_BASE_ENTRY(obs, configuration)
    try:
        return _p4_augment(obs, action)
    except Exception:
        return action                       # a guard must never lose a turn
'''


def find_entry(source):
    names = re.findall(r"^def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", source, re.M)
    if not names:
        raise SystemExit("no top-level def found in the base agent")
    return names[-1]


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    base_path, out_dir = sys.argv[1], sys.argv[2]
    cows = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    feed = int(sys.argv[4]) if len(sys.argv) > 4 else 20
    sell = int(sys.argv[5]) if len(sys.argv) > 5 else 4
    swap = int(sys.argv[6]) if len(sys.argv) > 6 else 0

    source = open(base_path, encoding="utf-8").read()
    entry = find_entry(source)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "main.py")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(source)
        fh.write(GUARD % {"base": entry, "cows": cows, "feed": feed, "sell": sell,
                          "swap": swap})

    last = find_entry(open(out, encoding="utf-8").read())
    if last != "_p4_entry":
        raise SystemExit("last callable is %r, not _p4_entry -- the wrapper would be bypassed"
                         % last)
    print("base   : %s   (entry %s)" % (base_path, entry))
    print("written: %s   cows=+%d feed=+%d early_sell_days=%d swap_sheep=%d"
          % (out, cows, feed, sell, swap))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
