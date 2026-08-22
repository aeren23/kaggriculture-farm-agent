"""P4-4: Sweeps LIQUIDATION_DAY (22, 25, 27).

**History, kept because it is the reason this script looks the way it does.** The first
draft overrode `intent.sell_floor` via `dataclasses.replace` inside a `_decide` wrapper,
reading the live `constants.LIQUIDATION_DAY` as the boundary between "native" and
"overridden" days. That was correct only while the shipped constant still equalled the
value the script was originally measured against (25). Once `agent/constants.py` shipped
22 (this priority's own P4-4 result), re-running that draft against the now-current tree
silently gave different numbers -- mirror mean $48,698 / $49,979 / $48,715 for the 25/22/27
arms, not the $49,834 / $50,620 / $48,696 recorded in `simulation-results-sell-timing.md`.
That looked like a rule-6 regression. It was not: it was this script depending on
something it should have been independent of.

**Root cause, found by bisection (git-stash the constant back to 25 and diff a day-by-day
trace against the drafted override):** `agent/portfolio.py` does
`_LIQUIDATION_DAY = constants.LIQUIDATION_DAY` at **module import time** (`portfolio.py`,
just above `_sell_floor`). That is a one-time snapshot, not a live read. A
`dataclasses.replace`-based override of `sell_floor` *looks* like a faithful
reconstruction of what `portfolio.decide()` would have produced under a different
constant, and matches it turn-by-turn for the deciding player -- but in **mirror**
self-play the opponent is the identical policy, and small state differences the override
does not fully account for compound over the following week of play. Verified directly:
overriding `intent.sell_floor` after the fact reproduces the deciding player's own
sell-floor schedule exactly, but the two arms' *final money* still differs from a true
clean run by ~2%, seed 1 diverging first in the opponent's money on day 23.

**The actual fix, verified to reproduce the true baseline to the dollar, per seed:**
monkeypatch the cached module attribute directly --
`portfolio._LIQUIDATION_DAY = candidate_value` -- before calling the *unmodified*
`portfolio.decide()`. This is not a reconstruction; it makes `_sell_floor` behave exactly
as if the constant had shipped that value, because it changes the one thing `_sell_floor`
actually reads. No `dataclasses.replace`, no day-boundary bookkeeping, no risk of the two
staying in sync only by construction.

    uv run python docs/research/sim_priority4_liquidation_day.py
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


def run_one(seed: int, mirror: bool) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="p44", opponent="x", player_index=i) for i in (0, 1)}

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

    collected = telemetry.collect_episode_metrics(env, 0, "p44", "x")
    return {
        "money": env.state[0].reward,
        "plants_lost": collected.plants_lost_unwatered,
        "animals_lost": collected.animals_lost_unfed,
    }


def report(name, rows):
    money = [r["money"] for r in rows]
    plost = sum(r["plants_lost"] for r in rows)
    alost = sum(r["animals_lost"] for r in rows)
    print(f"  {name:24s} mean=${statistics.mean(money):>7.0f} sd=${statistics.pstdev(money):>6.0f} "
          f"worst=${min(money):>7.0f} plost={plost} alost={alost}", flush=True)
    for s, r in zip(SEEDS, rows):
        if r["plants_lost"] or r["animals_lost"]:
            print(f"      seed={s} money=${r['money']:.0f} plost={r['plants_lost']} "
                  f"alost={r['animals_lost']}", flush=True)


if __name__ == "__main__":
    print(f"Note: agent/constants.py currently ships LIQUIDATION_DAY = "
          f"{__import__('agent.constants', fromlist=['LIQUIDATION_DAY']).LIQUIDATION_DAY}. "
          "This script does not depend on that value -- see module docstring.\n")
    print("Reference (LIQUIDATION_DAY=25 baseline): "
          "pass $68,221 (sd $4,874); mirror $49,834 (sd $3,311, worst $43,898); health 0/0\n")

    for arm, mirror in (("mirror", True), ("pass", False)):
        print(f"=== ARM: {arm} {'(DECISIVE)' if mirror else ''} ===")
        for liq_day in (25, 22, 27):
            portfolio._LIQUIDATION_DAY = liq_day
            rows = [run_one(s, mirror) for s in SEEDS]
            report(f"LIQUIDATION_DAY={liq_day}", rows)
        print()
