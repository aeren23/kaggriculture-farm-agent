"""C-2 (docs/plans/priority-3-reopened/crew-ceiling.md): concentrated spike days.

C-1 found that an UNGATED, EVERYDAY hire ask above 10 is catastrophic (mirror -60% to
-100%, and hands_wanted=12 additionally starved the crew to zero for 11 straight days,
killing standing plants). C-2 tests a structurally different policy: a 2-3 day spike to
14, day-indexed (not saturation-gated -- that was P3-2's mistake), reverting to the
shipped 10 outside the window. Total cost is bounded ($843/day marginal x window length,
~$2,529 for 3 days) regardless of season length, unlike C-1's every-day ask.

**The new precondition from C-1, checked explicitly here, not assumed:** a spike
overlapping day 0 competes with that day's land purchase for the same $3,000 opening
bank -- exactly the cash-tightest point in the season. Candidates below include one
placement that avoids day 0 (days 2-4) specifically to separate "spikes are unsafe" from
"the day-0 spike is unsafe".

Reuses C-0's validated ungated-hire mechanism (`_fib`/`hires_today`-driven, no manual
truncation math) via `sim_priority3r_hire_lift`, gated by a day window instead of being
always-on -- so the two scripts share one validated core rather than reimplementing it.

    uv run python docs/research/sim_priority3r_c2_spike_days.py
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
import sim_priority3r_hire_lift as lift  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
SEASON_DAYS = 30
TPD = 24
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

_ORIGINAL_HIRE_ORDERS = routing._hire_orders
_ORIGINAL_TRUNCATE = actions.truncate_market_orders

CANDIDATES = {
    "no spike (control)": (None, None, 10),
    "spike d0-2 -> 14":   (0, 2, 14),
    "spike d2-4 -> 14":   (2, 4, 14),
    "spike d15-17 -> 14": (15, 17, 14),
}


class _SpikeController:
    """Day-indexed hire target: `spike_target` for `[day_start, day_end]` inclusive,
    the shipped `normal_target` (10) everywhere else. Ungated within the window --
    no saturation trigger, which is exactly P3-2's corrected mistake."""

    def __init__(self, day_start, day_end, spike_target, normal_target=10):
        self.day_start = day_start
        self.day_end = day_end
        self.spike_target = spike_target
        self.normal_target = normal_target
        self.current_day = 0

    def set_day(self, day: int) -> None:
        self.current_day = day

    def in_window(self) -> bool:
        return self.day_start is not None and self.day_start <= self.current_day <= self.day_end

    def hire_orders(self, farm: dict[str, Any], hour: int, hands_wanted: int, reserve_for_feed: float = 0.0) -> list[list[str]]:
        target = self.spike_target if self.in_window() else self.normal_target
        if hour not in lift._LIFT_HOURS:
            return []
        already = farm.get("hires_today", 0)
        want = max(0, target - already)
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


class _TruncationWatcher:
    def __init__(self):
        self.events: list[tuple[int, int, int]] = []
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


def run_one(seed: int, mirror: bool, day_start, day_end, spike_target: int) -> dict:
    controller = _SpikeController(day_start, day_end, spike_target)
    watcher = _TruncationWatcher()
    routing._hire_orders = controller.hire_orders
    actions.truncate_market_orders = watcher.wrapped
    try:
        env = make("kaggriculture", configuration={
            "episodeSteps": SEASON_DAYS * TPD, "seed": seed, "townCenterSellInterval": 24,
        }, debug=False)
        env.reset(2)
        router_states = {0: RouterState(), 1: RouterState()}
        metrics = {i: EpisodeMetrics(strategy_tag="c2", opponent="x", player_index=i) for i in (0, 1)}

        daily_peak_hands: dict[int, int] = {}
        min_money_in_window = None
        peak_tiles_used = 0
        peak_herd = 0

        while not env.done:
            obs0 = env.state[0].observation
            day, hour = obs0.day, obs0.hour
            controller.set_day(day)
            watcher.set_turn(day, hour)

            farm0 = obs0.farms[0]
            hands_now = len(farm0.get("hands", []))
            daily_peak_hands[day] = max(daily_peak_hands.get(day, 0), hands_now)
            if day_start is not None and day_start <= day <= day_end:
                m = farm0["money"]
                min_money_in_window = m if min_money_in_window is None else min(min_money_in_window, m)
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
            env.step([payloads[0], payloads[1]])

        collected = telemetry.collect_episode_metrics(env, 0, "c2", "x")
        return {
            "money": env.state[0].reward,
            "plost": collected.plants_lost_unwatered,
            "alost": collected.animals_lost_unfed,
            "silent_no_ops": collected.silent_no_ops,
            "peak_hands": max(daily_peak_hands.values()) if daily_peak_hands else 0,
            "mean_hands_per_day": statistics.mean(daily_peak_hands.values()) if daily_peak_hands else 0.0,
            "min_money_in_window": min_money_in_window,
            "peak_tiles_used": peak_tiles_used,
            "peak_herd": peak_herd,
            "topup_truncation_events": len(watcher.events),
        }
    finally:
        routing._hire_orders = _ORIGINAL_HIRE_ORDERS
        actions.truncate_market_orders = _ORIGINAL_TRUNCATE


def report(name, rows):
    money = [r["money"] for r in rows]
    print(f"  {name:22s} mean=${statistics.mean(money):>7.0f} sd=${statistics.pstdev(money):>6.0f} "
          f"worst=${min(money):>7.0f} plost={sum(r['plost'] for r in rows)} alost={sum(r['alost'] for r in rows)}",
          flush=True)
    print(f"  {'':22s} peak_hands={[r['peak_hands'] for r in rows]} "
          f"peak_herd={[r['peak_herd'] for r in rows]} peak_tiles={[r['peak_tiles_used'] for r in rows]}", flush=True)
    windows = [r["min_money_in_window"] for r in rows if r["min_money_in_window"] is not None]
    if windows:
        print(f"  {'':22s} min money DURING spike window (per seed): {windows}", flush=True)
    trunc = sum(r["topup_truncation_events"] for r in rows)
    silent = sum(r["silent_no_ops"] for r in rows)
    print(f"  {'':22s} topup_truncation(total)={trunc} silent_no_ops(total)={silent}", flush=True)


if __name__ == "__main__":
    print("Reference (shipped, no spike): pass $68,221 (sd $4,874, worst $61,852); "
          "mirror $49,834 (sd $3,311, worst $43,898); health 0/0\n")
    for arm, mirror in (("mirror", True), ("pass", False)):
        print(f"=== ARM: {arm} {'(DECISIVE)' if mirror else ''} ===")
        for label, (ds, de, target) in CANDIDATES.items():
            rows = [run_one(s, mirror, ds, de, target) for s in SEEDS]
            report(label, rows)
        print()
