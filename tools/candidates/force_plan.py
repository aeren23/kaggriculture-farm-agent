#!/usr/bin/env python3
"""Pin which of the package's 13 action tapes runs, to test whether its selector picks well.

`router.py` chooses a tape once, at step 144, from the first two shops the town opened, and
switches everyone to the shared endgame tape (plan 2) at step 648. Fifteen mappings, all of
them keyed on YARN_STORE; every other draw keeps plan 0.

**This is the one package-level move that is a swap rather than an edit**: the tapes themselves
stay byte-identical and only the decision changes, which is exactly the boundary rule 10 draws
and the same experiment `force_route.py` ran against v48's selector (that one came back
correctly calibrated -- so this needs measuring in either direction, not assuming).

Forcing works by rebinding `SHOP_PLANS` with a mapping whose `get` returns a constant, so the
day-6 decision is pinned while the day-27 switch to the endgame tape is left alone. Plans 0-12
are valid; 2 is the endgame tape and pinning it from day 6 is a different experiment, not a
route choice.

**Resolve the router through `_candidate.__module__`, never by scanning `sys.modules`.** Both
seats load a copy of the package and each builds its own router instance, so a scan can patch
the opponent's and leave ours untouched -- which reads exactly like "the change had no effect".
That cost a false result once already; see the toolkit's trap list.

    python force_plan.py <base main.py> <out dir> <plan 0..12>
"""
import os
import re
import shutil
import sys

GUARD = '''

# ---------------------------------------------------------------------------
# Tape pin -- appended by tools/candidates/force_plan.py. The recorded tapes in
# actions.json are untouched; only the day-6 selection is overridden.
# ---------------------------------------------------------------------------
_FP_BASE_ENTRY = %(base)s
_FP_PLAN = %(plan)d


class _FpPlans(dict):
    """A SHOP_PLANS that answers every draw with the pinned tape."""

    def get(self, key, default=None):
        return _FP_PLAN


def _fp_install():
    import sys as _sys

    target = None
    candidate = globals().get("_candidate")
    if candidate is not None:
        target = _sys.modules.get(getattr(candidate, "__module__", ""))
    if target is None or not hasattr(target, "SHOP_PLANS"):
        target = None
        for mod in list(_sys.modules.values()):
            if mod is not None and hasattr(mod, "SHOP_PLANS") and hasattr(mod, "ROUTE_STEP"):
                target = mod
    if target is None:
        raise RuntimeError("force_plan: no loaded module defines SHOP_PLANS")

    tapes = getattr(getattr(target, "_POLICY", None), "tapes", None)
    if tapes is None:
        tapes = getattr(target, "_INLINE_TAPES", None)
    if tapes is not None and not (0 <= _FP_PLAN < len(tapes)):
        raise RuntimeError("force_plan: plan %%d out of range (package has %%d tapes)"
                           %% (_FP_PLAN, len(tapes)))

    target.SHOP_PLANS = _FpPlans(target.SHOP_PLANS)
    return True


_FP_INSTALLED = _fp_install()


def _fp_entry(obs, configuration=None):
    """The submitted entry point: the package, with its tape choice pinned."""
    try:
        return _FP_BASE_ENTRY(obs)
    except TypeError:
        return _FP_BASE_ENTRY(obs, configuration)
'''


def find_entry(source):
    names = re.findall(r"^def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", source, re.M)
    if not names:
        raise SystemExit("no top-level def found in the base agent")
    return names[-1]


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    base_path, out_dir, plan = sys.argv[1], sys.argv[2], int(sys.argv[3])
    if not 0 <= plan <= 12:
        raise SystemExit("plan must be 0..12")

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
        fh.write(GUARD % {"base": entry, "plan": plan})

    if find_entry(open(out, encoding="utf-8").read()) != "_fp_entry":
        raise SystemExit("last callable is not _fp_entry -- the wrapper would be bypassed")
    print("written: %s   plan=%d" % (out, plan))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
