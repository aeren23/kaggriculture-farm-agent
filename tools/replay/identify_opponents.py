#!/usr/bin/env python3
"""Which package is each opponent running? Put every candidate build in the opponent's seat.

For a live episode, the opponent's recorded observations are reproduced exactly by replaying both
recorded streams (same seed, same town). A build that *is* the opponent's package, dropped into
the opponent's seat while our side replays its recording, emits the opponent's recorded actions
turn for turn. So the number of turns on which a build's actions differ from the recording is a
behavioural distance, and the build with distance ~0 names the package -- without the opponent's
code, and far more discriminating than an opening hash (the whole current wave shares step 1).

The comparison stops early once a build has clearly diverged, so a full pool costs little.

    python identify_opponents.py <compact dir> --team "<our team>" --builds name=path,... [--episodes ids] [--workers N]
"""
import argparse
import copy
import importlib.util
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PASS = {"farmer": ["PASS"], "hands": [], "market": []}
_SEQ = [0]


def _load(path):
    import gzip
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def _agent(candidate):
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


def distance(rec_path, team, build, max_steps=720, stop_after=40):
    """Turns (up to max_steps) on which `build` in the opponent's seat differs from the recording."""
    sys.path.insert(0, REPO)
    from kaggle_environments import make
    from kaggle_environments.envs.kaggriculture import kaggriculture as kg
    rec = _load(rec_path)
    if team not in rec["teams"]:
        return None
    ours = rec["teams"].index(team)
    opp = 1 - ours
    shops = rec.get("shops") or []
    orig = kg._end_of_day

    def pinned(state, env, day):
        orig(state, env, day)
        if day + 1 < len(shops):
            state[0].observation.town["unlocked_shops"] = list(shops[day + 1])
    kg._end_of_day = pinned
    agent, modname = _agent(build)
    try:
        cfg = {k: v for k, v in rec["configuration"].items() if k != "seed"}
        cfg["seed"] = int(rec["seed"])
        env = make("kaggriculture", configuration=cfg)
        env.reset(2)
        state = env.state
        acts = rec["actions"]
        diff = 0
        first = None
        n = min(max_steps, len(acts) - 1)
        for step in range(n):
            for s in state:
                s.observation.step = step
            try:
                a = agent(copy.deepcopy(state[opp].observation), env.configuration)
            except Exception:
                a = PASS
            if a != acts[step + 1][opp]:
                diff += 1
                if first is None:
                    first = step + 1
                if diff >= stop_after:
                    break
            # both seats continue on the RECORDED actions, so the world stays the real one
            for i in (0, 1):
                ra = acts[step + 1][i]
                state[i].action = copy.deepcopy(ra) if isinstance(ra, dict) else copy.deepcopy(PASS)
            kg.interpreter(state, env)
            if env.done:
                break
    finally:
        kg._end_of_day = orig
        if modname:
            sys.modules.pop(modname, None)
    return {"episode": rec.get("episode"), "opp_team": rec["teams"][opp], "diff": diff,
            "first_diff": first, "checked": step + 1}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("compact_dir")
    ap.add_argument("--team", required=True)
    ap.add_argument("--builds", required=True)
    ap.add_argument("--episodes")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out")
    args = ap.parse_args()
    builds = dict(b.split("=", 1) for b in args.builds.split(","))
    files = [f for f in sorted(os.listdir(args.compact_dir)) if f.endswith(".json.gz") and not f.startswith("_")]
    if args.episodes:
        keep = set(args.episodes.split(","))
        files = [f for f in files if f.split(".")[0] in keep]
    jobs = [(os.path.join(args.compact_dir, f), b) for f in files for b in builds]
    res = {}
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(distance, p, args.team, builds[b]): (p, b) for p, b in jobs}
        for i, fut in enumerate(as_completed(futs), 1):
            p, b = futs[fut]
            try:
                r = fut.result()
            except Exception as exc:
                r = {"error": repr(exc)}
            if r:
                res.setdefault(os.path.basename(p).split(".")[0], {})[b] = r
            if i % 50 == 0:
                print("  %d/%d  %.0fs" % (i, len(jobs), time.time() - t0), flush=True)
    rows = []
    for ep, byb in res.items():
        ok = {b: r for b, r in byb.items() if "diff" in r}
        if not ok:
            continue
        best = min(ok, key=lambda b: (ok[b]["diff"], -(ok[b]["first_diff"] or 999)))
        rows.append({"episode": ep, "opp_team": next(iter(ok.values()))["opp_team"], "best": best,
                     "best_diff": ok[best]["diff"], "all": {b: ok[b]["diff"] for b in ok}})
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
    from collections import Counter
    exact = Counter(r["best"] for r in rows if r["best_diff"] == 0)
    close = Counter(r["best"] for r in rows if 0 < r["best_diff"] <= 5)
    far = sum(1 for r in rows if r["best_diff"] > 5)
    print("\nopponents identified over %d episodes:" % len(rows))
    for b in builds:
        print("  %-24s exact %3d   within 5 turns %3d" % (b, exact.get(b, 0), close.get(b, 0)))
    print("  no build within 5 turns: %d" % far)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
