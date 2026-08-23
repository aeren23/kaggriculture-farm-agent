#!/usr/bin/env python3
"""W-3's real trace surgery: swap the marginal 8 melon tiles to WHEAT, retimed correctly.

**Revision history, kept because both false starts are informative:**

1. First cut: change ONLY the crop identity in the six `BUY_SEED MELON` orders and eight
   `PLANT MELON` actions, touch nothing else -- reasoning that `WATER`/`HARVEST` act on
   whatever tile a unit stands on, so the existing schedule should "just work" for a
   faster-maturing crop. **Wrong, discovered by tracing one seed's tile states before
   trusting it.** The engine has an undocumented mechanic neither CLAUDE.md nor this
   project's prior research had found: `_decay_plants` / `max_lifespan_step` --
   `(planted_day + max_yield_day + 1) * turns_per_day`. Once the current step passes this,
   an UNHARVESTED plant loses 1 `yield_units` every 2 steps until it hits zero and
   auto-converts to WEED, independent of watering. MELON's `max_yield_day=12` gives it
   ~9 days of margin past its own `first_yield_day`, so the original melon-tuned harvest
   turn (day ~16-17) never collides with melon's lifespan cap. WHEAT's `max_yield_day=4`
   means its lifespan cap lands around day 11-12 -- **days before the unmoved melon-tuned
   HARVEST turn**, so the naive swap let every one of the 8 tiles decay to WEED, unharvested,
   before that HARVEST action ever fired. Zero yield, for the cost of 8 cheaper WHEAT seeds.
2. Second finding, same investigation: `WATER`'s yield-growth effect on a one-time crop is
   further gated to `window_start <= age_days <= max_yield_day` where
   `window_start = (max_yield_day + 1) // 2` (engine `_apply_unit_action`, "WATER" branch).
   For WHEAT that's age-days 2-4 only -- watering on the planting day or after day 4 keeps
   the plant alive but adds no yield. Unfertilized ceiling is therefore `1 (planting) + 3
   (one bonus/day for 3 in-window days) = 4` units, not the `max_yield=6` cap -- reaching 6
   needs fertilizer's `bonus=2`.

**This version retimes the HARVEST instead of leaving it where MELON needed it.** For each
of the 8 tiles, the LAST already-scripted `WATER` visit strictly before that tile's
`max_lifespan_step` is converted to `HARVEST` (chosen because a scripted WATER there
already proves the unit is physically standing on the tile at that turn -- no new
position has to be discovered or trusted). This costs that turn's yield increment (if the
turn falls inside the growth window) but guarantees the harvest actually fires before decay.
**The engine's "seed" configuration was found NOT to be reproducible** (same seed, fresh
process, three different games) while building this -- so the exact (turn, actor, tile)
triples below come from tracing real simulated position data for each of LOW and HIGH
separately (both experts plant the same 8 tiles at the same 6 BUY_SEED/8 PLANT script
turns, confirmed identical positions across independent traces), not derived from a single
"seed" that was assumed to reproduce.

**Ceiling, reasoned in advance rather than modelled from an unrelated rate:** 8 tiles x up
to 4 unfertilized units x WHEAT's un-crashable ~$25-30/unit is on the order of $700-950
total for the whole marginal batch -- a different (smaller, more defensible) number than
`step5-w3-melon-block-analysis.md` section 3's modelled ~$8,300, because that figure
applied a per-tile-day rate measured on established, presumably fertilized/multi-cycle
wheat elsewhere in the game to tiles that rate was never measured on (exactly the rule-9
substitution flagged in that doc as unverified). This script measures the real number.

**Still unresolved and only measured, not reasoned about:** whether the new WHEAT units
actually get SOLD. Nothing here adds a `SELL WHEAT` order -- harvested units land in
inventory, then shed via the end-of-day transfer, and this codebase's generic
shed-overflow guard (`agent_route/main.py` ~line 895-939) liquidates WHEAT as the LOWEST
priority item, only once the shed nears its 100-unit cap.

    .venv/Scripts/python.exe docs/research/bench_w3_wheat_swap.py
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

# Same window as bench_w3_marginal_melon_deletion.py -- the second melon batch's
# BUY_SEED (turns 121-151) and PLANT (turns 162-190), confirmed non-overlapping with the
# first batch (turns 0-20) or any other MELON reference in either script.
_SWAP_WINDOW = range(115, 200)

# Per-tile (turn, actor) of the LAST scripted WATER visit strictly before that tile's
# max_lifespan_step -- traced from real simulated position data (LOW: seed 1 vs
# "random"; HIGH: a "random"-opponent game observed to select the HIGH branch, since
# expert selection was found not to be a deterministic function of "seed" alone).
# `actor` follows `_trace_actor_action`'s own indexing: "farmer" or an index into `hands`.
_HARVEST_RETIME_LOW = {
    (247, 8), (224, 9), (248, 2), (272, 8), (248, 6), (273, 5), (250, 3), (276, 7),
}
_HARVEST_RETIME_HIGH = {
    (247, 8), (224, 9), (248, 2), (273, 5), (251, 6), (273, 8), (257, 2), (278, 7),
}


def _load_agent_module(name):
    spec = importlib.util.spec_from_file_location(name, MAIN_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _set_actor_action(step, actor, action):
    if actor == "farmer":
        step["farmer"] = action
        return
    hands = step.get("hands") or []
    if actor < len(hands):
        hands[actor] = action


def _swap_marginal_melon_to_wheat(module):
    """Change MELON -> WHEAT in the second batch's BUY_SEED/PLANT entries, and retime
    each tile's harvest to fire before WHEAT's shorter max_lifespan_step, in place."""
    swapped_buy_units = 0
    swapped_plants = 0
    retimed_harvests = 0
    for actions, retime_set in (
        (module._E279_LOW_ACTIONS, _HARVEST_RETIME_LOW),
        (module._E279_HIGH_ACTIONS, _HARVEST_RETIME_HIGH),
    ):
        for t in _SWAP_WINDOW:
            if t >= len(actions):
                continue
            step = actions[t]
            for order in (step.get("market") or []):
                if (isinstance(order, list) and len(order) >= 2
                        and order[0] == "BUY_SEED" and order[1] == "MELON"):
                    order[1] = "WHEAT"
                    swapped_buy_units += int(order[2]) if len(order) >= 3 else 0

            farmer = step.get("farmer")
            if isinstance(farmer, list) and farmer == ["PLANT", "MELON"]:
                step["farmer"] = ["PLANT", "WHEAT"]
                swapped_plants += 1
            hands = step.get("hands") or []
            for i, h in enumerate(hands):
                if isinstance(h, list) and h == ["PLANT", "MELON"]:
                    hands[i] = ["PLANT", "WHEAT"]
                    swapped_plants += 1

        for t, actor in retime_set:
            if t >= len(actions):
                continue
            _set_actor_action(actions[t], actor, ["HARVEST"])
            retimed_harvests += 1
    return swapped_buy_units, swapped_plants, retimed_harvests


def tile_counts(env, seat, day):
    """(melon_tiles, wheat_tiles) at end of `day`."""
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
    metrics = telemetry.collect_episode_metrics(
        env, seat, strategy_tag="bench-w3-wheat-swap",
        opponent=os.path.basename(opponent_path) if isinstance(opponent_path, str) else "callable")
    money = metrics.final_money
    ours = money[f"player{seat}"]
    theirs = money[f"player{1 - seat}"]
    melon8, wheat8 = tile_counts(env, seat, 8)
    melon12, wheat12 = tile_counts(env, seat, 12)
    melon20, wheat20 = tile_counts(env, seat, 20)
    return {
        "ours": ours, "theirs": theirs,
        "plost": metrics.plants_lost_unwatered, "alost": metrics.animals_lost_unfed,
        "melon_d8": melon8, "wheat_d8": wheat8,
        "melon_d12": melon12, "wheat_d12": wheat12,
        "melon_d20": melon20, "wheat_d20": wheat20,
    }


def summarize(rows):
    return {
        "bank": statistics.mean(r["ours"] for r in rows),
        "worst_bank": min(r["ours"] for r in rows),
        "margin": statistics.mean(r["ours"] - r["theirs"] for r in rows),
        "plost": sum(r["plost"] for r in rows),
        "alost": sum(r["alost"] for r in rows),
        "melon_d12": statistics.mean(r["melon_d12"] for r in rows),
        "wheat_d12": statistics.mean(r["wheat_d12"] for r in rows),
        "wheat_d20": statistics.mean(r["wheat_d20"] for r in rows),
    }


def main():
    seeds = (7000, 7001, 7002, 7003, 1, 2, 3, 5)
    arms = [("uncontested", "random"), ("contested", CLONE)]

    baseline_mod = _load_agent_module("agent_route_main_baseline_ws")
    variant_mod = _load_agent_module("agent_route_main_wheat_swap")
    swapped_units, swapped_plants, retimed = _swap_marginal_melon_to_wheat(variant_mod)
    print(f"variant built: swapped {swapped_units} BUY_SEED units, "
          f"{swapped_plants} PLANT actions MELON->WHEAT, retimed {retimed} harvests "
          f"(expect 16, 16, 16 -- 8 each in LOW/HIGH)\n")
    assert swapped_units == 16, f"expected 16, got {swapped_units}"
    assert swapped_plants == 16, f"expected 16, got {swapped_plants}"
    assert retimed == 16, f"expected 16, got {retimed}"

    print(f"ENGINE 1.32.7 (HINGE_GAIN={kg.HINGE_GAIN})")
    print(f"{len(seeds)} seeds x 2 seats x {len(arms)} arms x 2 variants = "
          f"{len(seeds) * 2 * len(arms) * 2} episodes\n")

    results = collections.defaultdict(list)
    for label, opponent in arms:
        for variant_name, mod in (("baseline", baseline_mod), ("w3_wheat_swap", variant_mod)):
            for seed in seeds:
                for seat in (0, 1):
                    row = play(mod.agent, opponent, seed, seat)
                    results[(label, variant_name)].append(row)
            r = summarize(results[(label, variant_name)])
            print(f"  {label:<12} {variant_name:<16} "
                  f"bank {r['bank']:>9,.0f}  worst {r['worst_bank']:>9,.0f}  "
                  f"margin {r['margin']:>+9,.0f}  "
                  f"melon@d12 {r['melon_d12']:>4.1f}  wheat@d12 {r['wheat_d12']:>4.1f}  "
                  f"wheat@d20 {r['wheat_d20']:>4.1f}  "
                  f"plost {r['plost']:>3}  alost {r['alost']:>3}")

    print("\n=== DELTA (variant - baseline), per arm ===")
    for label, _ in arms:
        b = summarize(results[(label, "baseline")])
        v = summarize(results[(label, "w3_wheat_swap")])
        print(f"  {label:<12} bank {v['bank'] - b['bank']:>+9,.0f}  "
              f"worst_bank {v['worst_bank'] - b['worst_bank']:>+9,.0f}  "
              f"margin {v['margin'] - b['margin']:>+9,.0f}  "
              f"plost {v['plost'] - b['plost']:>+4}  alost {v['alost'] - b['alost']:>+4}")


if __name__ == "__main__":
    main()
