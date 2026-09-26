#!/usr/bin/env python3
"""Append a market-only layer to a chassis build (tetsu/v54 lineage) and write a new build.

Every layer here edits **market orders only** -- never a unit action and never route data (rule
10: a displaced hand silently no-ops everything recorded after it). Each is appended as one more
`agent()` wrapper, the same way the chassis itself is built, and swallows its own exceptions so
it can never cost a turn.

Layers (combine with commas):

  eager[:ITEMS[:DAY]]   Sell the steep-curve goods the moment they are in the shed. Near-mirror
                        losses (2026-09-23 live ledger) are decided by the opponent selling MILK /
                        WOOL / STRAWBERRY earlier and more often than tetsu_new's demand-preserving
                        timing does, at the same volumes. For each ITEM (default MILK+WOOL+
                        STRAWBERRY) from day DAY (default 0), the queue's SELL for that item is
                        raised to the whole projected shed stock, or added at the queue front
                        when a slot is free (never displacing a planned order).
  eager2:ITEM@DAY/RESERVE[+...]
                        Like eager, per item: from DAY, sell the projected shed stock minus RESERVE.
  params:NAME=VAL[+NAME=VAL...]
                        Re-assign module-level constants of the chassis after it is built (e.g.
                        the v9 RACE sale-reservation horizon V9_RACE_DEFAULT/MAX/MARGIN). Only
                        constants read at call time are affected; the builder refuses a NAME the
                        base does not define, so a typo cannot pass as a measured "no effect".
  v219:N                The chassis's own fourth-quadrant tomato program (`_V219`: buys SE on day
                        18, plants tomato with new hires) fires only when the town has >= 3
                        tomato shops. The top band grows 5-18 tomato tiles; our band grows none
                        (live tomato $150-300). Re-defines `_v219_qualifies` with N shops. Not
                        market-only: it enables a program the chassis already ships.
  seedcap[:DAY]         From day DAY (default 26), drop BUY_SEED orders for a crop while unplanted
                        seed of that crop is already in hand -- live games end with a median $160
                        of unplanted seed (top-10 teams: ~$0).

    python market_layers.py <base main.py> <out dir> <layer spec>
    e.g. python market_layers.py build/tetsu_new_submission.py build/L_eager eager
         python market_layers.py build/tetsu_new_submission.py build/L_eagerSW eager:STRAWBERRY+WOOL:10
"""
import os
import shutil
import sys

LAYER_EAGER = r'''

# ---------------------------------------------------------------------------------------------
# kaggriculture-farm-agent market layer: EAGER steep-curve selling (market orders only).
# Items: %(items)r, from day %(day)d. Raises the queue's SELL for each item to the whole projected
# shed stock (in place), or adds one at the queue front if a slot is free. Never touches unit
# actions, never reorders or displaces an order the chassis planned.
_EG_ITEMS = %(items)r
_EG_DAY = %(day)d
_EG_REPORT = {"raised": 0, "inserted": 0, "errors": 0}
# Kaggle runs the LAST callable in the file. Wrap exactly that (bases differ: `agent`,
# `final_price_guard`, `rescue_agent`, ...), under a new name that becomes the new last callable.
# The global `agent` is left alone: rebinding it could recurse through a base layer that calls
# `agent` by name at call time.
_EG_PARENT = [v for v in list(globals().values()) if callable(v)][-1]


def _eg_apply(observation, action):
    if not isinstance(action, dict):
        return action
    step = int(observation.get("step", 0))
    if step // 24 < _EG_DAY:
        return action
    stock = projected_shed(action, FarmView(observation))
    original = [list(o) for o in (action.get("market") or []) if isinstance(o, (list, tuple)) and o]
    work = [list(o) for o in original]
    added = []
    for item in _EG_ITEMS:
        have = int(stock.get(item, 0) or 0)
        if have <= 0:
            continue
        idx = [i for i, o in enumerate(work) if len(o) >= 3 and o[0] == "SELL" and o[1] == item]
        if idx:
            total = sum(int(work[i][2]) for i in idx)
            if total < have:
                # raise the first order in place so the item's queued total equals the stock
                work[idx[0]][2] = int(work[idx[0]][2]) + (have - total)
                _EG_REPORT["raised"] += 1
        else:
            added.append(["SELL", item, have])
    # new sells go to the queue front, but only into free slots: the engine truncates at 10 and a
    # purchase or hire the chassis planned must never be pushed out
    room = max(0, 10 - len(work))
    if added[:room]:
        _EG_REPORT["inserted"] += len(added[:room])
    merged = added[:room] + work
    return dict(action, market=merged) if merged != original else action


def _kfa_eager_entry(observation, configuration=None):
    action = _EG_PARENT(observation, configuration)
    try:
        action = _eg_apply(observation, action)
    except Exception:
        _EG_REPORT["errors"] += 1
    return action


_kfa_eager_entry.telemetry = _EG_REPORT
'''

LAYER_EAGER2 = r'''

# ---------------------------------------------------------------------------------------------
# kaggriculture-farm-agent market layer: EAGER2 (market orders only). Per item (first day, reserve):
# from that day, raise the queue's SELL so the item's queued total equals the projected shed stock
# MINUS the reserve (or add one at the queue front when a slot is free).
_E2_ITEMS = %(items)r
_E2_REPORT = {"raised": 0, "inserted": 0, "errors": 0}
_E2_PARENT = [v for v in list(globals().values()) if callable(v)][-1]


def _e2_apply(observation, action):
    if not isinstance(action, dict):
        return action
    day = int(observation.get("step", 0)) // 24
    stock = projected_shed(action, FarmView(observation))
    original = [list(o) for o in (action.get("market") or []) if isinstance(o, (list, tuple)) and o]
    work = [list(o) for o in original]
    added = []
    for item, (first, reserve) in _E2_ITEMS.items():
        if day < first:
            continue
        have = int(stock.get(item, 0) or 0) - int(reserve)
        if have <= 0:
            continue
        idx = [i for i, o in enumerate(work) if len(o) >= 3 and o[0] == "SELL" and o[1] == item]
        if idx:
            total = sum(int(work[i][2]) for i in idx)
            if total < have:
                work[idx[0]][2] = int(work[idx[0]][2]) + (have - total)
                _E2_REPORT["raised"] += 1
        else:
            added.append(["SELL", item, have])
    room = max(0, 10 - len(work))
    if added[:room]:
        _E2_REPORT["inserted"] += len(added[:room])
    merged = added[:room] + work
    return dict(action, market=merged) if merged != original else action


def _kfa_eager2_entry(observation, configuration=None):
    action = _E2_PARENT(observation, configuration)
    try:
        action = _e2_apply(observation, action)
    except Exception:
        _E2_REPORT["errors"] += 1
    return action


_kfa_eager2_entry.telemetry = _E2_REPORT
'''

LAYER_SEEDCAP = r'''

# ---------------------------------------------------------------------------------------------
# kaggriculture-farm-agent market layer: SEEDCAP (market orders only). From day %(day)d, drop a
# BUY_SEED order for a crop while unplanted seed of that crop is already in hand.
_SC_DAY = %(day)d
_SC_REPORT = {"dropped": 0, "errors": 0}
_SC_PARENT = [v for v in list(globals().values()) if callable(v)][-1]   # the real entry point


def _sc_apply(observation, action):
    if not isinstance(action, dict):
        return action
    if int(observation.get("step", 0)) // 24 < _SC_DAY:
        return action
    seeds = (observation.get("private") or {}).get("seeds") or {}
    units = [action.get("farmer")] + list(action.get("hands") or [])
    planting = {}
    for u in units:
        if isinstance(u, list) and len(u) >= 2 and u[0] == "PLANT":
            planting[u[1]] = planting.get(u[1], 0) + 1
    out, changed = [], False
    for o in action.get("market") or []:
        if isinstance(o, (list, tuple)) and len(o) >= 3 and o[0] == "BUY_SEED":
            spare = int(seeds.get(o[1], 0) or 0) - planting.get(o[1], 0)
            if spare > 0:
                _SC_REPORT["dropped"] += 1
                changed = True
                continue
        out.append(o)
    return dict(action, market=out) if changed else action


def _kfa_seedcap_entry(observation, configuration=None):
    action = _SC_PARENT(observation, configuration)
    try:
        action = _sc_apply(observation, action)
    except Exception:
        _SC_REPORT["errors"] += 1
    return action


_kfa_seedcap_entry.telemetry = _SC_REPORT
'''


def build(base, out_dir, spec):
    src = open(base, encoding="utf-8").read()
    if "def projected_shed" not in src or "class FarmView" not in src:
        raise SystemExit("base does not expose projected_shed/FarmView -- not a tetsu/v54-lineage chassis")
    for part in spec.split(","):
        bits = part.split(":")
        name = bits[0]
        if name == "eager":
            items = tuple((bits[1] if len(bits) > 1 and bits[1] else "MILK+WOOL+STRAWBERRY").split("+"))
            day = int(bits[2]) if len(bits) > 2 else 0
            src += LAYER_EAGER % {"items": items, "day": day}
        elif name == "eager2":
            items = {}
            for it in (bits[1] if len(bits) > 1 else "").split("+"):
                if not it:
                    continue
                item, rest = it.split("@")
                first, reserve = rest.split("/")
                items[item] = (int(first), int(reserve))
            src += LAYER_EAGER2 % {"items": items}
        elif name == "params":
            assigns = []
            for kv in (bits[1] if len(bits) > 1 else "").split("+"):
                if not kv:
                    continue
                key, val = kv.split("=", 1)
                if ("\n%s = " % key) not in src and ("\n%s=" % key) not in src:
                    raise SystemExit("base does not define %s -- refusing to build" % key)
                assigns.append("%s = %s" % (key, val))
            src += "\n\n# kaggriculture-farm-agent parameter layer\n" + "\n".join(assigns) + "\n"
        elif name == "v219":
            need = int(bits[1])
            start = src.index("def _v219_qualifies(obs, native):")
            end = src.index("\ndef _v219_walk", start)
            body = src[start:end]
            if "< 3:" not in body:
                raise SystemExit("v219 gate line not found -- refusing to build")
            src += ("\n\n# kaggriculture-farm-agent v219 gate layer: %d tomato shops\n" % need
                    + body.replace("< 3:", "< %d:" % need) + "\n")
        elif name == "seedcap":
            day = int(bits[1]) if len(bits) > 1 else 26
            src += LAYER_SEEDCAP % {"day": day}
        else:
            raise SystemExit("unknown layer %r" % name)
    os.makedirs(out_dir, exist_ok=True)
    base_dir = os.path.dirname(os.path.abspath(base))
    # a directory build (<dir>/main.py) may load data files next to it; a single-file build
    # (e.g. build/tetsu_new_submission.py) must not drag its whole parent directory along
    siblings = os.listdir(base_dir) if os.path.basename(base) == "main.py" else []
    for f in siblings:
        # carry data files a directory build may load at runtime (never other agents' main.py)
        if f != os.path.basename(base) and os.path.isfile(os.path.join(base_dir, f)) and \
                f.endswith((".json", ".txt", ".bin", ".gz", ".pkl")):
            shutil.copy2(os.path.join(base_dir, f), os.path.join(out_dir, f))
    with open(os.path.join(out_dir, "main.py"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(src)
    return os.path.join(out_dir, "main.py")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    print(build(sys.argv[1], sys.argv[2], sys.argv[3]))
