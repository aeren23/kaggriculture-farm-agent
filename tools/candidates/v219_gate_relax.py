#!/usr/bin/env python3
"""Relax the town-draw gate on the package's own fourth-quadrant program.

The package carries an SE expansion (`_V219` in `router.py`): on day 18 it buys the fourth
quadrant, plants ten tomato tiles across rows y=5,6, hires the hands to water them, and sells
the crop. It is worth real money when it runs -- live episode 107880717 booked **$14,052 of
tomato against the opponent's $3,223**. `v219_gate_probe.py` measures it qualifying in **0 of 8**
local seeds, and the blocker every time is one precondition:

    if sum(s in ('PIZZA_SHOP','FARMERS_MARKET') for s in obs['town']['unlocked_shops']) < 3

Three instances of a tomato-buying shop is a demanding draw. The companion gate on tomato's own
price (>= $70) already prices the demand side directly, which makes the shop count look like a
second, coarser proxy for the same thing -- so it is worth measuring whether it is load-bearing
or merely conservative. Tomato absorbs 529 units of standing oversupply before it floors and the
program plants ten ongoing tiles (4 units each, 8 fertilized), so saturation is not the reason.

**Standing against rule 10.** This changes a threshold in the *guard* layer, not a term of a
recorded route -- `actions.json` is untouched, and so is every table in it. It is still a
substitution rather than an addition, which is why it is measured rather than assumed, and why
it exists as a separate build instead of an edit to the package.

**How it patches, and why not by rewriting text.** `force_route.py` established the idiom here:
rebind the function in the loaded module rather than regex the source, so a package update
cannot leave a half-applied edit behind. This reimplements `_v219_qualifies` with the thresholds
as parameters and rebinds it -- `agent()` looks the name up in module globals at call time, so
the rebind takes effect. Before rebinding it asserts that both gate lines it is standing in for
are still present in the original source, and **raises rather than continuing** if either has
moved: an arm that silently runs the unpatched package would report as a measured result.

    python v219_gate_relax.py <base main.py> <out dir> [min_shops] [min_tomato] [min_money]
"""
import os
import re
import shutil
import sys

GUARD = '''

# ---------------------------------------------------------------------------
# V219 gate relaxation -- appended by tools/candidates/v219_gate_relax.py.
# Rebinds the router's own eligibility test with looser thresholds. Nothing in
# actions.json is touched.
# ---------------------------------------------------------------------------
_GR_BASE_ENTRY = %(base)s

_GR_MIN_SHOPS = %(shops)d
_GR_MIN_TOMATO = %(tomato)d
_GR_MIN_MONEY = %(money)d

#: the two gate lines this stands in for. If either has moved, the rebind would be
#: measuring the unpatched package while claiming to measure a relaxed one.
_GR_MARKERS = (
    "if farm['money'] < 12000 or obs['market']['prices']['TOMATO'] < 70:",
    "if sum(s in ('PIZZA_SHOP','FARMERS_MARKET') for s in obs['town']['unlocked_shops']) < 3:",
)
_GR_SHOPS = ('PIZZA_SHOP', 'FARMERS_MARKET')


def _gr_install():
    """Rebind `_v219_qualifies` in THIS package's router module.

    Resolving it by scanning `sys.modules` for the first module that defines the symbol is
    wrong and fails silently. Both seats load a copy of the package, each building its own
    router instance (`policy.build_agent` names them `<policy>_router_<n>`), so the scan can
    patch the opponent's router and leave ours untouched -- measured 2026-09-12: the same
    build fired when loaded as a callable and did not fire when loaded by file path, which
    reads exactly like "the change had no effect".

    `main.py` binds `_candidate` to the router module's own `agent`, so its `__module__` names
    our instance exactly. The scan is kept only as a fallback for a package shaped differently.
    """
    import inspect
    import sys as _sys

    target = None
    candidate = globals().get("_candidate")
    if candidate is not None:
        target = _sys.modules.get(getattr(candidate, "__module__", ""))
    if target is None or not hasattr(target, "_v219_qualifies"):
        target = None
        for mod in list(_sys.modules.values()):
            if mod is None:
                continue
            if hasattr(mod, "_v219_qualifies") and hasattr(mod, "_v219_native_day"):
                target = mod
    if target is None:
        raise RuntimeError("v219_gate_relax: no loaded module defines _v219_qualifies")

    source = inspect.getsource(target._v219_qualifies)
    for marker in _GR_MARKERS:
        if marker not in source:
            raise RuntimeError(
                "v219_gate_relax: the gate being rewritten has moved: %%r" %% (marker,))

    native_day = target._v219_native_day

    def _gr_qualifies(obs, native):
        farm = obs['farms'][obs['player']]
        if len(farm['tiles']) != 10 or set(farm['unlocked_quadrants']) != {'NW', 'NE', 'SW'}:
            return False
        if farm['money'] < _GR_MIN_MONEY or obs['market']['prices']['TOMATO'] < _GR_MIN_TOMATO:
            return False
        if sum(s in _GR_SHOPS for s in obs['town']['unlocked_shops']) < _GR_MIN_SHOPS:
            return False
        if any(farm['tiles'][y][x] != 'LOCKED' for y in (5, 6) for x in range(5, 10)):
            return False
        if obs['private']['seeds'].get('TOMATO', 0) or obs['private']['shed'].get('TOMATO', 0):
            return False
        if any(isinstance(t, dict) and t.get('crop') == 'TOMATO'
               for row in farm['tiles'] for t in row):
            return False
        # unchanged: never take over a native tomato or land obligation
        for day in range(18, 30):
            for a in native_day(native, day):
                if any(o and o[0] == 'BUY_LAND' for o in a.get('market', [])):
                    return False
                if any(c == ['PLANT', 'TOMATO'] for c in [a.get('farmer')] + a.get('hands', [])):
                    return False
        return True

    target._v219_qualifies = _gr_qualifies
    return True


_GR_INSTALLED = _gr_install()


def _gr_entry(obs, configuration=None):
    """The submitted entry point: the package, with its SE gate relaxed."""
    try:
        return _GR_BASE_ENTRY(obs)
    except TypeError:
        return _GR_BASE_ENTRY(obs, configuration)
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
    shops = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    tomato = int(sys.argv[4]) if len(sys.argv) > 4 else 70
    money = int(sys.argv[5]) if len(sys.argv) > 5 else 12000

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
        fh.write(GUARD % {"base": entry, "shops": shops,
                          "tomato": tomato, "money": money})

    if find_entry(open(out, encoding="utf-8").read()) != "_gr_entry":
        raise SystemExit("last callable is not _gr_entry -- the wrapper would be bypassed")
    print("written: %s   min_shops=%d min_tomato=%d min_money=%d"
          % (out, shops, tomato, money))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
