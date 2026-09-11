#!/usr/bin/env python3
"""RULE-10 EXCEPTION, explicit and authorized: suppress one crop from a recorded route.

Development rule 10 says a recorded route is a jointly-derived package and a single term must
not be hand-edited — nine measured failures back it, the most recent four days old (a same-
species animal swap that *shrank* the herd and cost 62% of the bank). The user authorized
bending it on 2026-09-11 on the grounds that a real ranking gain is worth the risk.

The reason to spend that authorization here: every public package this project has found plants
the same board (~162 wheat / 31 carrot / 12 melon / 33 strawberry, 238-240 tiles), while
`Otter Vibe` — ladder **3017**, 0% behaviourally identical to us — plants **141** tiles and
**zero carrot**. Carrot is the single cleanest axis to test, because it is the one crop the
top build drops entirely.

What this does: turns `PLANT <crop>` into `PASS` for the named crop, and drops that crop's
`BUY_SEED` orders so the money is not spent either. It changes nothing else — the route's
watering, harvest and sell schedule still believe those tiles exist.

**That belief is exactly what rule 10 predicts will break it**, and the prediction is worth
stating before the run so the result cannot be rationalized after: the freed hands should go
idle rather than redeploy, the carrot sell orders should short into an empty shed, and the
loss should show up somewhere this edit never touched.

    python crop_suppress.py <base main.py> <out dir> <CROP>
"""
import os
import re
import sys

GUARD = '''

# ---------------------------------------------------------------------------
# RULE-10 EXCEPTION -- appended by tools/candidates/crop_suppress.py.
# Suppresses one crop from a recorded route: PLANT -> PASS, and its BUY_SEED
# orders dropped. Everything downstream (watering, harvest, sells) is left
# believing those tiles exist. Authorized 2026-09-11; see the module docstring.
# ---------------------------------------------------------------------------
_CS_BASE_ENTRY = %(base)s
_CS_CROP = %(crop)r


def _cs_filter(action):
    if not isinstance(action, dict):
        return action
    changed = False

    farmer = action.get("farmer")
    if isinstance(farmer, list) and len(farmer) > 1 and farmer[0] == "PLANT" and farmer[1] == _CS_CROP:
        farmer = ["PASS"]
        changed = True

    hands = action.get("hands")
    if isinstance(hands, list):
        new_hands = []
        for h in hands:
            if isinstance(h, list) and len(h) > 1 and h[0] == "PLANT" and h[1] == _CS_CROP:
                new_hands.append(["PASS"])
                changed = True
            else:
                new_hands.append(h)
        hands = new_hands

    market = action.get("market")
    if isinstance(market, list):
        new_market = []
        for o in market:
            if (isinstance(o, list) and len(o) > 1 and o[0] == "BUY_SEED" and o[1] == _CS_CROP):
                changed = True
                continue
            new_market.append(o)
        market = new_market

    if not changed:
        return action
    out = dict(action)
    out["farmer"] = farmer
    out["hands"] = hands
    out["market"] = market
    return out


def _cs_entry(obs, configuration=None):
    try:
        action = _CS_BASE_ENTRY(obs)
    except TypeError:
        action = _CS_BASE_ENTRY(obs, configuration)
    try:
        return _cs_filter(action)
    except Exception:
        return action
'''


def find_entry(source):
    names = re.findall(r"^def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", source, re.M)
    if not names:
        raise SystemExit("no top-level def found in the base agent")
    return names[-1]


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    base_path, out_dir, crop = sys.argv[1], sys.argv[2], sys.argv[3].upper()

    source = open(base_path, encoding="utf-8").read()
    entry = find_entry(source)
    os.makedirs(out_dir, exist_ok=True)

    # a multi-file package needs its siblings beside the entry point
    import shutil
    src_dir = os.path.dirname(os.path.abspath(base_path))
    for name in os.listdir(src_dir):
        if name == "main.py" or name.startswith("__"):
            continue
        s = os.path.join(src_dir, name)
        if os.path.isfile(s):
            shutil.copy2(s, os.path.join(out_dir, name))

    out = os.path.join(out_dir, "main.py")
    with open(out, "w", encoding="utf-8", newline="") as fh:
        fh.write(source)
        fh.write(GUARD % {"base": entry, "crop": crop})

    last = find_entry(open(out, encoding="utf-8").read())
    if last != "_cs_entry":
        raise SystemExit("last callable is %r, not _cs_entry" % last)
    print("base   : %s   (entry %s)" % (base_path, entry))
    print("written: %s   suppressing %s" % (out, crop))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
