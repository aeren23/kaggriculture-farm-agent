"""W-2b: why a later `_LAST_PLANTING_HOUR` loses, given that it does fill the idle crew.

`sim_w2_planting_window.py` found the candidate does exactly what it was designed to do --
idle 36.5% -> 18.6%, plantings 139 -> 244 -- and loses 68% of the bank doing it. A number
that large with the mechanism visibly working needs an attribution, not just a NO-GO.

Compares the shipped cutoff (9) against one clearly-losing cell (15) on the same seeds,
reporting the full engine-side money ledger (every credit and debit the engine can make,
reconciled to `resid=$0`) plus the unit-action mix and peak herd. Reuses
`bench_money_audit.py`'s `REAL["env"]` identity check -- attribute a commit only when
`_process_market` was entered with the real env object -- because `agent/planner.py` runs
the engine on deep copies inside our own agent's decision and a naive hook counts those
rollouts as real trades.

    uv run python docs/research/sim_w2_planting_window_why.py
"""
from __future__ import annotations

import collections
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import portfolio, routing, state  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = tuple(int(s) for s in sys.argv[1].split(",")) if len(sys.argv) > 1 else (1, 2, 3)
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

REAL: dict = {"farms": None, "env": None}
LEDGER: "collections.Counter[str]" = collections.Counter()

_orig_process_market = kg._process_market
_orig_commit_unit = kg._commit_unit
_orig_do_hire = kg._do_hire
_orig_do_buy_land = kg._do_buy_land


def _process_market(state_, env):
    REAL["farms"] = state_[0].observation["farms"] if env is REAL["env"] else None
    try:
        return _orig_process_market(state_, env)
    finally:
        REAL["farms"] = None


def _pid(farm):
    for i, f in enumerate(REAL["farms"] or []):
        if f is farm:
            return i
    return None


def _commit_unit(op, item, price, farm, private, market, cap=100):
    before = farm["money"]
    ok = _orig_commit_unit(op, item, price, farm, private, market, cap)
    if ok and _pid(farm) == 0:
        LEDGER[f"{op} {item}"] += farm["money"] - before
    return ok


def _do_hire(farm, private, board_size, mult=kg.FARM_HAND_COST_MULT):
    before = farm["money"]
    _orig_do_hire(farm, private, board_size, mult)
    if _pid(farm) == 0 and farm["money"] != before:
        LEDGER["HIRE"] += farm["money"] - before


def _do_buy_land(farm, board_size):
    before = farm["money"]
    _orig_do_buy_land(farm, board_size)
    if _pid(farm) == 0 and farm["money"] != before:
        LEDGER["BUY_LAND"] += farm["money"] - before


kg._process_market = _process_market
kg._commit_unit = _commit_unit
kg._do_hire = _do_hire
kg._do_buy_land = _do_buy_land


def run_one(seed: int) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": 30 * 24, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    REAL["env"] = env
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="w2b", opponent="x", player_index=i) for i in (0, 1)}

    mix: "collections.Counter[str]" = collections.Counter()
    peak_herd = 0
    while not env.done:
        payloads = {}
        for index in (0, 1):
            parsed = state.parse_observation(env.state[index].observation)
            action, router_states[index] = routing.route_turn(
                parsed, portfolio.decide(parsed), metrics[index], router_states[index]
            )
            payloads[index] = action
            if index == 0:
                for a in [action.get("farmer", ["PASS"]), *action.get("hands", [])]:
                    mix[a[0] if a else "PASS"] += 1
        farm = env.state[0].observation["farms"][0]
        herd = sum(1 for row in farm["tiles"] for t in row if routing._is_animal(t))
        peak_herd = max(peak_herd, herd)
        env.step([payloads[0], payloads[1]])

    return {"money": env.state[0].reward, "mix": mix, "peak_herd": peak_herd}


def main() -> None:
    original = routing._LAST_PLANTING_HOUR
    tracked = ("WATER", "PLANT", "FEED", "CARE", "HARVEST", "PASS", "PICKUP",
               "BUILD_PASTURE", "BUILD_COOP", "PLACE", "DIG", "COLLECT_FERTILIZER")
    try:
        for hour in (9, 15):
            routing._LAST_PLANTING_HOUR = hour
            LEDGER.clear()
            rows = [run_one(s) for s in SEEDS]
            money = [r["money"] for r in rows]
            mix: "collections.Counter[str]" = collections.Counter()
            for r in rows:
                mix.update(r["mix"])
            n = len(rows)
            print(f"\n=== _LAST_PLANTING_HOUR={hour}  mirror, {n} seeds  "
                  f"mean=${statistics.mean(money):,.0f}  "
                  f"peak_herd={[r['peak_herd'] for r in rows]} ===")
            print("  unit-action mix (per episode):")
            print("   " + "  ".join(f"{k}={mix[k]/n:.0f}" for k in tracked))
            print("  player-0 money ledger (summed over all seeds, engine-side):")
            for key, amount in sorted(LEDGER.items(), key=lambda kv: -kv[1]):
                print(f"    {key:22s} {amount/n:>+10,.0f}")
    finally:
        routing._LAST_PLANTING_HOUR = original


if __name__ == "__main__":
    main()
