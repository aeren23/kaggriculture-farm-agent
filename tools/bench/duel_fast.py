#!/usr/bin/env python3
"""Closed-loop duels between two agent files, driving `interpreter()` directly.

The seat-replay bench (`seat_replay.py`) plays a candidate against opponents we really met, but
those opponents are recordings and cannot react. This is the complement: both seats are live
agents, so an edge that only works against a script that cannot answer shows up here as nothing.
Every seed is played on both seats (the engine's weed RNG makes a mirror asymmetric, 09-13 log).

`verify` plays one seed both ways (this fast path and `env.run`) and requires identical banks --
the fast path is only worth having if it is the same computation (rule 6).

    python duel_fast.py run <candidate main.py> <opponent main.py> [more opponents...] --seeds 4000-4011 [--workers N] [--out f.jsonl]
    python duel_fast.py verify <agent A> <agent B> --seeds 4000
"""
import argparse
import copy
import importlib.util
import json
import os
import statistics as st
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PASS = {"farmer": ["PASS"], "hands": [], "market": []}
_SEQ = [0]


def _load_agent(candidate):
    """Load the candidate exactly as kaggle_environments does: exec the file into a fresh dict and
    take the LAST callable (`kaggle_environments.agent.get_last_callable`). Taking `module.agent`
    instead measures an inner layer for any package whose entry point is not named `agent` (the
    09-22 dmitriigluzdov package ends in `final_price_guard`/host-agnostic wrappers) -- and would
    miss a layer that accidentally makes some helper the last callable. A fresh exec per episode
    keeps module state from leaking between episodes."""
    from kaggle_environments.agent import get_last_callable
    _SEQ[0] += 1
    with open(candidate, encoding="utf-8") as fh:
        raw = fh.read()
    cwd = os.getcwd()
    try:
        os.chdir(os.path.dirname(os.path.abspath(candidate)))
        fn = get_last_callable(raw, path=os.path.abspath(candidate))
    finally:
        os.chdir(cwd)
    return fn, None


def play(path0, path1, seed, steps=720):
    """One episode, agent file path0 in seat 0 and path1 in seat 1. Returns final banks."""
    sys.path.insert(0, REPO)
    from kaggle_environments import make
    from kaggle_environments.envs.kaggriculture import kaggriculture as kg
    env = make("kaggriculture", configuration={"episodeSteps": steps, "seed": int(seed)})
    env.reset(2)
    state = env.state
    agents, names = [], []
    for p in (path0, path1):
        a, n = _load_agent(p)
        agents.append(a)
        names.append(n)
    try:
        for step in range(steps - 1):
            for s in state:
                s.observation.step = step
            acts = []
            for i in (0, 1):
                try:
                    a = agents[i](copy.deepcopy(state[i].observation), env.configuration)
                except Exception:
                    a = PASS
                acts.append(copy.deepcopy(a) if isinstance(a, dict) else copy.deepcopy(PASS))
            for i in (0, 1):
                state[i].action = acts[i]
            kg.interpreter(state, env)
            if env.done or all(s.status == "DONE" for s in state):
                break
    finally:
        for n in names:
            if n:
                sys.modules.pop(n, None)
    return [float(state[i].reward or 0) for i in (0, 1)]


def _job(cand, opp, seed, cand_seat):
    t0 = time.time()
    if cand_seat == 0:
        b = play(cand, opp, seed)
    else:
        b = play(opp, cand, seed)
    return {"opp": opp, "seed": seed, "cand_seat": cand_seat, "banks": b,
            "margin": b[cand_seat] - b[1 - cand_seat], "seconds": round(time.time() - t0, 1)}


def _seeds(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["run", "verify"])
    ap.add_argument("cand")
    ap.add_argument("opps", nargs="+")
    ap.add_argument("--seeds", default="4000-4007")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out")
    args = ap.parse_args()
    seeds = _seeds(args.seeds)

    if args.mode == "verify":
        sys.path.insert(0, REPO)
        from kaggle_environments import make
        opp = args.opps[0]
        for seed in seeds:
            fast = play(args.cand, opp, seed)
            env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed})
            env.run([args.cand, opp])
            slow = [float(env.state[i].reward or 0) for i in (0, 1)]
            ok = all(abs(a - b) < 0.5 for a, b in zip(fast, slow)) and min(fast) > 25000
            print("seed %d  fast %s  env.run %s  %s" % (seed, fast, slow, "MATCH" if ok else "DIFFER/DEAD"))
        return 0

    jobs = [(args.cand, o, s, seat) for o in args.opps for s in seeds for seat in (0, 1)]
    rows = []
    out = open(args.out, "a", encoding="utf-8") if args.out else None
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(_job, *j) for j in jobs]
        for i, f in enumerate(as_completed(futs), 1):
            try:
                r = f.result()
            except Exception as exc:
                print("  error %r" % (exc,), flush=True)
                continue
            rows.append(r)
            if out:
                out.write(json.dumps(r) + "\n")
                out.flush()
            if i % 12 == 0:
                print("  %d/%d  %.0fs" % (i, len(jobs), time.time() - t0), flush=True)
    if out:
        out.close()
    print("\ncandidate: %s" % args.cand)
    allm = []
    for o in args.opps:
        ms = [r["margin"] for r in rows if r["opp"] == o]
        if not ms:
            continue
        allm += ms
        w = sum(m > 0 for m in ms); l = sum(m < 0 for m in ms); t = len(ms) - w - l
        print("  vs %-60s %2dW-%2dL-%2dT  %5.1f%%  margin med %+7.0f"
              % (os.path.basename(os.path.dirname(o)) or o, w, l, t, 100.0 * (w + 0.5 * t) / len(ms),
                 st.median(ms)))
    if allm:
        w = sum(m > 0 for m in allm); l = sum(m < 0 for m in allm); t = len(allm) - w - l
        print("  OVERALL %dW-%dL-%dT  %.1f%%" % (w, l, t, 100.0 * (w + 0.5 * t) / len(allm)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
