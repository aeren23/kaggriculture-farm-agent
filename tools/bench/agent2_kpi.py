#!/usr/bin/env python3
"""Execution / economy KPIs for Agent v2 (step18 §6.1), played closed-loop against an opponent.

Per episode (both seats per seed): final banks, plants lost (a PLANT tile that turns into WEED
without being harvested), animals lost (an animal tile that loses its animal without our HARVEST
touching the count -- escapes), unit-action mix (productive / PASS / MOVE), guard no-ops, herd,
empty tiles and money by day, fertilizer collected, and the slowest turn.

    python agent2_kpi.py <our entry .py> <opponent .py | pass> --seeds 4000-4003 [--workers N] [--detail]
"""
import argparse
import copy
import json
import os
import statistics as st
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PASS = {"farmer": ["PASS"], "hands": [], "market": []}
MOVES = ("NORTH", "SOUTH", "EAST", "WEST")


def _load(path):
    if path == "pass":
        return lambda obs, cfg=None: copy.deepcopy(PASS)
    from kaggle_environments.agent import get_last_callable
    path = os.path.abspath(path)
    cwd = os.getcwd()
    try:
        os.chdir(os.path.dirname(path))
        return get_last_callable(open(path, encoding="utf-8").read(), path=path)
    finally:
        os.chdir(cwd)


def pin_town():
    """Make the town's shop draws independent of the boards (docs/research/bench_rng_matched.py).

    The engine's end-of-day RNG draws one number per EMPTY tile for weeds and then picks the day's
    new shop, so two builds that leave different tiles empty meet different towns on the same seed
    -- a confound larger than most effects worth measuring. The patched spawn draws a constant
    board_size^2 numbers per farm with identical weed semantics. Set AGENT2_UNPINNED=1 to disable.
    """
    from kaggle_environments.envs.kaggriculture import kaggriculture as kg
    if os.environ.get("AGENT2_UNPINNED") or getattr(kg, "_agent2_pinned", False):
        return

    def spawn(farm, board_size, weed_chance, rng):
        for y in range(board_size):
            for x in range(board_size):
                roll = rng.random()
                if farm["tiles"][y][x] is None and roll < weed_chance:
                    farm["tiles"][y][x] = {"kind": "WEED"}

    kg._spawn_weeds = spawn
    kg._agent2_pinned = True


def episode(ours, opp, seed, seat):
    sys.path.insert(0, REPO)
    from kaggle_environments import make
    from kaggle_environments.envs.kaggriculture import kaggriculture as kg
    pin_town()
    cfg = {"episodeSteps": 720, "seed": int(seed)}
    if os.environ.get("AGENT2_START_MONEY"):           # what-if runs: a richer start for BOTH players
        cfg["startingMoney"] = int(os.environ["AGENT2_START_MONEY"])
    env = make("kaggriculture", configuration=cfg)
    env.reset(2)
    state = env.state
    agents = [None, None]
    agents[seat] = _load(ours)
    agents[1 - seat] = _load(opp)
    ops = Counter()
    loss_detail = Counter()
    plants_lost = animals_lost = 0
    by_day = {}
    slowest = 0.0
    fert = 0
    for step in range(719):
        for s in state:
            s.observation.step = step
        acts = []
        for i in (0, 1):
            t0 = time.perf_counter()
            try:
                a = agents[i](copy.deepcopy(state[i].observation), env.configuration)
            except Exception:
                a = PASS
            if i == seat:
                slowest = max(slowest, time.perf_counter() - t0)
            acts.append(copy.deepcopy(a) if isinstance(a, dict) else copy.deepcopy(PASS))
        mine = acts[seat]
        for u in [mine.get("farmer")] + list(mine.get("hands") or []):
            if isinstance(u, list) and u:
                ops["MOVE" if u[0] in MOVES else u[0]] += 1
        farm = state[0].observation.farms[seat]
        before = [[(t.get("kind"), t.get("animal")) if isinstance(t, dict) else t for t in row] for row in farm["tiles"]]
        before_full = [[dict(t) if isinstance(t, dict) else t for t in row] for row in farm["tiles"]]
        for i in (0, 1):
            state[i].action = acts[i]
        kg.interpreter(state, env)
        farm = state[0].observation.farms[seat]
        harvested = set()
        units = [farm["farmer"]] + list(farm["hands"])
        for y in range(10):
            for x in range(10):
                b = before[y][x]
                t = farm["tiles"][y][x]
                a_kind = (t.get("kind"), t.get("animal")) if isinstance(t, dict) else t
                if b and isinstance(b, tuple) and b[0] == "PLANT" and a_kind == ("WEED", None):
                    plants_lost += 1
                    bt = before_full[y][x]
                    cause = "unwatered" if (step + 1) % 24 == 0 and not bt.get("watered_today") and                         int(bt.get("consecutive_unwatered", 0)) >= 1 else "decay"
                    loss_detail[(bt.get("crop"), cause)] += 1
                if b and isinstance(b, tuple) and b[1] is not None and (a_kind is None or a_kind[1] is None):
                    animals_lost += 1
        for u in [mine.get("farmer")] + list(mine.get("hands") or []):
            if u == ["COLLECT_FERTILIZER"]:
                fert += 1
        if (step + 1) % 24 == 0:
            d = step // 24
            herd = sum(1 for row in farm["tiles"] for t in row if isinstance(t, dict) and "animal" in t)
            empty = sum(1 for row in farm["tiles"] for t in row if t is None)
            by_day[d] = (herd, empty, float(farm["money"]), len(farm["unlocked_quadrants"]))
    banks = [float(state[i].reward or 0) for i in (0, 1)]
    tel = {}
    try:
        import agent2.agent as A
        tel = A.TELEMETRY.get(seat, {})
    except Exception:
        pass
    total = sum(ops.values()) or 1
    return {"seed": seed, "seat": seat, "ours": banks[seat], "theirs": banks[1 - seat],
            "plants_lost": plants_lost, "animals_lost": animals_lost,
            "productive": 1 - (ops["PASS"] + ops["MOVE"]) / total, "pass": ops["PASS"] / total,
            "move": ops["MOVE"] / total, "ops": dict(ops), "noop": tel.get("noop", {}),
            "errors": {k: v for k, v in tel.items() if k.startswith("errors")},
            "by_day": by_day, "slowest_ms": slowest * 1000, "fert_collect": fert,
            "loss_detail": {"%s/%s" % k: v for k, v in loss_detail.items()}}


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
    ap.add_argument("ours")
    ap.add_argument("opp")
    ap.add_argument("--seeds", default="4000-4003")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--detail", action="store_true")
    ap.add_argument("--one-seat", action="store_true")
    args = ap.parse_args()
    jobs = [(args.ours, args.opp, s, seat) for s in _seeds(args.seeds) for seat in ((0,) if args.one_seat else (0, 1))]
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for f in as_completed([pool.submit(episode, *j) for j in jobs]):
            rows.append(f.result())
    rows.sort(key=lambda r: (r["seed"], r["seat"]))
    w = sum(r["ours"] > r["theirs"] for r in rows)
    print("vs %s: %dW/%d  bank ours med %.0f (min %.0f)  theirs med %.0f" % (
        os.path.basename(args.opp), w, len(rows), st.median(r["ours"] for r in rows),
        min(r["ours"] for r in rows), st.median(r["theirs"] for r in rows)))
    print("plants lost %s  animals lost %s  productive %.1f%%  PASS %.1f%%  MOVE %.1f%%  slowest %.0f ms" % (
        sum(r["plants_lost"] for r in rows), sum(r["animals_lost"] for r in rows),
        100 * st.mean(r["productive"] for r in rows), 100 * st.mean(r["pass"] for r in rows),
        100 * st.mean(r["move"] for r in rows), max(r["slowest_ms"] for r in rows)))
    noop = Counter()
    losses = Counter()
    for r in rows:
        noop.update(r["noop"])
        losses.update(r["loss_detail"])
    print("plant losses by crop/cause:", dict(losses))
    print("guard no-ops (all episodes): %s   errors: %s" % (dict(noop), [r["errors"] for r in rows if r["errors"]]))
    ops = Counter()
    for r in rows:
        ops.update(r["ops"])
    print("op totals / episode:", {k: round(v / len(rows)) for k, v in ops.most_common(14)})
    for d in (1, 3, 5, 7, 10, 14, 20, 25, 29):
        vals = [r["by_day"].get(str(d)) or r["by_day"].get(d) for r in rows]
        vals = [v for v in vals if v]
        if vals:
            print("  day %2d: herd %4.1f  empty %4.1f  money %8.0f  quads %.1f" % (
                d, st.mean(v[0] for v in vals), st.mean(v[1] for v in vals), st.median(v[2] for v in vals),
                st.mean(v[3] for v in vals)))
    if args.detail:
        for r in rows:
            print(json.dumps({k: r[k] for k in ("seed", "seat", "ours", "theirs", "plants_lost", "animals_lost")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
