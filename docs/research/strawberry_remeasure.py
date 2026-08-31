#!/usr/bin/env python3
"""Re-measure the strawberry portfolio -- two things changed since it was rejected.

`simulation-results-strawberry-portfolio.md` (2026-08-15) rejected adding strawberry to
`_crop_targets`: every allocation lost, -$8,158 to -$24,204, with plant losses of 32-240.
It named two mechanisms:

  (a) SAME-DAY WATERING. A newly planted tile must be watered the same day or it becomes
      a WEED next morning, and the crew is already ~96.4% utilised in the hours-0-9
      planting window. Still true today; nothing has changed here.

  (b) THE 10-SLOT MARKET QUEUE. `_market_orders` built `land -> animals -> seeds ->
      wheat top-up -> sells` and truncated from the end, so a fourth BUY_SEED pushed the
      Phase 4c wheat top-up out of the queue. The herd fell 10.0 -> 7.6-9.0 and animals
      starved. **This was fixed on 2026-08-19**, four days after the experiment: the
      order is now `HIRE -> wheat top-up -> land -> animals -> seeds -> sells`, with the
      top-up ahead of seeds. Verified in `agent/routing.py::_market_orders` today.

So one of the two mechanisms behind the rejection no longer exists, and the experiment
has not been re-run since. That alone justifies re-measuring.

The second change is the metric. The original ran against `pass` and mirror and scored
BANK. This project spent 2026-08-26/27 establishing that neither is the quantity that
decides a submission: the rating is Elo-like and pays only for wins, our own bank is
UNCORRELATED with the result in the bucket we lose most (r = -0.08), and opponents drawn
from our own family rank candidates the OPPOSITE way from external ones (4/4 vs 9/9,
with live agreeing with the external group). So this scores MARGIN against external
opponents -- recorded live field agents and the reference ladder.

WHAT WOULD CHANGE A DECISION. If strawberry still loses, mechanism (a) is the whole cost
and we will have isolated it, which makes crew throughput the named target for any
executor work. If it now wins, the rejection was an artifact of a queue bug that has
since been fixed, and the field's ~42-tile strawberry position becomes reachable.

Prediction recorded before running: plant losses stay high (mechanism (a) is untouched),
so the most likely outcome is still a loss -- but a SMALLER one, and with the herd
intact, which is the diagnostic that separates the two mechanisms.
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
# Mixed LOW/HIGH-latching seeds, the panel `bench_field.py` uses.
SEEDS = (7000, 7001, 7002, 7003, 11, 16)


def make_agent(strawberry=0, melon=None):
    """v1 with a strawberry target injected into Layer A; Layer B untouched."""
    box = {"router": routing.RouterState(),
           "metrics": EpisodeMetrics(strategy_tag="straw_remeasure",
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
        if strawberry and not routing.planting_cutoff_passed("STRAWBERRY", parsed.day):
            targets["STRAWBERRY"] = strawberry
        intent = replace(intent, crop_targets=targets)
        action, box["router"] = routing.route_turn(
            parsed, intent, box["metrics"], box["router"])
        return action

    agent._metrics = box["metrics"]
    return agent


def opponent_callable(path):
    """Load an external opponent, adapting to either agent signature."""
    with open(path, encoding="utf-8") as fh:
        raw = get_last_callable(fh.read())
    argcount = getattr(getattr(raw, "__code__", None), "co_argcount", 2)
    return (lambda obs, cfg, _f=raw: _f(obs)) if argcount == 1 else raw


def play(build, opponent_path, seed, seat):
    """One episode against an external opponent; returns margin and health."""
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
        "straw": plantings.get("STRAWBERRY", 0),
        "melon": plantings.get("MELON", 0),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--allocations", default="0,8,15,25")
    args = parser.parse_args()
    seeds = SEEDS[:args.seeds]

    opponents = []
    for name in sorted(os.listdir(FIELD_DIR)):
        if name.startswith("field_") and name.endswith(".py"):
            opponents.append((name[:-3], os.path.join(FIELD_DIR, name)))
    opponents = opponents[:2]
    if not opponents:
        raise SystemExit("no external opponents in docs/research/field_opponents/")

    print("Scoring MARGIN against EXTERNAL opponents (recorded live field agents).")
    print("Bank vs pass and mirror self-play are NOT used: both were measured this week")
    print("to rank candidates the opposite way from live.\n")
    print(f"  opponents: {[n for n, _ in opponents]}")
    print(f"  seeds: {seeds} x 2 seats\n")

    allocations = [int(a) for a in args.allocations.split(",")]
    print(f"{'strawberry':>11s} {'margin':>11s} {'worst':>11s} {'W-L':>7s} "
          f"{'plost':>6s} {'alost':>6s} {'herd':>5s} {'planted':>8s}")
    baseline = None
    for alloc in allocations:
        recs = []
        for _name, path in opponents:
            for seed in seeds:
                for seat in (0, 1):
                    recs.append(play(lambda a=alloc: make_agent(strawberry=a),
                                     path, seed, seat))
        margin = statistics.mean(r["margin"] for r in recs)
        wins = sum(1 for r in recs if r["margin"] > 0)
        if baseline is None:
            baseline = margin
        print(f"{alloc:>11d} {margin:>+11,.0f} {min(r['margin'] for r in recs):>+11,.0f} "
              f"{f'{wins}-{len(recs)-wins}':>7s} "
              f"{sum(r['plost'] for r in recs):>6d} {sum(r['alost'] for r in recs):>6d} "
              f"{statistics.mean(r['herd'] for r in recs):>5.1f} "
              f"{statistics.mean(r['straw'] for r in recs):>8.1f}"
              f"{'' if alloc == allocations[0] else f'   vs base {margin-baseline:+,.0f}'}")

    print("\n  2026-08-15 measured -$8,158..-$24,204 with plant losses 32-240 and the")
    print("  herd collapsing 10.0 -> 7.6 (mechanism (b), the queue bug, since fixed).")
    print("  A herd that HOLDS at ~10 with losses still high isolates mechanism (a).")


if __name__ == "__main__":
    main()
