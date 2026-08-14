"""Phase 6 implementation: diagnose why a 1-day money-scored rollout LOSES to v1.

**Research tooling.** Nothing in `agent/` imports it; pytest does not collect it.

The first end-to-end run of the shipped planner scored **$59,591 on seed 1 against v1's
$65,231** -- a regression, not an improvement. The mechanics were not at fault: 14.4
candidates evaluated per decision, worst plan 226 ms against a 450 ms budget, zero bails,
zero faults. Dumping the chosen adjustment per day showed the cause immediately:

    day 0-14   land_target=1      (do NOT buy the second quadrant)
    day 8+     hire_hands=8       (hire fewer hands)
    day 20+    sheep_target-1     (do NOT buy a sheep)

**Every single choice is a disinvestment.** That is the signature of a scoring bug, not a
search bug: `score = money + shed liquidation` treats a capital purchase as pure loss.
Buying land costs $1,000 today and produces nothing within a 24-turn horizon, so the
rollout scores it strictly worse than not buying -- forever, on every seed, regardless of
how good the purchase actually is over the remaining season. Layer A's `land_target = 2`
was validated over full seasons (section 2.4b); a 1-day horizon overrides it with a
strictly worse answer.

This script separates the two candidate explanations rather than assuming one:

  H1  **Horizon.** The rollout is too short to see the payback. Fix = deeper rollouts.
  H2  **Accounting.** Cash spent on an asset is not destroyed, but the terminal score
      counts it as destroyed. Fix = credit capital in the terminal value.

H2 is testable without inventing a forward model (section 4.4's ban): counting a placed
cow at its $400 purchase price is not a *prediction* of its future milk, it is refusing to
book a $400 loss for a transaction that exchanged cash for an asset of equal cost. That is
arithmetic, not modelling -- and it is deliberately *conservative*, since a cow's realised
season value is ~$9.7k.

    uv run python docs/research/sim_planner_scoring.py
"""

from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402

from agent import constants, market, planner, portfolio, routing, state  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3, 4)
TPD = constants.TURNS_PER_DAY
LIVE_TOWN_CENTER_SELL_INTERVAL = 24
PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}
CONFIG = {"townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL, "episodeSteps": 30 * TPD}


def capital_value(farm: dict, private: dict) -> float:
    """Acquisition cost of assets the farm holds -- the term the money-only score omits.

    Deliberately valued at **cost**, not at projected future output:

    * a placed or shed-held animal at `ANIMALS[kind]["cost"]`;
    * each unlocked quadrant beyond the starting one at the price actually paid for it
      (`LAND_PRICES` is cumulative-indexed, so quadrant *n* cost `LAND_PRICES[n-1]`);
    * seeds at their purchase price.

    This is not a value function (section 4.2 defers those to v3) and not a forward model
    (section 4.4 forbids those). It is the correction of a bookkeeping error: converting
    $400 of cash into a $400 cow is a transfer, and scoring it as a $400 loss is simply
    wrong arithmetic. Valuing at cost keeps it conservative -- a cow's realised season
    value is ~$9.7k (section 1.6), so this *under*-credits investment rather than
    inventing an optimistic projection.
    """
    total = 0.0
    for row in farm["tiles"]:
        for tile in row:
            if isinstance(tile, dict) and tile.get("animal"):
                total += constants.ANIMALS[tile["animal"]]["cost"]
    shed = private["shed"]
    for animal, spec in constants.ANIMALS.items():
        total += shed.get(animal, 0) * spec["cost"]
    extra_quadrants = len(farm["unlocked_quadrants"]) - 1
    for index in range(min(extra_quadrants, len(constants.LAND_PRICES))):
        total += constants.LAND_PRICES[index]
    for crop, count in private.get("seeds", {}).items():
        total += count * constants.CROPS[crop]["seed"]
    return total


# Captured ONCE at import, before any monkeypatch. An earlier draft called
# `planner.score_state` from inside the replacement -- which, after patching, is the
# replacement itself: infinite recursion. The planner's own `except Exception` caught the
# RecursionError, returned Layer A's intent, and every arm reported a clean, identical
# null. **That is the failure mode this project's broad-catch guard makes possible**, and
# it is why `fault_events` is printed in every row below: a contained fault is invisible
# in the money column and obvious in the counter.
_BASE_SCORE = planner.score_state


def standing_yield_value(farm: dict, market_state: dict) -> float:
    """Marginal liquidation value of yield already accumulated on standing tiles.

    H3. `yield_units` is **realised, banked production** that the engine already tracks --
    a watered wheat tile holding 3 units is not a forecast, it is 3 units that exist and
    differ from shed stock only in location. Valuing them at the same marginal price the
    shed is valued at is therefore the same arithmetic as `score_state`, extended to the
    other place goods sit. It is explicitly *not* a projection of future growth: a tile
    with `yield_units = 0` contributes nothing, however promising.

    This matters because H2 left `hire_hands=8` winning 108 of 120 picks. Hands cost cash
    today and produce `yield_units` today; a score that sees the cost and not the units
    will always fire hands.
    """
    total = 0.0
    inventory = market_state["inventory"]
    for row in farm["tiles"]:
        for tile in row:
            if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
                continue
            units = tile.get("yield_units", 0)
            crop = tile.get("crop")
            if units > 0 and crop in inventory:
                total += market.cumulative_sell_revenue(crop, units, inventory[crop])
    return total


def make_score(credit_capital: bool, credit_standing: bool = False):
    def score(farm, private, market_state):
        total = _BASE_SCORE(farm, private, market_state)
        if credit_capital:
            total += capital_value(farm, private)
        if credit_standing:
            total += standing_yield_value(farm, market_state)
        return total
    return score


def run(seed: int, use_planner: bool, days: int = 1, credit_capital: bool = False,
        credit_standing: bool = False) -> dict:
    """One season vs `starter`-equivalent (`PASS` opponent) driving the real stack."""
    original_score, original_days = planner.score_state, planner._ROLLOUT_DAYS
    if use_planner:
        planner.score_state = make_score(credit_capital, credit_standing)
        planner._ROLLOUT_DAYS = days
    env = make("kaggriculture", configuration={
        "episodeSteps": 30 * TPD, "seed": seed,
        "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL}, debug=False)
    env.reset(2)
    rs, ps = routing.RouterState(), planner.PlannerState()
    metrics = EpisodeMetrics(strategy_tag="scoring", opponent="pass", player_index=0)
    picks: dict[str, int] = {}
    try:
        while not env.done:
            parsed = state.parse_observation(env.state[0].observation)
            base = portfolio.decide(parsed)
            if use_planner:
                intent, ps = planner.plan(parsed, base, ps, CONFIG)
                if parsed.hour == 0:
                    label = ps.chosen.label if ps.chosen else "BASELINE"
                    picks[label] = picks.get(label, 0) + 1
            else:
                intent = base
            action, rs = routing.route_turn(parsed, intent, metrics, rs)
            if use_planner:
                ps = planner.observe_turn(parsed, action, ps)
            env.step([action, PASS_ACTION])
    finally:
        planner.score_state, planner._ROLLOUT_DAYS = original_score, original_days
    return dict(money=env.state[0].reward, picks=picks,
                worst_plan_ms=ps.worst_plan_ms, evaluated=ps.candidates_evaluated,
                planned=ps.turns_planned, faults=ps.fault_events, bails=ps.bail_events)


def main() -> None:
    print("=" * 100)
    print("Phase 6 -- why a 1-day money-scored rollout loses to v1")
    print("CLAUDE.md rule 7 -- shipped portfolio.py + routing.py (Phase 4c), real")
    print(f"interpreter() rollouts, PASS opponent, townCenterSellInterval "
          f"{LIVE_TOWN_CENTER_SELL_INTERVAL} (LIVE), seeds {SEEDS}.")
    print("=" * 100)

    arms = [
        ("v1 control (planner OFF)", dict(use_planner=False)),
        ("H0: 1-day, money only  (as shipped)", dict(use_planner=True, days=1)),
        ("H1: 2-day, money only", dict(use_planner=True, days=2)),
        ("H1: 3-day, money only", dict(use_planner=True, days=3)),
        ("H2: 1-day, capital credited", dict(use_planner=True, days=1, credit_capital=True)),
        ("H2: 2-day, capital credited", dict(use_planner=True, days=2, credit_capital=True)),
        ("H3: 1-day, capital + standing yield",
         dict(use_planner=True, days=1, credit_capital=True, credit_standing=True)),
        ("H3: 2-day, capital + standing yield",
         dict(use_planner=True, days=2, credit_capital=True, credit_standing=True)),
    ]
    baseline = None
    for label, kwargs in arms:
        rows = [run(seed, **kwargs) for seed in SEEDS]
        monies = [r["money"] for r in rows]
        mean = statistics.mean(monies)
        line = f"  {label:<38} ${mean:>9,.0f}  sd ${statistics.pstdev(monies):>7,.0f}"
        if baseline is None:
            baseline = monies
        else:
            better = sum(1 for m, b in zip(monies, baseline) if m > b)
            line += f"  | {mean - statistics.mean(baseline):>+9,.0f}  {better}/{len(monies)} seeds"
        if kwargs.get("use_planner"):
            faults = sum(r["faults"] for r in rows)
            line += (f"  worst_plan {max(r['worst_plan_ms'] for r in rows):.0f} ms"
                     f"  faults {faults}" + ("  ** CONTAINED FAULTS **" if faults else ""))
        print(line)
        if kwargs.get("use_planner"):
            merged: dict[str, int] = {}
            for r in rows:
                for k, v in r["picks"].items():
                    merged[k] = merged.get(k, 0) + v
            top = sorted(merged.items(), key=lambda kv: -kv[1])[:5]
            print(f"      picks: {', '.join(f'{k} x{v}' for k, v in top)}")


if __name__ == "__main__":
    main()
