#!/usr/bin/env python3
"""W-3 §5's cheap first experiment: delete the marginal 8-tile melon batch and measure
what actually happens, rather than trace-surgery a replacement crop on a hypothesis.

`docs/plans/step5-w3-melon-block-analysis.md` proposed converting these tiles to TOMATO
or WHEAT, but flagged both swaps as trace surgery (new PLANT/harvest actions, retimed).
Before doing that work, §5 proposed the cheapest possible test: delete the batch's six
`BUY_SEED MELON` orders (turns 121-151) and eight `PLANT MELON` actions (turns 162-190)
and see whether the agent's existing `_weed_repair_action` runtime guard backfills the
now-empty tiles with anything.

**Reading `_weed_repair_action` (agent_route/main.py:321-361) answers this analytically
before any run**: it only intercepts an intended `PLANT`/`BUILD_PASTURE` action aimed at
a tile whose CURRENT kind is `"WEED"` (a previously-planted, now-dead tile). Deleting the
PLANT action means no PLANT is ever intended at that tile, so the guard's trigger
condition never fires -- these tiles were never planted, so they're never `WEED` either.
No other code path in `agent_route/main.py` issues a dynamic `PLANT` (grep confirms only
one call site). **Prediction: outcome 2 from §5 -- the tiles are left idle.** This script
runs it anyway to get the real dollar cost, which is the actual point of the experiment
(the tile-idle outcome was explicitly "still worth knowing" in §5).

Mutates `_E279_LOW_ACTIONS`/`_E279_HIGH_ACTIONS` in place on a freshly-imported copy of
`agent_route/main.py` (module-per-run via importlib, so the shipped file on disk is never
touched) -- no compressed-blob regeneration needed since the trace is decompressed into
plain Python lists at import time and both names alias/are read fresh on every `agent()`
call (`agent_route/main.py:1498`).

    .venv/Scripts/python.exe docs/research/bench_w3_marginal_melon_deletion.py
"""
from __future__ import annotations

import collections
import importlib.util
import os
import statistics
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is not 1.32.7 (no HINGE_GAIN) -- point PYTHONPATH at the "
                      "1.32.7 kaggle_environments tree before running this.")

from agent import telemetry  # noqa: E402

MAIN_PATH = os.path.join(REPO, "agent_route", "main.py")
CLONE = os.path.join(REPO, "scratch", "ext", "decoded", "main_3094.py")

# The second melon batch: BUY_SEED at turns 121-151, PLANT at turns 162-190 (confirmed
# by direct enumeration of both _E279_LOW_ACTIONS and _E279_HIGH_ACTIONS -- see the
# scan in the session that produced this script). The window is wide on purpose so the
# deletion is robust to the off-by-a-few-turns kind of mistake, not because the batch
# actually spans it: turns 0-20 (first batch) and 121-190 (second) do not overlap, and
# no other MELON buy/plant occurs anywhere else in either script.
_DELETE_WINDOW = range(115, 200)


def _load_agent_module(name):
    spec = importlib.util.spec_from_file_location(name, MAIN_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _delete_marginal_melon_batch(module):
    """Remove the second batch's BUY_SEED MELON orders and PLANT MELON actions in place."""
    removed_buy_units = 0
    removed_plants = 0
    for actions in (module._E279_LOW_ACTIONS, module._E279_HIGH_ACTIONS):
        for t in _DELETE_WINDOW:
            if t >= len(actions):
                continue
            step = actions[t]
            market = step.get("market") or []
            kept = []
            for order in market:
                if (isinstance(order, list) and len(order) >= 2
                        and order[0] == "BUY_SEED" and order[1] == "MELON"):
                    removed_buy_units += int(order[2]) if len(order) >= 3 else 0
                    continue
                kept.append(order)
            step["market"] = kept

            farmer = step.get("farmer")
            if isinstance(farmer, list) and farmer == ["PLANT", "MELON"]:
                step["farmer"] = ["PASS"]
                removed_plants += 1
            hands = step.get("hands") or []
            new_hands = []
            for h in hands:
                if isinstance(h, list) and h == ["PLANT", "MELON"]:
                    new_hands.append(["PASS"])
                    removed_plants += 1
                else:
                    new_hands.append(h)
            step["hands"] = new_hands
    return removed_buy_units, removed_plants


def melon_and_wheat_tile_counts(env, seat, day):
    """(melon_tiles, wheat_tiles, empty_tiles_in_second_batch_footprint) at end of `day`."""
    turn = min(day * 24 + 23, len(env.steps) - 1)
    tiles = env.steps[turn][0]["observation"]["farms"][seat]["tiles"]
    melon = wheat = 0
    for row in tiles:
        for t in row:
            if isinstance(t, dict) and t.get("kind") == "PLANT":
                if t.get("crop") == "MELON":
                    melon += 1
                elif t.get("crop") == "WHEAT":
                    wheat += 1
    return melon, wheat


def play(agent_callable, opponent_path, seed, seat):
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000,
    }, debug=False)
    agents = [agent_callable, opponent_path] if seat == 0 else [opponent_path, agent_callable]
    env.run(agents)
    our_seat = seat
    metrics = telemetry.collect_episode_metrics(
        env, our_seat, strategy_tag="bench-w3-melon-deletion",
        opponent=os.path.basename(opponent_path) if isinstance(opponent_path, str) else "callable")
    money = metrics.final_money
    ours = money[f"player{our_seat}"]
    theirs = money[f"player{1 - our_seat}"]
    melon10, wheat10 = melon_and_wheat_tile_counts(env, our_seat, 10)
    melon20, wheat20 = melon_and_wheat_tile_counts(env, our_seat, 20)
    return {
        "ours": ours, "theirs": theirs,
        "plost": metrics.plants_lost_unwatered, "alost": metrics.animals_lost_unfed,
        "melon_d10": melon10, "wheat_d10": wheat10,
        "melon_d20": melon20, "wheat_d20": wheat20,
    }


def summarize(rows):
    return {
        "bank": statistics.mean(r["ours"] for r in rows),
        "worst_bank": min(r["ours"] for r in rows),
        "margin": statistics.mean(r["ours"] - r["theirs"] for r in rows),
        "plost": sum(r["plost"] for r in rows),
        "alost": sum(r["alost"] for r in rows),
        "melon_d20": statistics.mean(r["melon_d20"] for r in rows),
        "wheat_d20": statistics.mean(r["wheat_d20"] for r in rows),
    }


def main():
    seeds = (7000, 7001, 7002, 7003, 1, 2, 3, 5)
    arms = [("uncontested", "random"), ("contested", CLONE)]

    baseline_mod = _load_agent_module("agent_route_main_baseline")
    variant_mod = _load_agent_module("agent_route_main_w3_deletion")
    removed_units, removed_plants = _delete_marginal_melon_batch(variant_mod)
    print(f"variant built: removed {removed_units} BUY_SEED MELON units, "
          f"{removed_plants} PLANT MELON actions (expect 16 and 16 -- 8 each in "
          f"_E279_LOW_ACTIONS and _E279_HIGH_ACTIONS)\n")
    assert removed_units == 16, f"expected 16 melon seed units removed, got {removed_units}"
    assert removed_plants == 16, f"expected 16 PLANT MELON actions removed, got {removed_plants}"

    print(f"ENGINE 1.32.7 (HINGE_GAIN={kg.HINGE_GAIN})")
    print(f"{len(seeds)} seeds x 2 seats x {len(arms)} arms x 2 variants = "
          f"{len(seeds) * 2 * len(arms) * 2} episodes\n")

    results = collections.defaultdict(list)
    for label, opponent in arms:
        for variant_name, mod in (("baseline", baseline_mod), ("w3_no_marginal_melon", variant_mod)):
            for seed in seeds:
                for seat in (0, 1):
                    row = play(mod.agent, opponent, seed, seat)
                    results[(label, variant_name)].append(row)
            r = summarize(results[(label, variant_name)])
            print(f"  {label:<12} {variant_name:<22} "
                  f"bank {r['bank']:>9,.0f}  worst {r['worst_bank']:>9,.0f}  "
                  f"margin {r['margin']:>+9,.0f}  "
                  f"melon@d20 {r['melon_d20']:>4.1f}  wheat@d20 {r['wheat_d20']:>4.1f}  "
                  f"plost {r['plost']:>3}  alost {r['alost']:>3}")

    print("\n=== DELTA (variant - baseline), per arm ===")
    for label, _ in arms:
        b = summarize(results[(label, "baseline")])
        v = summarize(results[(label, "w3_no_marginal_melon")])
        print(f"  {label:<12} bank {v['bank'] - b['bank']:>+9,.0f}  "
              f"worst_bank {v['worst_bank'] - b['worst_bank']:>+9,.0f}  "
              f"margin {v['margin'] - b['margin']:>+9,.0f}  "
              f"melon@d20 {v['melon_d20'] - b['melon_d20']:>+5.1f}  "
              f"wheat@d20 {v['wheat_d20'] - b['wheat_d20']:>+5.1f}  "
              f"plost {v['plost'] - b['plost']:>+4}  alost {v['alost'] - b['alost']:>+4}")


if __name__ == "__main__":
    main()
