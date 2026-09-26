#!/usr/bin/env python3
"""Hill-climb TOPRAK's policy numbers (agent2/params.py) on closed-loop margin against a real opponent.

Every evaluation plays `--seeds` pinned-town games against `--opp` (one seat) and scores the MEAN
MARGIN. One random parameter at a time is moved to a neighbouring value of its grid; a move is kept
when it improves the mean margin by more than `--min-gain`. Every `--validate-every` accepted moves
the incumbent is re-scored on held-out seeds and against a second opponent, so a drift that only
fits the training seeds shows up as a validation drop. State is appended to `--log` (JSON lines), so
a run can be stopped and resumed (`--resume`).

    python agent2_tune.py --opp build/cha22_submission.py --opp2 build/dmitrii_0922_submission.py \
        --seeds 4000-4007 --holdout 4100-4107 --evals 120 --log tune.jsonl
"""
import argparse
import json
import os
import random
import re
import statistics as st
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))

GRID = {
    "VALUE_STEP": [60, 80, 100, 130, 170],
    "ZONE_PENALTY": [200, 300, 400, 600, 900],
    "V_SURVIVE": [150, 250, 400, 600],
    "CARE_SHARE": [0.3, 0.45, 0.6, 0.8, 1.0],
    "ZONE_W_ANIMAL": [2.0, 3.0, 4.0, 5.0, 6.0],
    "ZONE_W_PLANT": [1.0, 1.5, 2.0, 2.5, 3.0],
    "HERD_TURNS_PER_ANIMAL": [3, 4, 5, 6, 7],
    "TURNS_PER_UNIT": [16, 19, 22, 25],
    "URGENT_HOUR": [14, 15, 17, 19, 21],
    "STEEP_PER_TURN": [4, 6, 8, 12, 16],
    "HIRES_AT_HOUR0": [5, 6, 7, 8],
    "WHEAT_BUY_BELOW": [0.3, 0.5, 0.8, 1.0],
    "WHEAT_BUY_UPTO": [1.0, 1.5, 2.0],
    "WHEAT_SELL_ABOVE": [2.0, 3.0, 4.0, 6.0],
    "MELON_RACE_SHARE": [0.25, 0.5, 0.75, 1.0],
    "MARGIN_WEIGHT": [0.5, 1.0, 1.5],
    "STRAWBERRY_ALT_VALUE": [200, 400, 800],
    "STRAWBERRY_BED_CREW_COST": [100, 150, 300],
    "CREW_COST_PER_ANIMAL_DAY": [10, 25, 50, 80],
    "LAND_CASH_BUFFER": [300, 800, 1500],
    "SEED_CASH_RESERVE": [100, 160, 300, 500],
    "HIRE_RESERVE": [100, 160, 300],
    "PICKUP_WHEAT_MAX": [6, 10, 14],
    "PICKUP_FERT_MAX": [3, 6, 10],
    "ANIMAL_HARVEST_PER_UNIT": [2, 5, 10, 20],
    "V_TILE_TURNOVER": [20, 40, 80, 150],
    "V_PLANT": [40, 80, 160],
    "V_DIG": [20, 40, 80],
    "V_BUILD": [30, 60, 120],
    "FERTILIZER_KEEP": [5, 10, 15, 25],
    "MAX_HANDS": [11, 12, 13],
    "MIN_HANDS": [4, 5, 6],
    "ACTIONS_PER_HAND": [8, 10, 12],
    "HARVEST_DEADLINE_HOUR": [12, 14, 16, 19],
    "SHED_PANIC": [60, 70, 80],
    "LAND_PLAN": [[[5, "NE"], [11, "SW"]], [[6, "NE"], [11, "SW"]], [[6, "NE"], [10, "SW"]], [[7, "NE"], [12, "SW"]]],
}


def _seeds(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            lo, hi = part.split("-")
            out += list(range(int(lo), int(hi) + 1))
        elif part:
            out.append(int(part))
    return out


def evaluate(overrides, opp, seeds, workers):
    env = dict(os.environ, TOPRAK_PARAMS=json.dumps(overrides), PYTHONIOENCODING="utf-8")
    cmd = [sys.executable, os.path.join(HERE, "agent2_kpi.py"), os.path.join(REPO, "toprak_main.py"), opp,
           "--seeds", ",".join(str(s) for s in seeds), "--workers", str(workers), "--one-seat", "--detail"]
    out = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=REPO).stdout
    ours = [float(m) for m in re.findall(r'"ours": ([0-9.]+)', out)]
    theirs = [float(m) for m in re.findall(r'"theirs": ([0-9.]+)', out)]
    if len(ours) != len(seeds):
        return None
    return st.mean(a - b for a, b in zip(ours, theirs))


def current_value(name):
    """The shipped default of a parameter, read from params.py without importing it."""
    src = open(os.path.join(REPO, "agent2", "params.py"), encoding="utf-8").read()
    m = re.search(r"^%s\s*=\s*(.+?)\s*(#.*)?$" % re.escape(name), src, re.M)
    if m:
        try:
            return eval(m.group(1), {})
        except Exception:
            return None
    m = re.search(r"^MIN_HANDS, MAX_HANDS = (\d+), (\d+)", src, re.M)
    if m and name in ("MIN_HANDS", "MAX_HANDS"):
        return int(m.group(1 if name == "MIN_HANDS" else 2))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--opp", required=True)
    ap.add_argument("--opp2", default="")
    ap.add_argument("--seeds", default="4000-4007")
    ap.add_argument("--holdout", default="4100-4107")
    ap.add_argument("--evals", type=int, default=100)
    ap.add_argument("--min-gain", type=float, default=400.0)
    ap.add_argument("--validate-every", type=int, default=4)
    ap.add_argument("--workers", type=int, default=11)
    ap.add_argument("--rng", type=int, default=1)
    ap.add_argument("--log", required=True)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()
    rng = random.Random(args.rng)
    seeds, hold = _seeds(args.seeds), _seeds(args.holdout)
    best, accepted = {}, 0
    if args.resume and os.path.exists(args.log):
        for line in open(args.log, encoding="utf-8"):
            row = json.loads(line)
            if row.get("kind") == "accept":
                best, accepted = row["config"], accepted + 1
    base = evaluate(best, args.opp, seeds, args.workers)
    print("incumbent %s -> train margin %+.0f" % (json.dumps(best), base), flush=True)
    log = open(args.log, "a", encoding="utf-8")
    log.write(json.dumps({"kind": "start", "config": best, "train": base}) + "\n")
    names = list(GRID)
    for i in range(args.evals):
        name = rng.choice(names)
        cur = best.get(name, current_value(name))
        opts = [v for v in GRID[name] if v != cur]
        if not opts:
            continue
        try:                                                    # prefer a neighbour of the current grid value
            k = GRID[name].index(cur)
            near = [GRID[name][j] for j in (k - 1, k + 1) if 0 <= j < len(GRID[name])]
            opts = near or opts
        except ValueError:
            pass
        val = rng.choice(opts)
        trial = dict(best)
        trial[name] = val
        score = evaluate(trial, args.opp, seeds, args.workers)
        verdict = "-"
        if score is not None and score > base + args.min_gain:
            best, base, verdict = trial, score, "ACCEPT"
            accepted += 1
            log.write(json.dumps({"kind": "accept", "config": best, "train": base, "move": [name, val]}) + "\n")
        log.write(json.dumps({"kind": "try", "move": [name, val], "score": score, "verdict": verdict}) + "\n")
        log.flush()
        print("%3d  %-26s %-10s -> %s  %s  (incumbent %+.0f)" % (
            i + 1, name, json.dumps(val)[:20], "%+.0f" % score if score is not None else "ERR", verdict, base), flush=True)
        if verdict == "ACCEPT" and accepted % args.validate_every == 0:
            v1 = evaluate(best, args.opp, hold, args.workers)
            v0 = evaluate({}, args.opp, hold, args.workers)
            v2 = evaluate(best, args.opp2, hold, args.workers) if args.opp2 else None
            w0 = evaluate({}, args.opp2, hold, args.workers) if args.opp2 else None
            print("   VALIDATION holdout vs opp: incumbent %+.0f vs default %+.0f%s" % (
                v1, v0, "   vs opp2: %+.0f vs %+.0f" % (v2, w0) if args.opp2 else ""), flush=True)
            log.write(json.dumps({"kind": "validate", "config": best, "opp": v1, "default": v0, "opp2": v2, "default2": w0}) + "\n")
            log.flush()
    print("final incumbent:", json.dumps(best))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
