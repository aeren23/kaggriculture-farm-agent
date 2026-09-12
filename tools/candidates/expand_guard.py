#!/usr/bin/env python3
"""Additive late-game expansion: a fourth quadrant, a bigger crew, or both.

Measured 2026-09-12 against the three opponents currently beating us most heavily: two of
three buy a **fourth quadrant on day 12** and all three run a **bigger crew** (mean 8.7-10.4,
peak 11-14) than our build's 9.2/12. We buy land on days 6 and 11 only.

This project already measured a fourth quadrant at **-$3,987** — but on `agent_route`, and the
stated mechanism was *"the limit is not reachability, it is watering capacity"*. The builds now
beating us have more watering capacity, which is exactly development rule 9's case: a figure
measured under one configuration does not transfer to a decision under another. So it is
re-measured here rather than assumed dead or assumed alive.

**CORRECTED 2026-09-12 — why `ex_land12` actually lost, which is not what was written here.**
That arm (buy SE on day 12) lost 0-16, and the reading at the time was "the recorded route has
nothing scheduled on the new land". The real mechanism is worse and is the opposite of inert:
the package already owns a fourth-quadrant program (`_V219` in `router.py`) which buys SE
itself on day 18 and plants tomato, and `_v219_qualifies` requires
`set(unlocked_quadrants) == {'NW','NE','SW'}` at that moment. **Buying SE early disqualifies
it.** So the arm did not merely fail to help — it switched off a program that is worth real
money when it runs (live episode 107880717: $14,052 of tomato against the opponent's $3,223).
Measure the gates with `v219_gate_probe.py` before touching land timing again.

**This is additive and therefore rule-10-legal.** Rule 10 permits the guard layer to *add*
behaviour and never to substitute; nothing recorded is removed or rewritten. Orders are only
appended into spare room in the 10-order market queue, and only while the farm can pay — our
build holds $15,000-17,000 across day 12 with most hours carrying 0-2 orders, so both fit.

    python expand_guard.py <base main.py> <out dir> <land_day|0> <extra_hires_per_day|0>
"""
import os
import re
import shutil
import sys

GUARD = '''

# ---------------------------------------------------------------------------
# Additive expansion guard -- appended by tools/candidates/expand_guard.py.
# ADD-ONLY: appends into spare room in the 10-order market queue and never
# removes or rewrites a recorded order. See the module docstring for why a
# fourth quadrant is re-measured here despite an earlier -$3,987 result.
# ---------------------------------------------------------------------------
_EX_BASE_ENTRY = %(base)s

_EX_MAX_ORDERS = 10
_EX_LAND_DAY = %(land_day)d        # 0 disables; the day to start trying BUY_LAND
_EX_LAND_RETRY_DAYS = 4            # keep trying: one turn's cash may be committed
_EX_LAND_HOUR = 6
_EX_LAND_COST = 4000
_EX_LAND_FLOOR = 3000              # keep this much working capital after the buy
_EX_EXTRA_HIRES = %(hires)d        # extra HIRE orders per day, 0 disables
_EX_HIRE_FROM_DAY = 6
_EX_HIRE_HOUR = 2

_EX_BOUGHT_LAND = [False]
_EX_LAST_STEP = [-1]


def _ex_quadrants(obs, seat):
    try:
        return len((obs.get("farms") or [])[seat].get("unlocked_quadrants") or [])
    except Exception:
        return 0


def _ex_augment(obs, action):
    if not isinstance(action, dict):
        return action
    try:
        day = int(obs.get("day", 0) or 0)
        hour = int(obs.get("hour", 0) or 0)
        seat = int(obs.get("player", 0) or 0)
        money = float((obs.get("farms") or [])[seat].get("money", 0) or 0)
        step = int(obs.get("step", 0) or 0)
    except Exception:
        return action

    if step < _EX_LAST_STEP[0]:            # a fresh episode in the same process
        _EX_BOUGHT_LAND[0] = False
    _EX_LAST_STEP[0] = step

    orders = list(action.get("market") or [])
    room = _EX_MAX_ORDERS - len(orders)
    if room <= 0:
        return action                      # never displace a recorded order

    if (_EX_LAND_DAY and not _EX_BOUGHT_LAND[0]
            and _EX_LAND_DAY <= day < _EX_LAND_DAY + _EX_LAND_RETRY_DAYS
            and hour == _EX_LAND_HOUR
            and money >= _EX_LAND_COST + _EX_LAND_FLOOR):
        # the engine caps the board at four quadrants, so this can only fire once;
        # the flag keeps a retry from spending a second $4,000 on nothing
        if _ex_quadrants(obs, seat) < 4:
            orders.append(["BUY_LAND"])
            _EX_BOUGHT_LAND[0] = True
            room -= 1

    if room > 0 and _EX_EXTRA_HIRES and day >= _EX_HIRE_FROM_DAY and hour == _EX_HIRE_HOUR:
        for _ in range(min(_EX_EXTRA_HIRES, room)):
            orders.append(["HIRE"])

    if orders == list(action.get("market") or []):
        return action
    new = dict(action)
    new["market"] = orders
    return new


def _ex_entry(obs, configuration=None):
    """The submitted entry point: the package, plus additive expansion orders."""
    try:
        action = _EX_BASE_ENTRY(obs)
    except TypeError:
        action = _EX_BASE_ENTRY(obs, configuration)
    try:
        return _ex_augment(obs, action)
    except Exception:
        return action                      # a guard must never lose a turn
'''


def find_entry(source):
    names = re.findall(r"^def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", source, re.M)
    if not names:
        raise SystemExit("no top-level def found in the base agent")
    return names[-1]


def main():
    if len(sys.argv) < 5:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    base_path, out_dir = sys.argv[1], sys.argv[2]
    land_day, hires = int(sys.argv[3]), int(sys.argv[4])

    source = open(base_path, encoding="utf-8").read()
    entry = find_entry(source)
    os.makedirs(out_dir, exist_ok=True)

    src_dir = os.path.dirname(os.path.abspath(base_path))
    for name in os.listdir(src_dir):
        if name == "main.py" or name.startswith("__"):
            continue
        item = os.path.join(src_dir, name)
        if os.path.isfile(item):
            shutil.copy2(item, os.path.join(out_dir, name))
        elif os.path.isdir(item):
            shutil.copytree(item, os.path.join(out_dir, name), dirs_exist_ok=True)

    out = os.path.join(out_dir, "main.py")
    with open(out, "w", encoding="utf-8", newline="") as fh:
        fh.write(source)
        fh.write(GUARD % {"base": entry, "land_day": land_day, "hires": hires})

    if find_entry(open(out, encoding="utf-8").read()) != "_ex_entry":
        raise SystemExit("last callable is not _ex_entry -- the wrapper would be bypassed")
    print("written: %s   land_day=%s extra_hires=%d" % (out, land_day or "off", hires))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
