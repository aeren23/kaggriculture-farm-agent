#!/usr/bin/env python3
"""T1 — which of our tapes actually beats the field, rather than beating ourselves?

The package picks one of thirteen recorded tapes at step 144 from the first two shops, and that
selector was calibrated in self-play. `force_plan.py` already measured that its *deviations*
earn their keep (+$7,292 median where it leaves plan 0). What it has never been asked is
whether its **default** is the best answer to the opponents we actually meet -- it returns plan
0 in 14 of 16 seeds, so almost the whole ladder is played on one tape chosen without reference
to who is on the other side.

This computes the payoff matrix: every tape we own against every field package we hold, scored
on **win rate**, because the ladder is Elo-like and pays no attention to margin.

Three things make it possible, and each is load-bearing:

* `fast_eval.play_fast` drives `interpreter()` directly at 46.6x `env.run`, verified to the
  dollar. A 13 x 5 x 16 matrix is minutes, not hours.
* A field package is an agent, not a tape -- so its action stream is **harvested** once per
  seed through `env.run` and replayed as a tape thereafter. This is the sparring-partner use
  `docs/plans-2/step14-the-field-cannot-react.md` §2 endorses: the stream is a benchmark
  opponent, never shipped behaviour.
* Harvesting is only valid if an opponent's stream does not depend on what *we* play. The field
  is open-loop (median first divergence turn 136 in every band), but that is an aggregate over
  the field, not a guarantee about any one package -- so `invariance` measures it per package
  instead of assuming it.

**Faithfulness detail that changes the answer.** The package does not play tape N from step 0.
`state.plan` starts at 0 and only changes at `ROUTE_STEP = 144`, then switches to the shared
endgame tape at `FINAL_PLAN_STEP = 648`. So selecting plan N actually plays

    tape0[0:144] + tapeN[144:648] + tape2[648:719]

and scoring raw `tapeN[0:719]` would measure a route the package never runs. Tapes 3-12 happen
to share tape 0's prefix exactly, but tape 1 diverges at step 70, so this matters.

**What this is and is not.** It is a screening device over raw tapes, with none of the
package's repair layer (weed repair, sale advancement, liquidation). Anything it ranks first
still has to beat the shipped selector on `tools/bench/paired_measure.py` across two independent
seed sets before it means anything. Screen cheaply, confirm expensively.

    python payoff_matrix.py harvest <our agent> <opp main.py> [more...] [--seeds N] [--out F]
    python payoff_matrix.py invariance <opp main.py> <agent A> <agent B> [--seeds N]
    python payoff_matrix.py matrix <our package dir> <harvest file> [--seeds N] [--seat both]
"""
import gzip
import json
import os
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make                      # noqa: E402
from fast_eval import load_tapes, play_fast, EPISODE_STEPS  # noqa: E402

SEED0 = 4000
ROUTE_STEP = 144
FINAL_PLAN_STEP = 648
ENDGAME_TAPE = 2
PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def effective_tape(tapes, plan):
    """The route the package actually plays when its selector returns `plan`.

    Not `tapes[plan]`: the plan is 0 until step 144 and the shared endgame tape takes over at
    648, so scoring the raw tape would measure a route that never runs.
    """
    out = []
    for step in range(len(tapes[0])):
        if step < ROUTE_STEP:
            source = tapes[0]
        elif step < FINAL_PLAN_STEP:
            source = tapes[plan]
        else:
            source = tapes[ENDGAME_TAPE]
        out.append(source[step] if step < len(source) else dict(PASS_ACTION))
    return out


def harvest_stream(our_agent, opponent_agent, seed):
    """One env.run episode; returns the OPPONENT's recorded action stream and both banks."""
    env = make("kaggriculture",
               configuration={"episodeSteps": EPISODE_STEPS, "seed": int(seed)})
    env.reset(2)
    env.run([our_agent, opponent_agent])
    stream = []
    for step in env.steps:
        action = step[1].get("action")
        stream.append(action if isinstance(action, dict) else dict(PASS_ACTION))
    return stream, float(env.state[0].reward or 0), float(env.state[1].reward or 0)


def cmd_harvest(args, flags):
    our_agent, opponents = args[0], args[1:]
    n = int(flags.get("seeds", 16))
    out_path = flags.get("out", os.path.join(REPO, "build", "field_streams.json.gz"))
    seeds = [SEED0 + k for k in range(n)]

    print("our agent : %s" % our_agent)
    print("seeds     : %d\n" % n)
    harvest = {}
    t0 = time.perf_counter()
    for opponent in opponents:
        name = os.path.basename(os.path.dirname(opponent)) or opponent
        rows = {}
        for seed in seeds:
            stream, ours, theirs = harvest_stream(our_agent, opponent, seed)
            rows[str(seed)] = stream
            print("  %-24s seed %-6d ours %-10s theirs %-10s"
                  % (name, seed, format(ours, ",.0f"), format(theirs, ",.0f")))
        harvest[name] = rows
    with gzip.open(out_path, "wt", encoding="utf-8") as fh:
        json.dump(harvest, fh)
    print("\nwrote %s  (%d opponents x %d seeds) in %.0f s"
          % (out_path, len(harvest), n, time.perf_counter() - t0))
    return 0


def cmd_invariance(args, flags):
    """Does this opponent's stream depend on what we play? Measure, do not assume."""
    opponent, agent_a, agent_b = args[0], args[1], args[2]
    n = int(flags.get("seeds", 4))
    print("opponent : %s" % opponent)
    print("against  : %s\n     and : %s\n" % (agent_a, agent_b))
    print("  %-8s%12s%12s%14s" % ("seed", "identical", "of turns", "first differs"))
    worst = 100.0
    worst_unit = 100.0
    for k in range(n):
        seed = SEED0 + k
        stream_a, _, _ = harvest_stream(agent_a, opponent, seed)
        stream_b, _, _ = harvest_stream(agent_b, opponent, seed)
        same = 0
        first = None
        # Which FIELD differs decides the design. A market-only difference is price
        # responsiveness -- the agent sells what it planned, in whatever amount the shed and
        # the price allow. A farmer/hands difference is genuine replanning, and only that
        # rules out treating the opponent as a fixed schedule.
        differs = {"farmer": 0, "hands": 0, "market": 0}
        for t, (x, y) in enumerate(zip(stream_a, stream_b)):
            if x == y:
                same += 1
                continue
            if first is None:
                first = t
            for field in differs:
                if (x or {}).get(field) != (y or {}).get(field):
                    differs[field] += 1
        total = min(len(stream_a), len(stream_b))
        pct = 100.0 * same / max(1, total)
        worst = min(worst, pct)
        unit_only = differs["farmer"] + differs["hands"]
        worst_unit = min(worst_unit, 100.0 * (total - unit_only) / max(1, total))
        print("  %-8d%11.1f%%%12d%14s   market %-4d farmer %-4d hands %d"
              % (seed, pct, total, "t%d" % first if first is not None else "never",
                 differs["market"], differs["farmer"], differs["hands"]))
    print("\nworst-case identical: %.1f%% overall, %.1f%% on unit actions alone"
          % (worst, worst_unit))
    if worst_unit >= 99.0 and worst < 95.0:
        print("Unit actions are fixed and only market orders move: this opponent follows a")
        print("FIXED PLAN and varies only how much it sells. Its sell TURNS stay predictable,")
        print("which is exactly what a front-running tactic needs -- but a harvested tape is")
        print("not faithful enough to stand in for it in a payoff matrix. Use env.run there.")
    elif worst >= 95.0:
        print("This opponent is effectively open-loop against us: harvesting its stream once")
        print("and replaying it as a tape is faithful.")
    else:
        print("*** This opponent RESPONDS to what we play. A harvested tape misrepresents it,")
        print("    so any matrix column built from it is measuring a fiction. Use env.run for")
        print("    this package, or drop it from the matrix. ***")
    return 0


def cmd_matrix(args, flags):
    package_dir, harvest_path = args[0], args[1]
    n = int(flags.get("seeds", 16))
    seat_mode = flags.get("seat", "both")
    tapes = load_tapes(package_dir)
    with gzip.open(harvest_path, "rt", encoding="utf-8") as fh:
        harvest = json.load(fh)
    seeds = [SEED0 + k for k in range(n)]
    opponents = sorted(harvest)

    print("package  : %s  (%d tapes)" % (package_dir, len(tapes)))
    print("opponents: %s" % ", ".join(opponents))
    print("seeds    : %d   seats: %s\n" % (n, seat_mode))

    # Seat asymmetry is real -- `_spawn_weeds` is called per farm off one shared RNG, so a
    # mirror is not a tie. Playing each pairing in both seat orders removes a bias that would
    # otherwise be baked into every cell.
    plans = list(range(len(tapes)))
    effective = {plan: effective_tape(tapes, plan) for plan in plans}

    cells = {}
    t0 = time.perf_counter()
    for plan in plans:
        for opponent in opponents:
            wins = losses = games = 0
            for seed in seeds:
                stream = harvest[opponent].get(str(seed))
                if stream is None:
                    continue
                orders = ("a", "b") if seat_mode == "both" else ("a",)
                for order in orders:
                    if order == "a":
                        ours, theirs = play_fast(effective[plan], stream, seed)
                    else:
                        theirs, ours = play_fast(stream, effective[plan], seed)
                    games += 1
                    if ours > theirs:
                        wins += 1
                    elif ours < theirs:
                        losses += 1
            cells[(plan, opponent)] = (wins, losses, games)
        done = (plan + 1) * len(opponents)
        print("  tape %2d done  (%d cells, %.0f s)" % (plan, done, time.perf_counter() - t0))

    head = "\n%-6s" % "tape" + "".join("%16s" % o[:15] for o in opponents) + "%12s%10s" % (
        "mean win%", "worst")
    print(head)
    print("-" * (len(head) - 1))
    summary = []
    for plan in plans:
        rates = []
        line = "%-6d" % plan
        for opponent in opponents:
            wins, losses, games = cells[(plan, opponent)]
            decisive = wins + losses
            rate = 100.0 * wins / decisive if decisive else 50.0
            rates.append(rate)
            line += "%16s" % ("%d-%d (%.0f%%)" % (wins, losses, rate))
        mean = sum(rates) / max(1, len(rates))
        summary.append((mean, min(rates), plan))
        line += "%11.1f%%%9.1f%%" % (mean, min(rates))
        print(line)

    print("\nRanked by mean win rate across the field (the ladder pays wins, not margin):")
    for mean, worst, plan in sorted(summary, reverse=True)[:5]:
        print("   tape %-3d mean %.1f%%   worst-case %.1f%%" % (plan, mean, worst))
    print("\nRanked by worst case (robust choice when the field mix is unknown):")
    for mean, worst, plan in sorted(summary, key=lambda r: (-r[1], -r[0]))[:5]:
        print("   tape %-3d worst-case %.1f%%   mean %.1f%%" % (plan, worst, mean))

    print("\nThe shipped selector returns tape 0 in 14 of 16 seeds (plan_probe.py). Compare its")
    print("row against the best row above -- if they are the same tape, T1 yields nothing and")
    print("that is the finding. Either way the winner must still beat the shipped selector on")
    print("paired_measure.py across two seed sets: this matrix scores raw tapes with none of")
    print("the package's repair layer.")
    return 0


def main():
    argv = sys.argv[1:]
    if not argv:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    mode = argv[0]
    rest = argv[1:]
    flags = {}
    args = []
    i = 0
    while i < len(rest):
        if rest[i].startswith("--") and i + 1 < len(rest):
            flags[rest[i][2:]] = rest[i + 1]
            i += 2
            continue
        args.append(rest[i])
        i += 1

    if mode == "harvest" and len(args) >= 2:
        return cmd_harvest(args, flags)
    if mode == "invariance" and len(args) >= 3:
        return cmd_invariance(args, flags)
    if mode == "matrix" and len(args) >= 2:
        return cmd_matrix(args, flags)
    raise SystemExit(__doc__.strip().splitlines()[-1])


if __name__ == "__main__":
    raise SystemExit(main())
