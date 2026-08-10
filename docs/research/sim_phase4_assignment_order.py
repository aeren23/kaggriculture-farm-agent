"""Phase 4: re-measure Phase 3.5's deferred assignment-order fix under the REAL Layer A.

**Research tooling.** Nothing in `agent/` imports it; pytest does not collect it.

Phase 3.5 diagnosed a defect in `routing.refresh_assignments` -- tasks are handed out in
unit-index order, so a unit standing ON a tile (distance 0) loses it to a distant,
lower-indexed unit processed first -- built the fix, and then found its *sign depended on
the `DayIntent` it ran under*: +$4,912 under a research draft policy, -$1,974 under the
`default_intent` shipping at the time. It was reverted pending re-measurement once real
portfolio logic existed (`agent-design.md` section 2.4b, Phase 4's scope).

`agent/portfolio.py` now exists, so this measures the fix under it. Per CLAUDE.md rule 7
the result is reported with its configuration, and neither prior figure is inherited.

    uv run python docs/research/sim_phase4_assignment_order.py
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402

from agent import portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}
_SHIPPED_REFRESH = routing.refresh_assignments


def _two_pass_refresh(router_state, farm, private, tasks, positions, day, hour):
    """The candidate fix: a distance-0 pre-pass before the index-ordered loop.

    Pass 1 accepts only a pick the unit is already standing on, and deliberately only
    what `_pick_task` would have chosen for it anyway -- so it re-orders *who* claims a
    tile without changing *which tier* any unit works.
    """
    inventories = private["inventories"]

    def inventory_of(idx):
        return inventories[idx] if idx < len(inventories) else {}

    kept = {}
    for idx, (op, xy) in router_state.assignments.items():
        if idx >= len(positions):
            continue
        still_valid = (bool(routing._deliverable_items(inventory_of(idx))) if op == "DELIVER"
                       else routing._task_still_valid(farm, op, xy, day))
        if still_valid:
            kept[idx] = (op, xy)

    taken = {xy for op, xy in kept.values() if op != "DELIVER"}
    feeders = sum(1 for op, _ in kept.values() if op == "FEED")
    feeders_allowed = len(tasks["FEED"])
    can_plant = routing._can_plant(farm, private, day, hour, len(positions))
    can_build = routing._can_build(farm, private)
    board_size = len(farm["tiles"])
    n_growers = max(1, int(len(positions) * routing._GROWER_SHARE)) if len(positions) > 2 else 0

    for distance_zero_only in (True, False):
        for idx, position in enumerate(positions):
            if idx in kept:
                continue
            deliver_target = (routing._nearest_usable_shed_tile(farm, position, board_size)
                              if routing._deliverable_items(inventory_of(idx)) else None)
            tier_order = routing._GROWER_TIER_ORDER if idx < n_growers else routing._TIER_ORDER
            picked = routing._pick_task(position, tasks, taken, feeders < feeders_allowed,
                                        can_plant, can_build, deliver_target, tier_order)
            if picked is None:
                continue
            op, xy = picked
            if distance_zero_only and tuple(position) != xy:
                continue
            if op == "FEED":
                feeders += 1
            kept[idx] = (op, xy)
            if op != "DELIVER":
                taken.add(xy)
    return RouterState(assignments=kept)


def run(seed: int, opponent: str) -> dict:
    """One full season with `portfolio.decide` driving Layer A on both boards."""
    env = make("kaggriculture", configuration={"episodeSteps": 30 * 24, "seed": seed}, debug=False)
    env.reset(2)
    rs0, rs1 = RouterState(), RouterState()
    m0 = EpisodeMetrics(strategy_tag="v1", opponent=opponent, player_index=0)
    m1 = EpisodeMetrics(strategy_tag="v1", opponent="mirror", player_index=1)
    planted, same, diff = {}, 0, 0

    while not env.done:
        parsed = state.parse_observation(env.state[0].observation)
        positions = routing._unit_positions(parsed.my_farm)
        action0, rs0 = routing.route_turn(parsed, portfolio.decide(parsed), m0, rs0)
        if opponent == "mirror":
            p1 = state.parse_observation(env.state[1].observation)
            action1, rs1 = routing.route_turn(p1, portfolio.decide(p1), m1, rs1)
        else:
            action1 = PASS_ACTION
        for i, act in enumerate([action0["farmer"], *action0["hands"]]):
            if not act or i >= len(positions):
                continue
            xy = tuple(positions[i])
            if act[0] == "PLANT":
                planted[xy] = i
            elif act[0] == "WATER" and xy in planted:
                same, diff = (same + 1, diff) if planted.pop(xy) == i else (same, diff + 1)
        env.step([action0, action1])

    collected = telemetry.collect_episode_metrics(env, 0, "v1", opponent)
    total = same + diff
    return dict(money=env.state[0].reward, animals=collected.animals_lost_unfed,
                plants=collected.plants_lost_unwatered,
                postcond=collected.postcondition_failures,
                discards=collected.shed_discard_events,
                self_watered=(100 * same / total) if total else 0.0)


def main() -> None:
    print("=" * 88)
    print("Phase 4 -- assignment-order fix re-measured under the real agent/portfolio.py")
    print("CLAUDE.md rule 7 -- configuration: portfolio.decide (Layer A as shipped in")
    print(f"Phase 4), {len(SEEDS)} seeds {SEEDS}, opponents: pass and mirror self-play.")
    print("Neither of Phase 3.5's figures (+$4,912 / -$1,974) is inherited.")
    print("=" * 88)

    for opponent in ("pass", "mirror"):
        print(f"\n### opponent: {opponent}")
        print(f"{'arm':<26}{'money':>10}{'sd':>8}{'animals':>9}{'plants':>8}"
              f"{'postc':>7}{'disc':>6}{'self-watered':>14}{'seeds better':>14}")
        baseline = None
        for label, refresh in (("shipped (index order)", _SHIPPED_REFRESH),
                               ("distance-0 pre-pass", _two_pass_refresh)):
            routing.refresh_assignments = refresh
            try:
                rows = [run(s, opponent) for s in SEEDS]
            finally:
                routing.refresh_assignments = _SHIPPED_REFRESH
            n = len(rows)
            monies = [r["money"] for r in rows]
            mean = sum(monies) / n
            sd = (sum((m - mean) ** 2 for m in monies) / (n - 1)) ** 0.5 if n > 1 else 0.0
            better = "--" if baseline is None else f"{sum(1 for a, b in zip(baseline, monies) if b > a)}/{n}"
            if baseline is None:
                baseline = monies
            print(f"{label:<26}{mean:>10,.0f}{sd:>8,.0f}"
                  f"{sum(r['animals'] for r in rows)/n:>9.2f}{sum(r['plants'] for r in rows)/n:>8.2f}"
                  f"{sum(r['postcond'] for r in rows):>7}{sum(r['discards'] for r in rows):>6}"
                  f"{sum(r['self_watered'] for r in rows)/n:>13.1f}%{better:>14}")

    print("\nNothing under agent/ was modified; the patch is reverted after every arm.")


if __name__ == "__main__":
    main()
