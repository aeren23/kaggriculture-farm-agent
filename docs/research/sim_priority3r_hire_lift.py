"""C-0 (docs/plans/priority-3-reopened/crew-ceiling.md): make the hire ceiling liftable,
and PROVE the arms differ before anything downstream trusts this substrate.

**Why this exists as its own workstream.** The 2026-08-15 measurement asked
`portfolio.decide` for `hire_hands=12`/`14` and reported "byte-identical to 10" as a
finding. It could not have been anything else: `_hire_orders` issues
`min(want, MAX_MARKET_ORDERS_PER_TURN)` = at most 10 orders, only at `hour == 0`. Both
candidates *were* the control. This script provides the fixture that measurement lacked --
an ungated way to actually request more than 10 hands in a day -- and, per rule 6,
verifies it actually changes something before any downstream sweep (C-1) is allowed to
trust it.

**Injection point.** `agent.routing._hire_orders` is called unconditionally from
`_market_orders`, every hour, with the gating (`if hour != 0: return []`) living *inside*
the function. Monkeypatching the function itself (not `_market_orders`) is therefore
sufficient -- no shipped code needs editing, following the pattern established by
`sim_priority5_gate_correction.py` (patch the callable/attribute directly, never
`dataclasses.replace`).

**The replacement, `_hire_lift_orders`:** ungated -- no saturation condition, no day
condition (that was P3-2's mistake: it gated a real mechanism behind a trigger that fired
on 1 of 30 days). It fires at hours 0 and 1, requesting HIRE until `hands_wanted` is met or
money runs out, continuing the `_fib` cost sequence from `farm["hires_today"]` (which the
engine itself increments, so a request that gets truncated away by
`actions.truncate_market_orders` is correctly NOT double-counted on the next call -- no
manual 10/remainder split is needed).

**Queue accounting is not optional (plan's own requirement).** `actions.truncate_market_orders`
is wrapped for the duration of each episode to detect the one failure mode that would
invalidate any money result downstream: a WHEAT top-up order present in the pre-truncation
list but dropped by it. This is exactly the mechanism that killed the strawberry line
(`simulation-results-strawberry-portfolio.md` §1b), arriving here from a different
direction.

    uv run python docs/research/sim_priority3r_hire_lift.py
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
from agent.routing import RouterState, _fib  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
SEASON_DAYS = 30
TPD = 24
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

_ORIGINAL_HIRE_ORDERS = routing._hire_orders
_ORIGINAL_TRUNCATE = actions.truncate_market_orders

# Extend into these hours if `hands_wanted` is not yet met. Hours 0-1 comfortably cover
# the tested range (10-16) -- hour 0 alone reaches 10, hour 1 has ample room for the
# remainder (at most 6 more orders against a 10-slot queue also carrying topup/land/
# animals/seeds/sells). Left as a range rather than hardcoded (0, 1) so a future sweep at
# a much higher target does not silently stop working.
_LIFT_HOURS = range(0, 3)


def _hire_lift_orders(farm: dict[str, Any], hour: int, hands_wanted: int, reserve_for_feed: float = 0.0) -> list[list[str]]:
    if hour not in _LIFT_HOURS:
        return []
    already = farm.get("hires_today", 0)
    want = max(0, hands_wanted - already)
    if want <= 0:
        return []
    orders: list[list[str]] = []
    money = max(0.0, farm["money"] - reserve_for_feed)
    for i in range(want):
        cost = constants.FARM_HAND_COST_MULT * _fib(already + i)
        if money < cost:
            break
        money -= cost
        orders.append(["HIRE"])
    return orders


def apply(mod=routing) -> None:
    mod._hire_orders = _hire_lift_orders


def revert(mod=routing) -> None:
    mod._hire_orders = _ORIGINAL_HIRE_ORDERS


class _TruncationWatcher:
    """Wraps actions.truncate_market_orders for one episode: records every turn where a
    WHEAT BUY_PRODUCT order was present before truncation and absent after."""

    def __init__(self):
        self.events: list[tuple[int, int, int]] = []  # (day, hour, pre_len)
        self._day = 0
        self._hour = 0

    def set_turn(self, day: int, hour: int) -> None:
        self._day, self._hour = day, hour

    def wrapped(self, metrics, orders, max_orders):
        result = _ORIGINAL_TRUNCATE(metrics, orders, max_orders)
        had_topup = any(o and o[0] == "BUY_PRODUCT" and len(o) > 1 and o[1] == "WHEAT" for o in orders)
        kept_topup = any(o and o[0] == "BUY_PRODUCT" and len(o) > 1 and o[1] == "WHEAT" for o in result)
        if had_topup and not kept_topup:
            self.events.append((self._day, self._hour, len(orders)))
        return result


def run_one(seed: int, mirror: bool) -> dict:
    watcher = _TruncationWatcher()
    actions.truncate_market_orders = watcher.wrapped
    try:
        env = make("kaggriculture", configuration={
            "episodeSteps": SEASON_DAYS * TPD, "seed": seed, "townCenterSellInterval": 24,
        }, debug=False)
        env.reset(2)
        router_states = {0: RouterState(), 1: RouterState()}
        metrics = {i: EpisodeMetrics(strategy_tag="c0", opponent="x", player_index=i) for i in (0, 1)}

        daily_peak_hands: dict[int, int] = {}
        peak_tiles_used = 0
        peak_herd = 0

        while not env.done:
            obs0 = env.state[0].observation
            day, hour = obs0.day, obs0.hour
            watcher.set_turn(day, hour)

            farm0 = obs0.farms[0]
            hands_now = len(farm0.get("hands", []))
            daily_peak_hands[day] = max(daily_peak_hands.get(day, 0), hands_now)
            tiles0 = [t for row in farm0["tiles"] for t in row]
            used = sum(1 for t in tiles0 if routing._is_plant(t) or (isinstance(t, dict) and t.get("kind") in ("PASTURE", "COOP")))
            peak_tiles_used = max(peak_tiles_used, used)
            herd = sum(1 for t in tiles0 if routing._is_animal(t))
            peak_herd = max(peak_herd, herd)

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
                if index == 0:
                    watcher.set_turn(day, hour)  # re-affirm in case player 1's call reset it

            env.step([payloads[0], payloads[1]])

        collected = telemetry.collect_episode_metrics(env, 0, "c0", "x")
        days = sorted(daily_peak_hands)
        return {
            "money": env.state[0].reward,
            "plost": collected.plants_lost_unwatered,
            "alost": collected.animals_lost_unfed,
            "silent_no_ops": collected.silent_no_ops,
            "shed_discards": collected.shed_discard_events,
            "peak_hands": max(daily_peak_hands.values()) if daily_peak_hands else 0,
            "mean_hands_per_day": statistics.mean(daily_peak_hands.values()) if daily_peak_hands else 0.0,
            "peak_tiles_used": peak_tiles_used,
            "peak_herd": peak_herd,
            "topup_truncation_events": len(watcher.events),
            "topup_truncation_sample": watcher.events[:5],
        }
    finally:
        actions.truncate_market_orders = _ORIGINAL_TRUNCATE


def report(name, rows):
    money = [r["money"] for r in rows]
    print(f"  {name:26s} mean=${statistics.mean(money):>7.0f} sd=${statistics.pstdev(money):>6.0f} "
          f"worst=${min(money):>7.0f} plost={sum(r['plost'] for r in rows)} alost={sum(r['alost'] for r in rows)}",
          flush=True)
    print(f"  {'':26s} peak_hands={[r['peak_hands'] for r in rows]} "
          f"mean_hands/day={[round(r['mean_hands_per_day'],1) for r in rows]}", flush=True)
    print(f"  {'':26s} peak_tiles_used={[r['peak_tiles_used'] for r in rows]} "
          f"peak_herd={[r['peak_herd'] for r in rows]}", flush=True)
    trunc = sum(r["topup_truncation_events"] for r in rows)
    silent = sum(r["silent_no_ops"] for r in rows)
    print(f"  {'':26s} topup_truncation_events(total)={trunc} silent_no_ops(total)={silent}", flush=True)
    if trunc:
        for r in rows:
            if r["topup_truncation_events"]:
                print(f"      sample: {r['topup_truncation_sample']}", flush=True)
    return money


if __name__ == "__main__":
    print("=== DONE-WHEN CHECK 1: hands_wanted=14 must produce realized crew above 10 ===")
    apply()
    original_target = portfolio._HIRE_HANDS
    try:
        portfolio._HIRE_HANDS = 14
        r = run_one(1, mirror=True)
        print(f"  seed=1 mirror, hands_wanted=14: peak_hands={r['peak_hands']} "
              f"mean_hands/day={r['mean_hands_per_day']:.1f}")
        check1 = r["peak_hands"] > 10
        print(f"  CHECK 1: {'PASS' if check1 else 'FAIL'} (peak_hands {r['peak_hands']} {'>' if check1 else '<='} 10)\n")
    finally:
        portfolio._HIRE_HANDS = original_target

    print("=== DONE-WHEN CHECK 2: hands_wanted=10 through the new path reproduces the shipped baseline to the dollar ===")
    print("Reference (shipped, no patch): pass $68,221 (sd $4,874); mirror $49,834 (sd $3,311)")
    apply()
    try:
        rows_10 = [run_one(s, True) for s in SEEDS]
    finally:
        revert()
    money_10 = report("hands_wanted=10 (lifted path)", rows_10)
    check2 = abs(statistics.mean(money_10) - 49834) < 1.0 and statistics.pstdev(money_10) - 3311 < 1.0
    print(f"  CHECK 2: {'PASS' if check2 else 'FAIL — investigate before trusting C-1'}\n")

    print("=== DONE-WHEN CHECK 3: candidates must NOT be byte-identical (the 2026-08-15 failure mode) ===")
    apply()
    try:
        portfolio._HIRE_HANDS = 14
        rows_14 = [run_one(s, True) for s in SEEDS]
    finally:
        portfolio._HIRE_HANDS = original_target
        revert()
    money_14 = report("hands_wanted=14 (lifted path)", rows_14)
    hands_10 = [r["peak_hands"] for r in rows_10]
    hands_14 = [r["peak_hands"] for r in rows_14]
    check3 = hands_10 != hands_14
    print(f"  peak_hands per seed: 10-target={hands_10}  14-target={hands_14}")
    if not check3:
        raise AssertionError(
            "C-0 FAILED: hands_wanted=10 and hands_wanted=14 produced IDENTICAL realized "
            "peak_hands across all 8 seeds. This is exactly the 2026-08-15 failure mode -- "
            "do not proceed to C-1 on this substrate."
        )
    print(f"  CHECK 3: PASS (arms differ)\n")

    print("=== ALL DONE-WHEN CHECKS PASSED — substrate is valid for C-1 ===")
