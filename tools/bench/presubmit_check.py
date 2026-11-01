#!/usr/bin/env python3
"""CLAUDE.md rule 5's pre-submission checklist, runnable against any build.

Promoted out of `build/p0_checklist.py`, which was hardcoded to one directory. This is a gate
to run on every candidate before bundling, so it takes the build as an argument and sizes the
whole package rather than just `main.py` -- a multi-file package's `actions.json` is 5 MB and
`main.py` alone is 1 KB, so measuring one file answered the wrong question.

Rule 3's scoping note applies to adopted packages: `plants_lost_unwatered > 0` means a tile the
original recorded route forgot, not a defect in code we wrote, and driving it to zero was
measured to make the agent worse. Plant loss is therefore not gated here.

`starter` is a near-worthless benchmark on its own -- it nets about +$504 a season -- so the
real gate is the absolute one: median bank >= $25,000.

    python presubmit_check.py <build dir or main.py>
"""

import os
import statistics as st
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")


def resolve(target):
    """Accept either a build directory or its main.py, and return (main.py, package bytes)."""
    target = os.path.abspath(target)
    build = target if os.path.isdir(target) else os.path.dirname(target)
    agent = target if os.path.isfile(target) else os.path.join(build, "main.py")
    if not os.path.isfile(agent):
        raise SystemExit("no main.py at %s" % agent)
    # A build directory is the unit of packaging, so walking it is right. Handed a bare main.py
    # in a shared tree (`build/`, which holds 100+ candidate agents) walking its parent summed
    # every sibling build: dmitrii's 1 MiB single-file package measured 3315 MiB and failed the
    # 100 MiB gate. When the target is a file there is no package to size but the file itself.
    roots = [build] if os.path.isdir(target) else []
    total = os.path.getsize(agent) if not roots else 0
    for root in roots:
        for dirpath, _dirs, files in os.walk(root):
            if "__pycache__" in dirpath:
                continue
            for name in files:
                total += os.path.getsize(os.path.join(dirpath, name))
    return agent, total


AGENT = None
MONEY_GATE = 25_000
ACT_TIMEOUT = 1.0  # seconds per action, the live limit
SEEDS = (11, 16, 7000, 7003, 21)


def play(opponent, seed):
    """One full episode; returns (our bank, their bank, slowest single action)."""
    env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": int(seed)})
    t0 = time.perf_counter()
    env.run([AGENT, opponent])
    wall = time.perf_counter() - t0
    banks = [float(s.reward or 0) for s in env.state]
    steps = max(1, len(env.steps))
    return banks[0], banks[1], wall / steps, steps


def main():
    global AGENT
    if len(sys.argv) < 2:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    AGENT, total_bytes = resolve(sys.argv[1])
    size_mib = total_bytes / (1024 * 1024)
    print("build: %s" % AGENT)
    print("size : %.3f MiB (limit 100)\n" % size_mib)

    results = {}
    for opponent in ("random", "starter"):
        rows = []
        for seed in SEEDS:
            try:
                ours, theirs, per_step, steps = play(opponent, seed)
            except Exception as exc:
                print("  seed %-5s RAISED %s: %s" % (seed, type(exc).__name__, exc))
                rows.append(None)
                continue
            rows.append((ours, theirs, per_step, steps))
            print(
                "  vs %-8s seed %-5s ours %10s  opp %10s  %6.2f ms/step  %d steps"
                % (
                    opponent,
                    seed,
                    format(ours, ",.0f"),
                    format(theirs, ",.0f"),
                    per_step * 1000,
                    steps,
                )
            )
        results[opponent] = [r for r in rows if r]
        print()

    print("=" * 72)
    ok = True

    def check(label, passed, detail):
        nonlocal ok
        ok = ok and passed
        print("  [%s] %-46s %s" % ("x" if passed else " ", label, detail))

    r = results.get("random") or []
    check(
        "env.run([main.py, random]) runs clean",
        len(r) == len(SEEDS),
        "%d/%d seeds completed" % (len(r), len(SEEDS)),
    )

    s = results.get("starter") or []
    beat = sum(1 for o, t, _, _ in s if o > t)
    check("beats starter", beat == len(s), "%d/%d seeds" % (beat, len(s)))

    med = st.median([o for o, _, _, _ in s]) if s else 0
    check(
        "median bank vs starter >= $25,000",
        med >= MONEY_GATE,
        "$%s" % format(med, ",.0f"),
    )

    allrows = r + s
    slowest = max((p for _, _, p, _ in allrows), default=0)
    check(
        "no actTimeout violation (mean/step < 1.0s)",
        slowest < ACT_TIMEOUT,
        "worst episode mean %.1f ms/step" % (slowest * 1000),
    )

    full = all(n >= 719 for _, _, _, n in allrows)
    check(
        "every episode ran the full 719 turns",
        full,
        "min %d steps" % min((n for _, _, _, n in allrows), default=0),
    )

    check("under the 100 MiB submission limit", size_mib < 100, "%.3f MiB" % size_mib)

    print("=" * 72)
    print(
        "\n%s"
        % (
            "ALL CHECKS PASS -- ready to bundle"
            if ok
            else "*** A CHECK FAILED -- do not submit ***"
        )
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
