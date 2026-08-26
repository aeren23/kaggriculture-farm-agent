#!/usr/bin/env python3
"""RNG-MATCHED benchmark harness: measure tile-touching agent changes without the
shop-draw confound that invalidates the naive A/B.

WHY THIS EXISTS (found 2026-08-25, W-B.1):
`_spawn_weeds` calls `rng.random()` **only for tiles that are `None`**:

    if farm["tiles"][y][x] is None and rng.random() < weed_chance:

Python short-circuits, so the NUMBER of RNG draws consumed each day equals the number of
empty tiles across both farms. The very next thing `_end_of_day` does with that same
`random.Random((seed*1_000_003) ^ day)` is pick the day's shop unlock. **Therefore any
agent change that alters tile occupancy shifts the entire shop-unlock sequence.**

Measured impact, baseline vs a variant that merely deletes 8 melon plantings:
  seed 1  baseline shops: ... ICE_CREAM_SHOP x3, SMOOTHIE_SHOP ...  -> strawberry $49,859, milk $80,878
  seed 1  variant  shops: ... PET_CAFE x2, FARMERS_MARKET x2 ...    -> strawberry $15,732, milk $17,960
That is a **-$95,593** swing on IDENTICAL sell volumes (254 strawberry units in both) --
entirely a demand-side price effect from a different town, roughly 20x larger than the
land-use effect the experiment was trying to measure.

`step8-close-the-field-gap.md` sec 2.2 flagged this hazard but prescribed only an
expert-branch check (LOW vs HIGH). **That check is insufficient**: the shop draw changes
freely while the branch stays LOW, so a "branch=ok" result is not evidence of a clean
comparison.

THE FIX: patch `_spawn_weeds` so it consumes a CONSTANT number of draws per farm per day
(board_size^2) regardless of occupancy. Weed spawning keeps identical semantics and
identical per-tile probability; only the draw *count* becomes occupancy-independent, so
the downstream shop draw is byte-identical between arms for a given seed.

This changes the measurement instrument, not the agent. Absolute banks are NOT comparable
to live play or to prior numbers taken on the unpatched engine; **paired deltas between
two arms measured here are the point**, and they are clean in a way the unpatched harness
cannot be for any tile-touching change.

    ./.venv/Scripts/python.exe docs/research/bench_rng_matched.py \
        --variants baseline,wB1_melon_delete_only --opponents rancher_rita --seeds 6
"""
from __future__ import annotations

import argparse
import os
import shutil
import statistics
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "docs", "research"))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- use .venv/Scripts/python.exe")

from bench_strategy_1327 import build_variant, OPPONENT_PATHS, DEFAULT_SEEDS  # noqa: E402
from agent import telemetry  # noqa: E402

_ORIGINAL_SPAWN_WEEDS = kg._spawn_weeds


def _spawn_weeds_rng_matched(farm, board_size, weed_chance, rng):
    """Identical weed semantics; constant RNG draw count regardless of occupancy.

    The draw is taken FIRST, unconditionally, so the number of values pulled from `rng`
    is always board_size^2 -- decoupling the downstream shop-unlock draw from how many
    tiles the agent happens to have left empty.
    """
    for y in range(board_size):
        for x in range(board_size):
            roll = rng.random()
            if farm["tiles"][y][x] is None and roll < weed_chance:
                farm["tiles"][y][x] = {"kind": "WEED"}


def shop_signature(env, seat=0):
    town = (env.steps[-1][seat if seat < 1 else 0][0] if False else
            env.steps[-1][0]["observation"].get("town")) or {}
    return tuple(town.get("unlocked_shops") or ())


def play(agent_path, opponent_path, seed, seat):
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000,
    }, debug=False)
    agents = [agent_path, opponent_path] if seat == 0 else [opponent_path, agent_path]
    env.run(agents)
    m = telemetry.collect_episode_metrics(
        env, seat, strategy_tag="rng-matched", opponent=os.path.basename(opponent_path))
    ours = m.final_money[f"player{seat}"]
    theirs = m.final_money[f"player{1 - seat}"]
    town = env.steps[-1][0]["observation"].get("town") or {}
    return (ours, theirs, m.plants_lost_unwatered, m.animals_lost_unfed,
            tuple(town.get("unlocked_shops") or ()))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--variants", default="baseline,wB1_melon_delete_only")
    p.add_argument("--opponents", default="rancher_rita")
    p.add_argument("--seeds", type=int, default=6)
    p.add_argument("--unpatched", action="store_true",
                   help="run WITHOUT the RNG fix, to demonstrate the confound")
    args = p.parse_args()

    if not args.unpatched:
        kg._spawn_weeds = _spawn_weeds_rng_matched
        print("ENGINE PATCHED: _spawn_weeds draws a constant board_size^2 per farm/day")
        print("  -> shop-unlock sequence is now independent of tile occupancy\n")
    else:
        print("UNPATCHED (live-identical RNG; tile-touching comparisons are confounded)\n")

    seeds = DEFAULT_SEEDS[:args.seeds]
    variants = [v.strip() for v in args.variants.split(",") if v.strip()]
    opponents = [o.strip() for o in args.opponents.split(",") if o.strip()]

    workdir = tempfile.mkdtemp(prefix="rngmatch_")
    try:
        paths = {v: build_variant(v, workdir) for v in variants}
        base = variants[0]
        shop_sigs = {}
        results = {}
        for v in variants:
            for opp in opponents:
                margins, banks, plosts, alosts = [], [], [], []
                wins = losses = ties = 0
                for seed in seeds:
                    for seat in (0, 1):
                        ours, theirs, pl, al, shops = play(
                            paths[v], OPPONENT_PATHS[opp], seed, seat)
                        shop_sigs[(v, opp, seed, seat)] = shops
                        margins.append(ours - theirs)
                        banks.append(ours)
                        plosts.append(pl)
                        alosts.append(al)
                        wins += ours > theirs
                        losses += ours < theirs
                        ties += ours == theirs
                results[(v, opp)] = {
                    "W": wins, "L": losses, "T": ties,
                    "margin": statistics.mean(margins),
                    "bank": statistics.mean(banks),
                    "worst_bank": min(banks),
                    "plost": sum(plosts), "alost": sum(alosts),
                    "margins": margins,
                }
                r = results[(v, opp)]
                print(f"  {v:<32} vs {opp:<13} {r['W']:>3}W-{r['L']:>3}L-{r['T']:>2}T  "
                      f"margin {r['margin']:>+11,.0f}  bank {r['bank']:>9,.0f}  "
                      f"worst {r['worst_bank']:>9,.0f}  plost {r['plost']:>3}  alost {r['alost']:>3}")

        # --- the integrity check this harness exists to make possible ---
        print("\n=== SHOP-DRAW INTEGRITY CHECK (must be 100% for the deltas to mean anything) ===")
        for opp in opponents:
            for v in variants[1:]:
                same = sum(1 for seed in seeds for seat in (0, 1)
                           if shop_sigs[(v, opp, seed, seat)] == shop_sigs[(base, opp, seed, seat)])
                total = len(seeds) * 2
                flag = "OK" if same == total else "*** CONFOUNDED ***"
                print(f"  {v:<32} vs {base:<20} shops identical in {same}/{total}  {flag}")

        print("\n=== PAIRED DELTA vs %s ===" % base)
        for opp in opponents:
            for v in variants[1:]:
                d = [a - b for a, b in zip(results[(v, opp)]["margins"],
                                           results[(base, opp)]["margins"])]
                sd = statistics.stdev(d) if len(d) > 1 else 0.0
                print(f"  {v:<32} vs {opp:<13} mean delta {statistics.mean(d):>+11,.0f}  "
                      f"sd {sd:>10,.0f}  wins {sum(1 for x in d if x > 0)}/{len(d)}")
    finally:
        kg._spawn_weeds = _ORIGINAL_SPAWN_WEEDS
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
