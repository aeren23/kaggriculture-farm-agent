#!/usr/bin/env python3
"""Search the recorded tape's SELL schedule for a better one, and keep only what wins.

**Why the sell schedule and not the whole tape.** Two measured facts point here. The only GO
this project found inside the package was `sale_horizon` 2 -> 3, which does nothing but let
planned sales move earlier -- 32-0-0 across two independent seed sets. And every attempt to move
a *unit* action has failed the same way: the tape is open-loop and positional, so a hand moved
out of place silently no-ops everything recorded for it afterwards (taking idle PASS slots cost
$41,260 on one seed). Market orders carry no position, so perturbing them is the one edit whose
blast radius is bounded.

**This is rule 10's forbidden move, done deliberately and then measured** -- which is the whole
point of doing it here rather than by hand. A recorded route is jointly derived, so a shifted
sale is expected to cost more than it gains. The search assumes nothing either way: it keeps a
mutation only when it wins head to head against the unmodified tape across a seed set, and a
survivor still has to clear `paired_measure.py` inside the real package before it means
anything.

**What this optimizes is not what ships.** It scores raw tape against raw tape through
`fast_eval`, with none of the package's repair layer (weed repair, sale advancement, final
liquidation). The package applies those on top of whatever `actions.json` holds, so a tape that
wins here has earned a proper bench run, not a submission. The winning tape is written back out
as an `actions.json` for exactly that.

    python sell_search.py <package dir> <out dir> [--tape 0] [--seeds 8] [--iters 150]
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

from fast_eval import load_tapes, play_fast          # noqa: E402

MAX_ORDERS = 10
SEED0 = 4000
#: The selector consults a tape from step 144, and the endgame tape takes over at 648, so a
#: mutation outside that window edits turns this tape does not actually play.
WINDOW = (144, 648)


def sell_positions(tape):
    """Every (step, order index) holding a SELL with an explicit quantity."""
    out = []
    for step in range(WINDOW[0], min(WINDOW[1], len(tape))):
        for j, order in enumerate(tape[step].get("market") or []):
            if isinstance(order, list) and len(order) >= 3 and order[0] == "SELL":
                out.append((step, j))
    return out


def mutate(tape, rng):
    """One bounded edit to the SELL schedule. Returns (new tape, description)."""
    spots = sell_positions(tape)
    if not spots:
        return None, None
    step, j = rng.choice(spots)
    new = copy.deepcopy(tape)
    orders = new[step].get("market") or []
    if j >= len(orders):
        return None, None
    order = orders[j]
    kind = rng.choice(("shift", "shift", "resize"))

    if kind == "shift":
        delta = rng.choice((-3, -2, -1, 1, 2, 3))
        target = step + delta
        if not (WINDOW[0] <= target < min(WINDOW[1], len(new))):
            return None, None
        dest = new[target].setdefault("market", [])
        if len(dest) >= MAX_ORDERS:
            return None, None            # never displace a recorded order
        new[step]["market"].pop(j)
        dest.append(copy.deepcopy(order))
        return new, "shift %s x%s from t%d by %+d" % (order[1], order[2], step, delta)

    try:
        quantity = int(order[2])
    except (TypeError, ValueError):
        return None, None
    delta = rng.choice((-3, -2, -1, 1, 2, 3))
    if quantity + delta <= 0:
        return None, None
    new[step]["market"][j] = [order[0], order[1], quantity + delta]
    return new, "resize %s at t%d %d -> %d" % (order[1], step, quantity, quantity + delta)


def score(tape, base_tape, seeds):
    """Head to head against the unmodified tape: (wins, losses, median bank delta)."""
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
    package_dir, out_dir = args[0], args[1]
    tape_index = int(flags.get("tape", 0))
    n_seeds = int(flags.get("seeds", 8))
    iters = int(flags.get("iters", 150))
    rng = random.Random(int(flags.get("rng", 7)))

    tapes = load_tapes(package_dir)
    base_tape = tapes[tape_index]
    seeds = [SEED0 + k for k in range(n_seeds)]

    print("package : %s  (tape %d of %d)" % (package_dir, tape_index, len(tapes)))
    print("seeds   : %d   iterations: %d" % (n_seeds, iters))
    print("sells in the mutable window %s: %d" % (WINDOW, len(sell_positions(base_tape))))
    print()

    # A mirror is NOT an exact tie, and assuming it was aborted the first long run. The
    # engine calls `_spawn_weeds(farm, ...)` for each farm in turn off one shared RNG, so the
    # two seats draw different weeds from the same seed; seat asymmetry is a property of the
    # game, not a bug in the tape. Measure it and require a mutation to beat it, rather than
    # requiring a tie that cannot happen.
    base_wins, base_losses, base_delta = score(base_tape, base_tape, seeds)
    print("seat asymmetry (tape against itself): %dW-%dL  median delta %s"
          % (base_wins, base_losses, format(base_delta, "+,.0f")))
    print("a mutation has to beat THAT, not a tie -- the two seats draw different weeds")
    print("from one shared RNG, so the mirror is not symmetric.")
    print()
    floor = (base_wins - base_losses, base_delta)

    best = base_tape
    best_score = floor
    kept = 0
    t0 = time.perf_counter()
    for it in range(iters):
        candidate, what = mutate(best, rng)
        if candidate is None:
            continue
        wins, losses, delta = score(candidate, base_tape, seeds)
        if (wins - losses, delta) > best_score and (wins - losses) > floor[0]:
            best, best_score = candidate, (wins - losses, delta)
            kept += 1
            print("  [%3d] KEEP  %-46s %dW-%dL  median %s"
                  % (it, what, wins, losses, format(delta, "+,.0f")))
        elif it % 25 == 0:
            print("  [%3d] ----  %-46s %dW-%dL  median %s"
                  % (it, what, wins, losses, format(delta, "+,.0f")))

    elapsed = time.perf_counter() - t0
    print()
    print("%d mutations kept in %d iterations, %.0f s (%.2f s per candidate)"
          % (kept, iters, elapsed, elapsed / max(1, iters)))
    if not kept:
        print("nothing beat the recorded schedule. That is rule 10's prediction, and the reason")
        print("this search reports it instead of shipping its best attempt.")
        return 0

    print("best: net %+d wins (asymmetry floor %+d), median %s"
          % (best_score[0], floor[0], format(best_score[1], "+,.0f")))
    os.makedirs(out_dir, exist_ok=True)
    for name in os.listdir(package_dir):
        if name in ("actions.json", "__pycache__"):
            continue
        src = os.path.join(package_dir, name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(out_dir, name))
    tapes[tape_index] = best
    with open(os.path.join(out_dir, "actions.json"), "w", encoding="utf-8") as fh:
        json.dump(tapes, fh)
    print("wrote %s" % os.path.join(out_dir, "actions.json"))
    print("Measure it in the real package with paired_measure.py before believing it: this")
    print("search ran the raw tape with none of the package's repair layer.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
