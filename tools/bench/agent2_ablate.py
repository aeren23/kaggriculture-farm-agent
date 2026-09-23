#!/usr/bin/env python3
"""Run agent2_kpi.py once per parameter override, in parallel subprocesses, and tabulate the banks.

    python agent2_ablate.py <opponent .py> --seeds 4000-4007 --workers-each 3 \
        --config base='{"X": 1}' --config alt='{"X": 2}'

Each config runs in its own process tree with TOPRAK_PARAMS set, so module-level params never mix.
Seats are symmetric in this engine (seat 0 and seat 1 of a seed give the same banks), so one seat
per seed is used and more seeds buy more samples.
"""
import argparse
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("opp")
    ap.add_argument("--ours", default=os.path.join(REPO, "toprak_main.py"))
    ap.add_argument("--seeds", default="4000-4007")
    ap.add_argument("--workers-each", type=int, default=3)
    ap.add_argument("--config", action="append", required=True, help="name=JSON")
    args = ap.parse_args()
    procs = []
    for spec in args.config:
        name, _, js = spec.partition("=")
        env = dict(os.environ, TOPRAK_PARAMS=js or "{}", PYTHONIOENCODING="utf-8")
        cmd = [sys.executable, os.path.join(HERE, "agent2_kpi.py"), args.ours, args.opp, "--seeds", args.seeds,
               "--workers", str(args.workers_each), "--one-seat", "--detail"]
        procs.append((name, js, subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                                 text=True, encoding="utf-8", errors="replace")))
    for name, js, p in procs:
        out, _ = p.communicate()
        lines = [l for l in out.splitlines() if l.startswith(("vs ", "plants lost", "plant losses", "  day 14",
                                                                "  day 25"))]
        banks = [float(m) for m in re.findall(r'"ours": ([0-9.]+)', out)]
        theirs = [float(m) for m in re.findall(r'"theirs": ([0-9.]+)', out)]
        margins = [a - b for a, b in zip(banks, theirs)]
        print("== %s %s" % (name, js))
        print("   banks", " ".join("%.0f" % b for b in banks), " mean %.0f" % (sum(banks) / max(1, len(banks))))
        print("   margins", " ".join("%+.0f" % m for m in margins), " mean %+.0f  wins %d/%d" % (
            sum(margins) / max(1, len(margins)), sum(m > 0 for m in margins), len(margins)))
        for l in lines:
            print("  ", l.strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
