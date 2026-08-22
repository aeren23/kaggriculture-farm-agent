"""P5-1 step 2 (docs/plans/priority-5/sheep-allocation.md): implement the per-species
feed-gate double-spend correction as a CANDIDATE, measure it at the shipped targets in
both directions, and decide whether it ships standalone.

**Result: NO-GO at the shipped targets (2 sheep / 16 cow). Not shipped.** Kept here as an
importable, monkeypatchable correction rather than a diff to `agent/routing.py`, because
P5-2's ratio sweep needs to test the cow/sheep ratio on a substrate that doesn't quietly
depend on the double-spend `sim_priority5_gate_double_spend.py` characterized -- per this
plan's own §3 method box (P4-4's lesson): monkeypatch a callable/attribute directly,
never reconstruct behaviour with `dataclasses.replace` after the fact.

Measured (8 seeds, both arms, shipped `_SHEEP_TARGET=2`/`COW_TARGET=16`, corrected gate
vs the real shipped `agent/routing.py`):

    mirror (decisive): $49,834 (shipped) -> $47,653 (corrected), -$2,181
                        sd $3,311 -> $2,863; worst $43,898 -> $43,372 (BELOW baseline's own worst)
    pass:               $68,221 (shipped) -> $64,911 (corrected), -$3,310
                        worst $61,852 -> $57,156
    health: 0/0 in both, both configurations.

Fails this plan's GO bar (mirror neutral-or-better; mirror worst >= $43,898) on both the
mean and the worst-seed clause. **This is not evidence the correction is wrong** -- it is
evidence the shipped baseline's herd size at 2 sheep / 16 cow already leans on 2
over-approved animals/season (`sim_priority5_gate_double_spend.py`: exactly 2 events/seed,
both arms, always days 15-20, zero measured losses from them). Removing that slack costs
money without buying back any of the safety margin it does not currently threaten at this
scale. Consistent with W2a/W2b/P3-2's precedent: a mechanically-correct fix to something
the shipped baseline quietly depends on can still lose.

**Use for P5-2:** call `apply(routing)` / `revert(routing)` to toggle the correction while
sweeping the sheep/cow ratio, so each ratio cell can be measured on BOTH substrates (the
real shipped gate, and this controlled one) rather than only the one the baseline happens
to have been tuned against.

    uv run python docs/research/sim_priority5_gate_correction.py   # reproduces the table above
"""
from __future__ import annotations

import os
import statistics
import sys
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import actions, constants, portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState, feedable_herd_growth  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

_ORIGINAL_ANIMAL_ORDERS = routing._animal_orders


def _corrected_animal_orders(
    metrics: EpisodeMetrics, budget: list[float], farm: dict[str, Any], private: dict[str, Any], intent: Any
) -> list[list[str]]:
    """The gate spent once per TURN, shared across species, instead of once per species.

    Byte-for-byte the same shape as the shipped function except for the headroom
    bookkeeping -- see this module's docstring and P5-1's result box for why this is not
    currently shipped.
    """
    orders: list[list[str]] = []
    shed = private["shed"]
    remaining_headroom = feedable_herd_growth(farm, shed, constants.SHED_CAPACITY)
    for animal, target in (
        ("GOOSE", intent.geese_target), ("SHEEP", intent.sheep_target), ("COW", intent.cow_target),
    ):
        if target <= 0 or remaining_headroom <= 0:
            continue
        carried = sum(inv.get(animal, 0) for inv in private.get("inventories", []))
        held_or_placed = shed.get(animal, 0) + carried + sum(
            1 for row in farm["tiles"] for tile in row
            if routing._is_animal(tile) and tile.get("animal") == animal
        )
        wanted = min(remaining_headroom, max(0, target - held_or_placed))
        if wanted <= 0:
            continue
        cost = constants.ANIMALS[animal]["cost"]
        max_buyable = int(budget[0] // cost)
        wanted = min(wanted, max_buyable)
        if wanted <= 0:
            continue
        guarded = actions.guarded_buy_shed_item(
            metrics, "BUY_ANIMAL", animal, wanted, shed, constants.SHED_CAPACITY,
            budget[0], cost,
        )
        if guarded != ["PASS"]:
            budget[0] -= wanted * cost
            remaining_headroom -= wanted
            orders.append(guarded)
    return orders


def apply(mod=routing) -> None:
    mod._animal_orders = _corrected_animal_orders


def revert(mod=routing) -> None:
    mod._animal_orders = _ORIGINAL_ANIMAL_ORDERS


def run_one(seed: int, mirror: bool) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": 30 * 24, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="p51fix", opponent="x", player_index=i) for i in (0, 1)}
    while not env.done:
        payloads = {}
        for index in (0, 1):
            if index == 1 and not mirror:
                payloads[index] = _PASS_ACTION
                continue
            parsed = state.parse_observation(env.state[index].observation)
            action, router_states[index] = routing.route_turn(
                parsed, portfolio.decide(parsed), metrics[index], router_states[index]
            )
            payloads[index] = action
        env.step([payloads[0], payloads[1]])
    collected = telemetry.collect_episode_metrics(env, 0, "p51fix", "x")
    return {"money": env.state[0].reward, "plost": collected.plants_lost_unwatered, "alost": collected.animals_lost_unfed}


def report(name, rows):
    money = [r["money"] for r in rows]
    print(f"  {name:24s} mean=${statistics.mean(money):>7.0f} sd=${statistics.pstdev(money):>6.0f} "
          f"worst=${min(money):>7.0f} plost={sum(r['plost'] for r in rows)} alost={sum(r['alost'] for r in rows)}",
          flush=True)


if __name__ == "__main__":
    print("Reference (shipped gate): pass $68,221 (sd $4,874, worst $61,852); "
          "mirror $49,834 (sd $3,311, worst $43,898); health 0/0\n")
    for arm, mirror in (("mirror", True), ("pass", False)):
        print(f"=== ARM: {arm} {'(DECISIVE)' if mirror else ''} ===")
        revert()
        rows_shipped = [run_one(s, mirror) for s in SEEDS]
        report("shipped gate", rows_shipped)
        apply()
        rows_corrected = [run_one(s, mirror) for s in SEEDS]
        report("corrected gate", rows_corrected)
        revert()
        print()
