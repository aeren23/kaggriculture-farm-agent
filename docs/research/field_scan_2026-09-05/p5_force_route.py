#!/usr/bin/env python3
"""P5 — force one of v48's six recorded routes, to test whether its router picks well.

`v48_route_profiles.py` shows the six routes are far from identical, and they differ on exactly
the axis P1 found to matter:

    default / farm_fast   134 wheat  20 carrot  41 strawberry  11 COW   4 SHEEP
    yarn_fast             132 wheat  12 carrot  32 strawberry   6 COW  10 SHEEP
    yarn_second           128 wheat  12 carrot  39 strawberry   6 COW  10 SHEEP
    yarn_third            133 wheat  12 carrot  34 strawberry   9 COW   6 SHEEP

`yarn` is YARN_STORE — wool's only buyer in the entire game, absent from three of our seven live
towns, and worth $231–249 a unit where it appears against **$1** where it does not. So v48 already
carries a draw-conditioned allocation lever, and its router reads `town.unlocked_shops`:

    shops[0] == YARN_STORE     at step >= 88   -> yarn_fast
    shops[0] == FARMERS_MARKET at step >= 120  -> farm_fast
    shops[1] == YARN_STORE     at step >= 153  -> yarn_second
    shops[2] == YARN_STORE     at step >= 216  -> yarn_third, and only for two whitelisted prefixes
    otherwise                                  -> default

**This is the one lever in reach that rule 10 permits.** Changing which whole recorded table runs
is a package swap, not a term edit — the tables themselves stay byte-identical. Only the decision
function changes, and this script exists to find out whether the current one is any good.

Forcing works by rebinding `route_event` in the loaded module so it returns a constant. It is
consulted only while the seat is still on `default`, and it is called from step 0, so a constant
locks the route at the earliest point the tables diverge (step 88).

    python p5_force_route.py <v48 main.py> <out dir> <route name>
"""
import os
import re
import sys

ROUTES = ("default", "farm_fast", "yarn_fast", "yarn_second", "yarn_third", "bakery_capital")

FORCE = '''

# ---------------------------------------------------------------------------
# P5 route forcing -- appended by docs/research/field_scan_2026-09-05/
# p5_force_route.py. It rebinds the router's decision function and touches no
# recorded table: every route still runs byte-identical to the package.
# ---------------------------------------------------------------------------
_P5_FORCED = %(route)r


def _p5_install():
    import sys as _sys
    module = _sys.modules.get("v48.fast_route_router")
    if module is None:
        return False
    if _P5_FORCED is None:                      # "never switch": stay on default
        module.route_event = lambda obs, config: None
        return True
    if _P5_FORCED == "default":
        module.route_event = lambda obs, config: None
        return True
    module.route_event = lambda obs, config: _P5_FORCED
    return True


_P5_INSTALLED = _p5_install()

_P5_BASE_ENTRY = %(base)s


def _p5_entry(obs, configuration=None):
    """The submitted entry point: the package, with its route decision overridden."""
    if not _P5_INSTALLED:
        _p5_install()
    try:
        return _P5_BASE_ENTRY(obs)
    except TypeError:
        return _P5_BASE_ENTRY(obs, configuration)
'''


def find_entry(source):
    names = re.findall(r"^def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", source, re.M)
    if not names:
        raise SystemExit("no top-level def found in the base agent")
    return names[-1]


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    base_path, out_dir, route = sys.argv[1], sys.argv[2], sys.argv[3]
    if route not in ROUTES:
        raise SystemExit("route must be one of %s" % (ROUTES,))

    source = open(base_path, encoding="utf-8").read()
    entry = find_entry(source)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "main.py")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(source)
        fh.write(FORCE % {"base": entry, "route": route})

    last = find_entry(open(out, encoding="utf-8").read())
    if last != "_p5_entry":
        raise SystemExit("last callable is %r, not _p5_entry" % last)
    print("written: %s   forced route = %s" % (out, route))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
