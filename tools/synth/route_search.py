#!/usr/bin/env python3
"""Search one of the adopted package's recorded routes for a better SELL schedule.

The successor to `sell_search.py`, which read routes out of an `actions.json`. v42 keeps its
**41** routes in a base85+zlib payload, so they are read from the loaded module instead
(`_IMPL.chassis.routes`), and a winner is shipped as a guard that overrides that dict at import
rather than by rewriting a data file.

**Why this track, and why now.** Every other lever is either exhausted or owned by the field:
the board is identical across the whole ladder, every disabled chassis layer has been swept
(`front_run` and `room_guard` pay, the rest do not), and the top band beats us on execution
rather than on structure -- three losses to opponents rated 2787-2832 profile identically to us
and cost only **-$1,401, -$1,425 and -$3,717**. In a regime where the median margin is $0 and
games are decided at the margin, a tool that manufactures small *private* edges is the right
shape. It is also the only edge that does not depend on someone else's oversight: layer
toggling works because authors ship layers off, and evaporates the day one ships them on.

**What is mutated, and what is not.** Only SELL orders, and only inside the window the chosen
route actually plays. Unit actions are left alone: the tape is open-loop and positional, so a
displaced hand silently no-ops everything recorded for it afterwards -- measured once at
$41,260 on a single seed. Market orders carry no position, so their blast radius is bounded.

**The window matters and is not [0, 719).** The package plays

    routes[0][0:144] + routes[chosen][144:648] + routes[2][648:719]

so only steps 144-647 of a chosen route are ever executed. Mutating outside that range edits
turns the route never plays, which would measure as a no-op and read as a plateau.

**Rule 10 applies and is the reason for the gate.** A recorded route is jointly derived, so a
shifted sale is expected to cost more than it gains. Nothing is assumed either way: a mutation
is kept only if it beats the unmodified route head to head across a seed set, and a survivor
still has to clear `tools/bench/paired_measure.py` inside the real package before it means
anything -- this search scores raw tapes with none of the chassis's reactive layers.

    python route_search.py <pkg main.py> <out dir> --route 105 --seeds ... [--side buy|sell]
"""
import copy
import json
import os
import random
import shutil
import statistics as st
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fast_eval import play_fast                     # noqa: E402

MAX_ORDERS = 10
ROUTE_STEP = 144
FINAL_PLAN_STEP = 648
ENDGAME_ROUTE = 2
PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def load_chassis(main_py):
    """Import the package and hand back its live chassis (routes included)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_rs_pkg", main_py)
    module = importlib.util.module_from_spec(spec)
    sys.modules["_rs_pkg"] = module
    spec.loader.exec_module(module)
    chassis = getattr(getattr(module, "_IMPL", None), "chassis", None)
    if chassis is None or not getattr(chassis, "routes", None):
        raise SystemExit("no _IMPL.chassis.routes in %s" % main_py)
    return module, chassis


def effective(routes, rid):
    """The tape the package actually plays when its router returns `rid`."""
    out = []
    n = len(routes[0])
    for step in range(n):
        if step < ROUTE_STEP:
            src = routes[0]
        elif step < FINAL_PLAN_STEP:
            src = routes[rid]
        else:
            src = routes[ENDGAME_ROUTE]
        out.append(src[step] if step < len(src) else dict(PASS_ACTION))
    return out


#: Which order family the search is allowed to touch. Measured 2026-09-16: SELL is a dead
#: degree of freedom on this package -- a 76-step patch to route 105's sell schedule changed
#: the emitted actions on **0 of 720 turns**, because the chassis re-derives the sell schedule
#: from its own projection (`sell_lead` and friends). BUY orders pass through: perturbing six
#: BUY_PRODUCT quantities moved the emitted actions on 21 and 38 turns and the bank by -$3,160
#: and +$11,021. So the buy side is where a route edit can still reach the game.
ORDER_FAMILIES = {
    "buy": ("BUY_PRODUCT", "BUY_SEED", "BUY_ANIMAL"),
    "sell": ("SELL",),
}


def order_positions(tape, family):
    ops = ORDER_FAMILIES[family]
    out = []
    for step in range(ROUTE_STEP, min(FINAL_PLAN_STEP, len(tape))):
        entry = tape[step]
        if not isinstance(entry, dict):
            continue
        for j, order in enumerate(entry.get("market") or []):
            if isinstance(order, list) and len(order) >= 3 and order[0] in ops:
                out.append((step, j))
    return out


def sell_positions(tape):
    return order_positions(tape, "sell")


def mutate(tape, rng, family="buy", shift_p=0.67):
    """One bounded edit to the chosen order family, inside the played window.

    `shift_p` is the chance of moving an order in time rather than resizing it. Measured
    2026-09-16: **timing is not a live degree of freedom on this chassis.** A 76-step sell-timing
    patch changed the emitted actions on 0 of 720 turns, and a buy-side run whose kept mutations
    were 13 shifts to 4 resizes also washed out to +$0 through the package. Quantity does pass
    through -- a blind +3 on six BUY_PRODUCT orders moved the bank -$3,160 and +$11,021 -- so
    `shift_p=0` searches the surface that can still reach the game.
    """
    spots = order_positions(tape, family)
    if not spots:
        return None, None
    step, j = rng.choice(spots)
    new = copy.deepcopy(tape)
    orders = new[step].get("market") or []
    if j >= len(orders):
        return None, None
    order = orders[j]

    if rng.random() < shift_p:
        delta = rng.choice((-3, -2, -1, 1, 2, 3))
        target = step + delta
        if not (ROUTE_STEP <= target < min(FINAL_PLAN_STEP, len(new))):
            return None, None
        dest = new[target].setdefault("market", [])
        if len(dest) >= MAX_ORDERS:
            return None, None             # never displace a recorded order
        new[step]["market"].pop(j)
        dest.append(copy.deepcopy(order))
        return new, "shift %s x%s t%d %+d" % (order[1], order[2], step, delta)

    try:
        qty = int(order[2])
    except (TypeError, ValueError):
        return None, None
    delta = rng.choice((-3, -2, -1, 1, 2, 3))
    if qty + delta <= 0:
        return None, None
    new[step]["market"][j] = [order[0], order[1], qty + delta]
    return new, "resize %s t%d %d->%d" % (order[1], step, qty, qty + delta)


def score(tape, base_tape, seeds):
    wins = losses = 0
    deltas = []
    for seed in seeds:
        ours, theirs = play_fast(tape, base_tape, seed)
        deltas.append(ours - theirs)
        if ours > theirs:
            wins += 1
        elif ours < theirs:
            losses += 1
    return wins, losses, st.median(deltas)


GUARD = '''

# ---------------------------------------------------------------------------
# route override -- appended by tools/synth/route_search.py.
# Replaces %(count)d recorded steps of route %(route)d, all of them SELL orders
# inside the window the router actually plays (%(lo)d..%(hi)d). Every other step
# of every route is untouched.
# ---------------------------------------------------------------------------
_RS_BASE_ENTRY = %(base)s
_RS_ROUTE = %(route)d
_RS_PATCH = %(patch)s


def _rs_install():
    chassis = getattr(globals().get("_IMPL"), "chassis", None)
    if chassis is None or _RS_ROUTE not in getattr(chassis, "routes", {}):
        raise RuntimeError("route_search: route %%d not present" %% _RS_ROUTE)
    tape = chassis.routes[_RS_ROUTE]
    for key, action in _RS_PATCH.items():
        step = int(key)
        if not (0 <= step < len(tape)):
            raise RuntimeError("route_search: patch step %%d out of range" %% step)
        tape[step] = action
    return len(_RS_PATCH)


_RS_PATCHED = _rs_install()


def _rs_entry(obs, configuration=None):
    """The submitted entry point: the package, with one route's sell schedule replaced."""
    try:
        return _RS_BASE_ENTRY(obs)
    except TypeError:
        return _RS_BASE_ENTRY(obs, configuration)
'''


def emit(main_py, out_dir, route, base_routes, best_tape):
    """Write a build whose chosen route carries only the steps the search changed."""
    import re
    source = open(main_py, encoding="utf-8").read()
    entry = "agent" if re.search(r"^agent\s*=", source, re.M) else None
    if entry is None:
        names = re.findall(r"^def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", source, re.M)
        entry = names[-1]

    original = base_routes[route]
    patch = {}
    for step in range(ROUTE_STEP, FINAL_PLAN_STEP):
        if best_tape[step] != original[step]:
            patch[str(step)] = best_tape[step]

    os.makedirs(out_dir, exist_ok=True)
    src_dir = os.path.dirname(os.path.abspath(main_py))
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
        fh.write(GUARD % {"base": entry, "route": route, "patch": json.dumps(patch),
                          "count": len(patch), "lo": ROUTE_STEP, "hi": FINAL_PLAN_STEP})
    return out, len(patch)


def main():
    argv = sys.argv[1:]
    args = [a for a in argv if not a.startswith("--")]
    flags = {}
    for i, a in enumerate(argv):
        if a.startswith("--") and i + 1 < len(argv):
            flags[a[2:]] = argv[i + 1]
            if argv[i + 1] in args:
                args.remove(argv[i + 1])
    if len(args) < 2:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    main_py, out_dir = args[0], args[1]
    route = int(flags.get("route", 105))
    iters = int(flags.get("iters", 200))
    rng = random.Random(int(flags.get("rng", 11)))
    family = flags.get("side", "buy")
    shift_p = float(flags.get("shift_p", 0.67))
    if family not in ORDER_FAMILIES:
        raise SystemExit("--side must be buy or sell")
    seeds = [int(s) for s in flags.get("seeds", "").split(",") if s.strip()]
    if not seeds:
        raise SystemExit("--seeds is required: the seeds where this route actually fires")

    _module, chassis = load_chassis(main_py)
    routes = {rid: list(tape) for rid, tape in chassis.routes.items()}
    if route not in routes:
        raise SystemExit("route %d not in %r" % (route, sorted(routes)))

    base_tape = effective(routes, route)
    print("package : %s  (%d routes)" % (main_py, len(routes)))
    print("route   : %d, played over steps %d-%d" % (route, ROUTE_STEP, FINAL_PLAN_STEP - 1))
    print("seeds   : %d   iterations: %d" % (len(seeds), iters))
    print("side    : %s   mutable orders in the played window: %d   shift_p=%.2f"
          % (family, len(order_positions(base_tape, family)), shift_p))
    print()

    # A mirror is NOT a tie: `_spawn_weeds` draws per farm off one shared RNG, so the seats
    # differ from the same seed. Measure that floor and make mutations beat it, rather than
    # assuming a symmetry the engine does not have.
    bw, bl, bd = score(base_tape, base_tape, seeds)
    print("seat asymmetry (route against itself): %dW-%dL  median %s"
          % (bw, bl, format(bd, "+,.0f")))
    floor = (bw - bl, bd)
    print()

    best, best_score, kept = base_tape, floor, 0
    t0 = time.perf_counter()
    for it in range(iters):
        cand, what = mutate(best, rng, family, shift_p)
        if cand is None:
            continue
        w, l, d = score(cand, base_tape, seeds)
        if (w - l, d) > best_score and (w - l) > floor[0]:
            best, best_score, kept = cand, (w - l, d), kept + 1
            print("  [%3d] KEEP  %-34s %dW-%dL  median %s"
                  % (it, what, w, l, format(d, "+,.0f")))
        elif it % 25 == 0:
            print("  [%3d] ----  %-34s %dW-%dL  median %s"
                  % (it, what, w, l, format(d, "+,.0f")))

    elapsed = time.perf_counter() - t0
    print("\n%d kept in %d iterations, %.0f s (%.2f s/candidate)"
          % (kept, iters, elapsed, elapsed / max(1, iters)))
    if not kept:
        print("nothing beat the recorded schedule -- rule 10's prediction, reported rather than")
        print("worked around.")
        return 0

    print("best: net %+d wins (floor %+d), median %s"
          % (best_score[0], floor[0], format(best_score[1], "+,.0f")))
    out, n = emit(main_py, out_dir, route, routes, best)
    print("wrote %s  (%d steps replaced)" % (out, n))
    print("Now gate it with paired_measure.py: this search ran raw tapes with none of the")
    print("chassis's reactive layers, and only on the seeds where route %d fires." % route)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
