#!/usr/bin/env python3
"""Bridge a searched genome onto the scale our shipping decisions are actually made on.

THE PROBLEM THIS SOLVES. The island GA's fitness is **bank against an idle opponent**.
Our submissions are decided by **head-to-head win rate against the live field**. Those
are different quantities on different scales, and this project has already paid for
confusing them twice in one week:

  * the route-table upgrade shipped on self-play plus bank margins and scored 1279.7;
  * every local ladder we own saturates at 100% win rate while we win 63.3% live.

So a GA number like "$63,946" cannot be compared to our agent's "$167,582 vs pass", and
neither can be compared to a live rating. The only comparison that has ever tracked live
results is margin against EXTERNAL opponents (docs/analyzes/w1-field-bench-2026-08-26.md),
and that is what this script produces.

WHAT IT DOES
  1. reads the best genome from a search (``state.json`` mid-run, ``best.json`` after),
  2. packages it with the library's own ``build_submission`` -- including its precheck
     battery (syntax, stdlib-only, smoke, SEAT 1, latency, determinism),
  3. runs it against the same opponents `bench_field.py` uses -- recorded live field
     opponents and reference agents -- plus head-to-head against our shipped build,
  4. reports margin and record on each, never a pooled number.

    ./.venv/Scripts/python.exe docs/research/ga_bridge.py --run <search_out_dir>
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
GA_DIR = os.path.join(REPO, "scratch", "ext", "kaggliculture-island-ga")
for _p in (HERE, REPO, GA_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from kaggle_environments import make                                    # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- use .venv/Scripts/python.exe")

from islandga.submit import build_submission                            # noqa: E402

SHIPPED = os.path.join(REPO, "agent_route", "main.py")
FIELD_DIR = os.path.join(HERE, "field_opponents")
# Mixed LOW- and HIGH-latching seeds: 7000/7001/7002 all latch the LOW expert, so a
# panel built only from them cannot exercise our shipped agent's HIGH arm at all.
SEEDS = (7000, 7001, 7002, 7003, 11, 16)


def best_genome(run_dir):
    """The best genome found so far: `best.json` if the run finished, else `state.json`."""
    best = os.path.join(run_dir, "best.json")
    state = os.path.join(run_dir, "state.json")
    if os.path.exists(best):
        blob = json.load(open(best, encoding="utf-8"))
        for key in ("genome", "best_genome"):
            if key in blob:
                return blob[key], f"best.json (run complete)", blob
    if os.path.exists(state):
        blob = json.load(open(state, encoding="utf-8"))
        return blob["best_genome"], f"state.json (mid-run, gen {blob.get('gen')})", blob
    raise SystemExit(f"no best.json or state.json under {run_dir}")


def play(agent_a, agent_b, seed, seat):
    """One episode; returns (a_bank, b_bank, statuses)."""
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000}, debug=False)
    env.run([agent_a, agent_b] if seat == 0 else [agent_b, agent_a])
    last = env.steps[-1]
    return (last[seat].get("reward"), last[1 - seat].get("reward"),
            [s["status"] for s in last])


def duel(agent, opponent, label, seeds=SEEDS):
    margins, bad = [], 0
    for seed in seeds:
        for seat in (0, 1):
            a, b, st = play(agent, opponent, seed, seat)
            if st[0] != "DONE" or st[1] != "DONE":
                bad += 1
            margins.append((a or 0) - (b or 0))
    wins = sum(1 for m in margins if m > 0)
    losses = sum(1 for m in margins if m < 0)
    print(f"  {label:30s} {wins:>2d}W-{losses:>2d}L-{len(margins)-wins-losses:>2d}T  "
          f"mean ${statistics.mean(margins):>+10,.0f}  worst ${min(margins):>+10,.0f}"
          f"{'  NON-DONE=' + str(bad) if bad else ''}")
    return statistics.mean(margins), wins, len(margins)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True, help="search output directory")
    parser.add_argument("--out", default=os.path.join(GA_DIR, "results", "bridge_agent"))
    parser.add_argument("--seeds", type=int, default=len(SEEDS))
    args = parser.parse_args()

    genome, provenance, blob = best_genome(args.run)
    print(f"=== genome from {provenance} ===")
    for key in ("best_gid", "best_fit", "gen", "games", "gen1_best"):
        if key in blob:
            print(f"  {key:12s} {blob[key]}")
    print(f"\n  NOTE: `best_fit` is BANK VS AN IDLE OPPONENT on the search's own screen")
    print(f"  panel. It is not a win rate, not a rating, and not comparable to our")
    print(f"  agent's bank. The numbers below are the comparable ones.\n")

    print("=== packaging with the library's precheck battery ===")
    built = build_submission(genome, args.out, note="ga_bridge")
    agent_path = os.path.join(args.out, "main.py")
    if isinstance(built, dict):
        for key, value in built.items():
            print(f"  {key}: {value}")
    if not os.path.exists(agent_path):
        raise SystemExit(f"build_submission produced no main.py in {args.out}")
    print(f"  built {agent_path} ({os.path.getsize(agent_path):,} bytes)")

    seeds = SEEDS[:args.seeds]
    print(f"\n=== head to head on the scale that decides submissions "
          f"({len(seeds)} seeds x 2 seats) ===")
    print("  positive margin = the SEARCHED agent is ahead\n")
    duel(agent_path, SHIPPED, "vs OUR SHIPPED BUILD", seeds)

    print()
    field = sorted(f for f in os.listdir(FIELD_DIR)
                   if f.startswith("field_") and f.endswith(".py"))[:3]
    for name in field:
        duel(agent_path, os.path.join(FIELD_DIR, name),
             f"vs {name[:-3]} (recorded live)", seeds)

    print()
    for label, opp in (("vs pass (floor check)", "pass"),):
        duel(agent_path, opp, label, seeds[:3])

    print("\n  Read the FIRST row. Everything else is context: our ladder saturates,")
    print("  so only the shipped-build comparison ranks a candidate for shipping.")


if __name__ == "__main__":
    main()
