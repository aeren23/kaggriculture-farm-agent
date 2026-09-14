#!/usr/bin/env python3
"""Switch named reactive layers of the adopted chassis on or off, and say so loudly if one moves.

v38's chassis implements nine independently switchable layers and **ships five of them off**:

    _SETTINGS = {... 'budget_guard': False, 'room_guard': False, 'clamp_sells': False,
                 'dead_stock': False, 'terminal_liquidation': False, 'front_run': False}

`front_run` was the first of those found to be worth turning on (`front_run_guard.py`). This is
the general tool for the rest, and it exists because of a defect measured on 2026-09-14 that one
of them names exactly.

**The defect.** Across three live losses our build and the opponent issue the *same* 33
`PLANT STRAWBERRY` requests on the same route family, and the opponent lands all 33 while we
land 26. The engine drops plantings atomically -- "if total PLANT requests for a crop this turn
exceed available seeds, drop ALL PLANT requests for that crop" -- and at the four turns where we
lose tiles our money reads **$60, $0, $0 and $249**. We are broke on days 6-8 when the route
wants strawberry seed, so the buy fails and the whole turn's plantings go with it. Seven tiles,
in the good that was also the largest revenue gap in that episode (-$7,445).

The chassis documents `budget_guard` as *"fund each 72-step block's purchases"*. That is the
ailment named by its cure, and it is off.

**Why a NO-GO here would still be informative.** The author disabled these deliberately, so a
layer that loses is evidence their calibration was right for reasons we have not found -- record
it rather than re-trying it. Both directions get measured on `paired_measure.py` across two
independent seed sets, as every other decision in this project does.

    python chassis_layers.py <base main.py> <out dir> layer=on [layer=off ...]
"""
import os
import re
import shutil
import sys

GUARD = '''

# ---------------------------------------------------------------------------
# chassis layer switch -- appended by tools/candidates/chassis_layers.py.
# Flips named reactive layers the package implements but ships disabled.
# No recorded route is modified.
# ---------------------------------------------------------------------------
_CL_BASE_ENTRY = %(base)s
_CL_LAYERS = %(layers)r


def _cl_install():
    chassis = getattr(globals().get("_IMPL"), "chassis", None)
    if chassis is None or not hasattr(chassis, "cfg"):
        raise RuntimeError("chassis_layers: no _IMPL.chassis in this package")
    changed = []
    for name, value in _CL_LAYERS.items():
        if name not in chassis.cfg:
            raise RuntimeError("chassis_layers: %%r is not a layer of this chassis (have %%r)"
                               %% (name, sorted(chassis.cfg)))
        if bool(chassis.cfg[name]) != bool(value):
            chassis.cfg[name] = bool(value)
            changed.append(name)
    # A switch that changes nothing would measure the base build while claiming to measure a
    # variant -- the "no effect versus never ran" trap this toolkit keeps paying for.
    if not changed:
        raise RuntimeError("chassis_layers: every requested layer already had that value")
    return changed


_CL_CHANGED = _cl_install()


def _cl_entry(obs, configuration=None):
    """The submitted entry point: the package with the named layers switched."""
    try:
        return _CL_BASE_ENTRY(obs)
    except TypeError:
        return _CL_BASE_ENTRY(obs, configuration)
'''


def find_entry(source):
    names = re.findall(r"^def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", source, re.M)
    if not names:
        raise SystemExit("no top-level def found in the base agent")
    return names[-1]


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    base_path, out_dir = sys.argv[1], sys.argv[2]
    layers = {}
    for spec in sys.argv[3:]:
        if "=" not in spec:
            raise SystemExit("expected layer=on or layer=off, got %r" % spec)
        name, value = spec.split("=", 1)
        layers[name] = value.lower() in ("on", "true", "1", "yes")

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
        fh.write(GUARD % {"base": entry, "layers": layers})

    if find_entry(open(out, encoding="utf-8").read()) != "_cl_entry":
        raise SystemExit("last callable is not _cl_entry -- the wrapper would be bypassed")
    print("written: %s   %s"
          % (out, ", ".join("%s=%s" % (k, "on" if v else "off") for k, v in layers.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
