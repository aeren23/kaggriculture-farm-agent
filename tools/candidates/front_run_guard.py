#!/usr/bin/env python3
"""Switch on the front-run layer the adopted package already ships with, and feed it a plan.

**The finding this exists for.** v38's chassis documents nine reactive layers, and one of them
is exactly the tactic `docs/plans-2/step14-the-field-cannot-react.md` set out to build:

    front_run    sell before the opponent's scheduled SELL    (hook; opponent_plan)

It is fully implemented (`Chassis._front_run`), and it is **off**. Two things gate it:

    if cfg["front_run"] and self.opponent_plan:

The shipped `_SETTINGS` sets `front_run: False`, and `make_agent(..., opponent_plan=None)`
leaves the hook with nothing to read. So the layer has never run in a live episode -- not
because it was tried and rejected, but because nobody supplies the opponent's tape. **We can:
the field is concentrated on one lineage, and four independently pulled public packages plant
the identical board.**

**What the layer does, and why it is conservative rather than a dump.** For MILK, WOOL,
STRAWBERRY and MELON only -- `FRONT_RUN_ITEMS`, the steep-curve goods -- if the supplied plan
sells item X next step, it sells what we already planned to sell of X *now* instead, and
suppresses our own next-step sell of that quantity. Total volume is unchanged; only timing
moves. It is bounded by `own_next`, our own remaining planned sales, so it can never sell more
than the route intended.

That item list is worth noticing: it matches, exactly, the falsifiable prediction written into
step14 §4/T2 before any of this was found -- that a real front-running effect must concentrate
in the steep-curve goods and be near zero in wheat and egg, whose glut curves are flat.

**What plan to supply.** The hook reads `plan[step + 1]["market"]`, so it needs a tape. The
honest default is the package's own route: in a field converged on this lineage, assuming the
opponent sells what we would sell is a good first approximation, and it needs no external data.

**The measurement trap this creates, stated before measuring.** Benched against v38 itself, the
supplied plan is a *perfect* prediction of the opponent, which the live field will not be. Any
gain here is therefore an upper bound, and the arm must also be measured against a package it
does **not** predict -- otherwise this measures clairvoyance rather than front-running.

    python front_run_guard.py <base main.py> <out dir> [route id]
"""
import os
import re
import shutil
import sys

GUARD = '''

# ---------------------------------------------------------------------------
# front-run enable -- appended by tools/candidates/front_run_guard.py.
# Turns on a layer the package already implements and supplies the tape its
# hook needs. No recorded route is modified; only timing within our own
# already-planned sells moves.
# ---------------------------------------------------------------------------
_FR_BASE_ENTRY = %(base)s
_FR_ROUTE = %(route)d


def _fr_install():
    chassis = globals().get("_IMPL")
    chassis = getattr(chassis, "chassis", None)
    if chassis is None:
        raise RuntimeError("front_run_guard: no _IMPL.chassis in this package")
    if not hasattr(chassis, "opponent_plan") or "front_run" not in chassis.cfg:
        raise RuntimeError("front_run_guard: this chassis has no front_run layer")
    if _FR_ROUTE not in chassis.routes:
        raise RuntimeError("front_run_guard: route %%d not in %%r"
                           %% (_FR_ROUTE, sorted(chassis.routes)))
    chassis.cfg["front_run"] = True
    chassis.opponent_plan = chassis.routes[_FR_ROUTE]
    return True


_FR_INSTALLED = _fr_install()


def _fr_entry(obs, configuration=None):
    """The submitted entry point: the package with its own front-run layer switched on."""
    try:
        return _FR_BASE_ENTRY(obs)
    except TypeError:
        return _FR_BASE_ENTRY(obs, configuration)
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
    route = int(sys.argv[3]) if len(sys.argv) > 3 else 0

    source = open(base_path, encoding="utf-8").read()
    # The package ends on `agent=globals().pop('agent')`, so the live callable is `agent`
    # regardless of how many wrapper generations precede it.
    entry = "agent" if re.search(r"^agent\s*=", source, re.M) else find_entry(source)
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
        fh.write(GUARD % {"base": entry, "route": route})

    if find_entry(open(out, encoding="utf-8").read()) != "_fr_entry":
        raise SystemExit("last callable is not _fr_entry -- the wrapper would be bypassed")
    print("written: %s   front_run=ON  opponent_plan=route %d" % (out, route))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
