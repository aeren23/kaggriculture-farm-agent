#!/usr/bin/env python3
"""Measure a TOMATO allocation for the first time in this project -- it never has been.

The archaeology (2026-08-27): `CLAUDE.md` skips tomato "for the crew reason, not the
market reason" -- but that reason was borrowed wholesale from the strawberry rejection
(`simulation-results-strawberry-portfolio.md`, 2026-08-15) and tomato was never run on
its own. That rejection is itself stale as of today
(`strawberry-rejection-invalidated-2026-08-27.md`): its binding mechanism, the 10-slot
queue truncating the wheat top-up, was fixed on 2026-08-19 and the re-measured strawberry
result is roughly neutral, not a rout.

Three independent signals point at tomato specifically, none of which existed when the
crew-reason exclusion was written:

  * the 1.32.7 migration gave TOMATO a `hinge` scarcity curve -- 83-episode live replays
    show a mean end deficit of 253 units below I0 and prices reaching $721, with NOBODY
    in the observed field growing any tomato at all;
  * the margin-search GA converged on TOMATO 19-23 tiles independently on all four
    islands, unprompted;
  * our live losses are to opponents who grow tomato where our route grows zero.

Tomato is also mechanically cheaper than strawberry to test the same crew-throughput
question on: `first_yield_day` 8 vs 10, `interval` 1 vs 2 -- 4 productions complete in
12 days (day 8 + 3*1 + 1) against strawberry's 17 (day 10 + 3*2 + 1), so a tomato tile
turns over faster and should be less exposed to end-of-season stranding.

Same method as `strawberry_remeasure.py`: inject a crop target into v1's Layer A only,
leave Layer B untouched, score MARGIN against external opponents (not bank vs pass/mirror
-- both were shown this week to rank candidates the opposite way from live).
"""
from __future__ import annotations

import argparse
import os
import statistics
import sys
from collections import Counter
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
for _p in (HERE, REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from kaggle_environments import make                                    # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402
from kaggle_environments.agent import get_last_callable                 # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- use .venv/Scripts/python.exe")

from agent import constants, portfolio, routing, state                  # noqa: E402
from agent.telemetry import EpisodeMetrics                              # noqa: E402

FIELD_DIR = os.path.join(HERE, "field_opponents")
PASS_ACT = {"farmer": ["PASS"], "hands": [], "market": []}
SEEDS = (7000, 7001, 7002, 7003, 11, 16)


def make_agent(tomato=0, strawberry=0, melon=None):
    """v1 with a tomato (and optionally strawberry) target injected into Layer A."""
    box = {"router": routing.RouterState(),
           "metrics": EpisodeMetrics(strategy_tag="tomato_remeasure",
                                     opponent="external", player_index=0)}

    def agent(obs, config=None):
        parsed = state.parse_observation(obs)
        intent = portfolio.decide(parsed)
        targets = dict(intent.crop_targets)
        if melon is not None:
            if melon <= 0:
                targets.pop("MELON", None)
            elif "MELON" in targets:
                targets["MELON"] = melon
        if tomato and not routing.planting_cutoff_passed("TOMATO", parsed.day):
            targets["TOMATO"] = tomato
        if strawberry and not routing.planting_cutoff_passed("STRAWBERRY", parsed.day):
            targets["STRAWBERRY"] = strawberry
        intent = replace(intent, crop_targets=targets)
        action, box["router"] = routing.route_turn(
            parsed, intent, box["metrics"], box["router"])
        return action

    agent._metrics = box["metrics"]
    return agent


def opponent_callable(path):
    with open(path, encoding="utf-8") as fh:
        raw = get_last_callable(fh.read())
    argcount = getattr(getattr(raw, "__code__", None), "co_argcount", 2)
    return (lambda obs, cfg, _f=raw: _f(obs)) if argcount == 1 else raw


def play(build, opponent_path, seed, seat):
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000}, debug=False)
    env.reset(2)
    ours = build()
    theirs = opponent_callable(opponent_path)
    us, them = seat, 1 - seat
    while not env.done:
        # BUG FOUND 2026-08-27: this used to read env.state[0].observation for OUR
        # agent regardless of seat. When us=1 that hands our agent player 0's farm
        # view -- it believes it IS farm 0 while the engine applies its actions to
        # farm 1, a total seat mismatch. Banked $0 in every affected episode
        # (tomato_planted=0, herd=0), silently invalidating half of every sample
        # this harness produced (every seat=1 episode). Caught by an exact-repeat
        # pattern in paired deltas (-3,+7,-10 twice), not by an exception -- the
        # code ran without error the whole time.
        obs = dict(env.state[us].observation)
        shared = env.state[0].observation
        for key, value in shared.items():
            if obs.get(key) is None and key != "player":
                obs[key] = value
        try:
            a_us = ours(obs, env.configuration)
        except Exception:
            a_us = dict(PASS_ACT)
        obs_them = dict(env.state[them].observation)
        for key, value in shared.items():
            if obs_them.get(key) is None and key != "player":
                obs_them[key] = value
        try:
            a_them = theirs(obs_them, env.configuration)
        except Exception:
            a_them = dict(PASS_ACT)
        env.step([a_us, a_them] if seat == 0 else [a_them, a_us])
    metrics = ours._metrics
    plantings = Counter()
    for step in env.steps:
        action = step[us].get("action") or {}
        for unit in [action.get("farmer")] + list(action.get("hands") or []):
            if isinstance(unit, list) and len(unit) > 1 and unit[0] == "PLANT":
                plantings[unit[1]] += 1
    farm = env.steps[-1][0]["observation"]["farms"][us]
    herd = sum(1 for row in farm["tiles"] for t in row
               if isinstance(t, dict) and t.get("animal"))
    return {
        "margin": (env.state[us].reward or 0) - (env.state[them].reward or 0),
        "ours": env.state[us].reward or 0,
        "plost": metrics.plants_lost_unwatered,
        "alost": metrics.animals_lost_unfed,
        "herd": herd,
        "tomato": plantings.get("TOMATO", 0),
        "melon": plantings.get("MELON", 0),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--allocations", default="0,8,15,25")
    parser.add_argument("--drop-melon", action="store_true",
                        help="also zero MELON, as strawberry_remeasure.py did -- makes "
                             "room in the planting queue so the tomato target isn't "
                             "starved by a larger existing deficit")
    args = parser.parse_args()
    seeds = SEEDS[:args.seeds]
    melon = 0 if args.drop_melon else None

    opponents = []
    for name in sorted(os.listdir(FIELD_DIR)):
        if name.startswith("field_") and name.endswith(".py"):
            opponents.append((name[:-3], os.path.join(FIELD_DIR, name)))
    opponents = opponents[:2]
    if not opponents:
        raise SystemExit("no external opponents in docs/research/field_opponents/")

    print("Scoring MARGIN against EXTERNAL opponents (recorded live field agents).")
    print("Bank vs pass/mirror is NOT used -- shown this week to rank the opposite way")
    print("from live.\n")
    print(f"  opponents: {[n for n, _ in opponents]}   melon dropped: {args.drop_melon}")
    print(f"  seeds: {seeds} x 2 seats\n")

    allocations = [int(a) for a in args.allocations.split(",")]
    print(f"{'tomato':>7s} {'margin':>11s} {'worst':>11s} {'W-L':>7s} "
          f"{'plost':>6s} {'alost':>6s} {'herd':>5s} {'planted':>8s}")
    baseline = None
    for alloc in allocations:
        recs = []
        for _name, path in opponents:
            for seed in seeds:
                for seat in (0, 1):
                    recs.append(play(lambda a=alloc: make_agent(tomato=a, melon=melon),
                                     path, seed, seat))
        margin = statistics.mean(r["margin"] for r in recs)
        wins = sum(1 for r in recs if r["margin"] > 0)
        if baseline is None:
            baseline = margin
        print(f"{alloc:>7d} {margin:>+11,.0f} {min(r['margin'] for r in recs):>+11,.0f} "
              f"{f'{wins}-{len(recs)-wins}':>7s} "
              f"{sum(r['plost'] for r in recs):>6d} {sum(r['alost'] for r in recs):>6d} "
              f"{statistics.mean(r['herd'] for r in recs):>5.1f} "
              f"{statistics.mean(r['tomato'] for r in recs):>8.1f}"
              f"{'' if alloc == allocations[0] else f'   vs base {margin-baseline:+,.0f}'}")

    print("\n  Never measured before today. Tomato's lifetime (first_yield_day 8,")
    print("  interval 1) completes 4 productions in 12 days vs strawberry's 17, so it")
    print("  should be less exposed to end-of-season stranding.")


if __name__ == "__main__":
    main()
