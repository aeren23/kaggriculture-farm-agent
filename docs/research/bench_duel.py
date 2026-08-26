#!/usr/bin/env python3
"""W-1, the Duel Bench: measure DAMAGE TO THE OPPONENT, not just our own yield.

Motivation (docs/plans/step9-market-duel.md sec 0.1). Decomposing measurements this
project had already taken -- but never split -- showed:

    vs rancher_rita   melon 20->12    our D = -$8,751   their D = +$2
    vs clone          melon 20->12    our D =   -$199   their D = +$629

Two facts that indict how steps 7-8 were run: `rancher_rita` is essentially DECOUPLED
from us (an $8,751 change moved it by $2), and it is the opponent most of those steps
were measured against -- so those experiments were structurally incapable of measuring
anything but self-harm. Against a coupled opponent (`clone`) the margin swing was 76%
THEIR GAIN, not our loss.

The existing harnesses report our bank and the combined margin. That cannot distinguish
"we lost 12k" from "they gained 12k", which demand opposite responses. This one reports:

  * our bank delta and THEIR bank delta, separately, on every row
  * per-product estimated gross sell revenue for BOTH seats, so a mechanism that wins
    melon while losing wool is visible instead of netting to noise
  * a measured COUPLING coefficient per opponent (--coupling), so the opponent set can
    be weighted by how much it can be affected at all, rather than by assumption

Self-play is supported: pass an opponent as `variant:<name>` to play a built variant
against another. "Does the new build beat the one we currently ship" is the only
question a submission actually asks, and this project has never run it directly.

RNG note: market-order-only changes are RNG-safe and need no patch. Anything that can
change TILE OCCUPANCY must use --rng-matched (see bench_rng_matched.py), whose
shop-draw integrity check is reproduced here.

    ./.venv/Scripts/python.exe docs/research/bench_duel.py \
        --variants baseline,preempt_on --opponents clone,rancher_rita --seeds 6
    ./.venv/Scripts/python.exe docs/research/bench_duel.py --coupling --seeds 4
"""
from __future__ import annotations

import argparse
import os
import shutil
import statistics
import sys
import tempfile
from collections import Counter, defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "docs", "research"))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- use .venv/Scripts/python.exe")

from bench_strategy_1327 import build_variant, OPPONENT_PATHS, DEFAULT_SEEDS  # noqa: E402
from agent import telemetry  # noqa: E402

PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
            "EGG", "MILK", "WOOL", "FERTILIZER")

_ORIGINAL_SPAWN_WEEDS = kg._spawn_weeds


def _spawn_weeds_rng_matched(farm, board_size, weed_chance, rng):
    """Constant draw count regardless of occupancy -- see bench_rng_matched.py."""
    for y in range(board_size):
        for x in range(board_size):
            roll = rng.random()
            if farm["tiles"][y][x] is None and roll < weed_chance:
                farm["tiles"][y][x] = {"kind": "WEED"}


def sell_revenue_by_product(steps, seat):
    """Estimated gross sell revenue and units per product, for one seat.

    Uses the ORDER quantity times the price observed the turn before it resolved. This
    over-counts when the shed held less than the order asked for, so `units` is reported
    alongside `revenue` and a units mismatch between two arms is the signal that the
    estimate is drifting. Consistent between arms, so DELTAS are meaningful even where
    the absolute level is an upper bound.
    """
    units = Counter()
    revenue = Counter()
    for t in range(len(steps)):
        action = steps[t][seat].get("action") or {}
        if not isinstance(action, dict):
            continue
        prices = ((steps[max(0, t - 1)][0]["observation"].get("market") or {})
                  .get("prices") or {})
        for order in (action.get("market") or []):
            if (isinstance(order, list) and len(order) >= 3
                    and order[0] == "SELL" and order[1] in PRODUCTS):
                try:
                    n = int(order[2])
                except (TypeError, ValueError):
                    continue
                if n <= 0:
                    continue
                units[order[1]] += n
                revenue[order[1]] += n * float(prices.get(order[1]) or 0)
    return units, revenue


def resolve_agent(name, workdir):
    """`variant:<name>` builds a variant as the opponent (self-play); else a ref path."""
    if name.startswith("variant:"):
        return build_variant(name.split(":", 1)[1], workdir)
    if name not in OPPONENT_PATHS:
        raise SystemExit(f"unknown opponent {name!r}; have "
                         f"{sorted(OPPONENT_PATHS)} or variant:<name>")
    return OPPONENT_PATHS[name]


def play(agent_path, opponent_path, seed, seat):
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000,
    }, debug=False)
    agents = [agent_path, opponent_path] if seat == 0 else [opponent_path, agent_path]
    env.run(agents)
    m = telemetry.collect_episode_metrics(env, seat, strategy_tag="duel",
                                          opponent=os.path.basename(opponent_path))
    ours = m.final_money[f"player{seat}"]
    theirs = m.final_money[f"player{1 - seat}"]
    our_units, our_rev = sell_revenue_by_product(env.steps, seat)
    their_units, their_rev = sell_revenue_by_product(env.steps, 1 - seat)
    town = env.steps[-1][0]["observation"].get("town") or {}
    return {
        "ours": ours, "theirs": theirs, "margin": ours - theirs,
        "plost": m.plants_lost_unwatered, "alost": m.animals_lost_unfed,
        "our_rev": our_rev, "their_rev": their_rev,
        "our_units": our_units, "their_units": their_units,
        "shops": tuple(town.get("unlocked_shops") or ()),
    }


def aggregate(records):
    out = {
        "n": len(records),
        "W": sum(1 for r in records if r["margin"] > 0),
        "L": sum(1 for r in records if r["margin"] < 0),
        "T": sum(1 for r in records if r["margin"] == 0),
        "ours": statistics.mean(r["ours"] for r in records),
        "theirs": statistics.mean(r["theirs"] for r in records),
        "margin": statistics.mean(r["margin"] for r in records),
        "worst_margin": min(r["margin"] for r in records),
        "plost": sum(r["plost"] for r in records),
        "alost": sum(r["alost"] for r in records),
    }
    for side in ("our_rev", "their_rev"):
        agg = Counter()
        for r in records:
            for k, v in r[side].items():
                agg[k] += v / len(records)
        out[side] = agg
    return out


def run_matrix(variants, opponents, seeds, workdir):
    """-> {(variant, opponent): [record, ...]}, plus shop signatures for integrity."""
    results = {}
    shop_sigs = {}
    agent_paths = {v: build_variant(v, workdir) for v in variants}
    opp_paths = {o: resolve_agent(o, workdir) for o in opponents}
    for v in variants:
        for o in opponents:
            records = []
            for seed in seeds:
                for seat in (0, 1):
                    rec = play(agent_paths[v], opp_paths[o], seed, seat)
                    records.append(rec)
                    shop_sigs[(v, o, seed, seat)] = rec["shops"]
            results[(v, o)] = records
            a = aggregate(records)
            print(f"  {v:<28} vs {o:<22} {a['W']:>3}W-{a['L']:>3}L-{a['T']:>2}T  "
                  f"ours {a['ours']:>9,.0f}  theirs {a['theirs']:>9,.0f}  "
                  f"margin {a['margin']:>+10,.0f}  plost {a['plost']:>3}  alost {a['alost']:>3}")
    return results, shop_sigs


def report_decomposition(results, variants, opponents, shop_sigs, seeds, rng_matched):
    base = variants[0]
    print(f"\n=== DECOMPOSITION vs {base} — the number steps 7-8 never reported ===")
    print(f"  {'variant':<28} {'opponent':<22} {'our D':>11} {'their D':>11} "
          f"{'margin D':>11}  {'winrate':>8}")
    for v in variants[1:]:
        for o in opponents:
            b = aggregate(results[(base, o)])
            a = aggregate(results[(v, o)])
            wr = a["W"] / max(1, a["n"])
            print(f"  {v:<28} {o:<22} {a['ours']-b['ours']:>+11,.0f} "
                  f"{a['theirs']-b['theirs']:>+11,.0f} {a['margin']-b['margin']:>+11,.0f}  "
                  f"{wr:>7.1%}")

    print(f"\n=== PER-PRODUCT REVENUE SHIFT vs {base} (est. gross; ours | theirs) ===")
    for v in variants[1:]:
        for o in opponents:
            b = aggregate(results[(base, o)])
            a = aggregate(results[(v, o)])
            rows = []
            for p in PRODUCTS:
                dm = a["our_rev"].get(p, 0) - b["our_rev"].get(p, 0)
                dt = a["their_rev"].get(p, 0) - b["their_rev"].get(p, 0)
                if abs(dm) >= 250 or abs(dt) >= 250:
                    rows.append(f"{p}: {dm:+,.0f} | {dt:+,.0f}")
            print(f"  {v} vs {o}:")
            print("      " + ("   ".join(rows) if rows else "(no product moved >= $250)"))

    if rng_matched:
        print("\n=== SHOP-DRAW INTEGRITY (must be 100% for tile-touching variants) ===")
        for v in variants[1:]:
            for o in opponents:
                same = sum(1 for s in seeds for seat in (0, 1)
                           if shop_sigs[(v, o, s, seat)] == shop_sigs[(base, o, s, seat)])
                total = len(seeds) * 2
                print(f"  {v:<28} vs {o:<22} {same}/{total} "
                      f"{'OK' if same == total else '*** CONFOUNDED ***'}")


def report_coupling(results, opponents, probe):
    """Rank opponents by how much a fixed market perturbation moves THEIR bank."""
    print("\n=== COUPLING RANKING — how much can this opponent be affected at all? ===")
    print("  A near-zero coupling opponent is a REGRESSION GUARD, not a target: no")
    print("  market mechanism can ever show a gain against it.\n")
    print(f"  {'opponent':<22} {'their base':>11} {'their D':>10} {'our D':>10} "
          f"{'coupling':>9}")
    rows = []
    for o in opponents:
        b = aggregate(results[("baseline", o)])
        a = aggregate(results[(probe, o)])
        their_d = a["theirs"] - b["theirs"]
        our_d = a["ours"] - b["ours"]
        ratio = abs(their_d) / max(1.0, abs(our_d))
        rows.append((abs(their_d), o, b["theirs"], their_d, our_d, ratio))
    for _, o, tb, td, od, ratio in sorted(rows, reverse=True):
        print(f"  {o:<22} {tb:>11,.0f} {td:>+10,.0f} {od:>+10,.0f} {ratio:>9.2f}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--variants", default="baseline,preempt_on")
    p.add_argument("--opponents", default="clone,rancher_rita")
    p.add_argument("--seeds", type=int, default=6)
    p.add_argument("--rng-matched", action="store_true",
                   help="required for any variant that can change tile occupancy")
    p.add_argument("--coupling", action="store_true",
                   help="measure per-opponent coupling with a fixed market probe")
    p.add_argument("--probe", default="coupling_probe")
    args = p.parse_args()

    if args.rng_matched:
        kg._spawn_weeds = _spawn_weeds_rng_matched
        print("ENGINE PATCHED (RNG-matched): shop draw independent of tile occupancy\n")

    seeds = DEFAULT_SEEDS[:args.seeds]
    if args.coupling:
        variants = ["baseline", args.probe]
        opponents = sorted(OPPONENT_PATHS)
    else:
        variants = [v.strip() for v in args.variants.split(",") if v.strip()]
        opponents = [o.strip() for o in args.opponents.split(",") if o.strip()]

    print(f"{len(seeds)} seeds x 2 seats x {len(opponents)} opponents x "
          f"{len(variants)} variants = {len(seeds)*2*len(opponents)*len(variants)} episodes\n")

    workdir = tempfile.mkdtemp(prefix="duel_")
    try:
        results, shop_sigs = run_matrix(variants, opponents, seeds, workdir)
        if args.coupling:
            report_coupling(results, opponents, args.probe)
        else:
            report_decomposition(results, variants, opponents, shop_sigs, seeds,
                                 args.rng_matched)
    finally:
        kg._spawn_weeds = _ORIGINAL_SPAWN_WEEDS
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
