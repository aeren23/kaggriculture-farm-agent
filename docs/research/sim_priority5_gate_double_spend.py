"""P5-1 step 1 (docs/plans/priority-5/sheep-allocation.md): characterize the per-species
feed-gate double-spend at the SHIPPED targets. Measurement only -- no production code
touched, no override applied. 8 seeds, both arms.

`feedable_herd_growth(farm, shed, wanted)` is called once per species inside
`_animal_orders`' GOOSE/SHEEP/COW loop, against the same unmutated `farm`/`shed` each
time -- so the gate's headroom (`shed_wheat // 3 - herd`) can be granted in full to more
than one species in the same turn. This script instruments a real episode to answer:

  1. How often does the total animals ordered in a turn exceed that turn's own headroom?
  2. On which days does it happen (opening ramp vs. steady state)?
  3. Does it correlate with animal losses -- per seed, do turns with more over-approval
     events also show more `animals_lost_unfed`? The engine does not track individual
     animal identity across turns (a tile only carries a species, not a purchase-order
     id), so this cannot prove a specific over-approved animal starved -- only whether
     the two are correlated across seeds/arms, which is the honest limit of what is
     answerable here.

    uv run python docs/research/sim_priority5_gate_double_spend.py
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
SEASON_DAYS = 30
TPD = 24
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

_real_animal_orders = routing._animal_orders


def run_one(seed: int, mirror: bool) -> dict:
    over_events = []  # (day, herd, headroom, ordered, species)

    def spy(metrics, budget, farm, private, intent):
        shed = private["shed"]
        herd = sum(1 for row in farm["tiles"] for t in row if routing._is_animal(t))
        headroom = max(0, shed.get("WHEAT", 0) // routing._FEED_DAYS_BUFFER - herd)
        orders = _real_animal_orders(metrics, budget, farm, private, intent)
        total = sum(int(o[2]) for o in orders if len(o) > 2)
        if total > headroom and metrics.player_index == 0:
            day = env.state[0].observation.day
            over_events.append((day, herd, headroom, total, tuple(o[1] for o in orders)))
        return orders

    routing._animal_orders = spy
    try:
        env = make("kaggriculture", configuration={
            "episodeSteps": SEASON_DAYS * TPD, "seed": seed, "townCenterSellInterval": 24,
        }, debug=False)
        env.reset(2)
        router_states = {0: RouterState(), 1: RouterState()}
        metrics = {i: EpisodeMetrics(strategy_tag="p51", opponent="x", player_index=i) for i in (0, 1)}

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
    finally:
        routing._animal_orders = _real_animal_orders

    collected = telemetry.collect_episode_metrics(env, 0, "p51", "x")
    return {
        "money": env.state[0].reward,
        "over_events": over_events,
        "plants_lost": collected.plants_lost_unwatered,
        "animals_lost": collected.animals_lost_unfed,
    }


def report(name, rows):
    money = [r["money"] for r in rows]
    over_counts = [len(r["over_events"]) for r in rows]
    alost = [r["animals_lost"] for r in rows]
    plost = sum(r["plants_lost"] for r in rows)
    print(f"  {name:10s} mean=${statistics.mean(money):>7.0f} sd=${statistics.pstdev(money):>6.0f} "
          f"worst=${min(money):>7.0f} plost={plost} alost_total={sum(alost)}", flush=True)
    print(f"             over_events_per_seed={over_counts} alost_per_seed={alost}", flush=True)
    all_days = sorted({ev[0] for r in rows for ev in r["over_events"]})
    print(f"             over_event days (union across seeds): {all_days}", flush=True)
    # correlation: does a seed with more over-events also have more animal losses?
    if len(set(over_counts)) > 1 and len(set(alost)) > 1:
        try:
            r = statistics.correlation(over_counts, alost)
            print(f"             seed-level correlation(over_events, animals_lost) = {r:.2f}", flush=True)
        except Exception:
            pass
    for s, r in zip(SEEDS, rows):
        if r["over_events"]:
            sample = r["over_events"][:3]
            print(f"      seed={s} sample over-events: {sample}", flush=True)


if __name__ == "__main__":
    print(f"Shipped: _SHEEP_TARGET={portfolio._SHEEP_TARGET}, COW_TARGET={portfolio._COW_TARGET}\n")
    for arm, mirror in (("mirror", True), ("pass", False)):
        print(f"=== ARM: {arm} {'(DECISIVE)' if mirror else ''} ===")
        rows = [run_one(s, mirror) for s in SEEDS]
        report("shipped", rows)
        print()
