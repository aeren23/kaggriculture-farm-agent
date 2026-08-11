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

---

**Corrected 2026-08-11 (Phase 4 review finding R4).** The first version of this script
bound *both* arms to `routing.refresh_assignments`. That was fine while the fix was
unlanded -- the live function was then the pre-fix loop -- but Phase 4 landed the fix into
`routing.py`, so both arms silently became the same code: it printed
`shipped (index order) ... self-watered 100.0%` with a vacuous 0/8 delta, under a label
asserting the opposite. A harness that compares a change against itself and reports
"no difference" is worse than no harness.

The baseline now lives **here**, as `_single_pass_refresh`, transcribed from the
pre-Phase-4 `agent/routing.py`. It deliberately is *not* kept alive in the shipping
module: resurrecting dead code in `agent/` so a research script can reach it would trade a
real maintenance cost for a measurement convenience. The cost of this arrangement is that
`_single_pass_refresh` must be re-checked if `_pick_task`'s signature changes -- the
helpers it calls are all still `routing`'s own, so only the loop itself is duplicated.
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

# The shipped two-pass fix, as it exists in `agent/routing.py` today. This is the
# treatment arm, not the baseline -- see the module docstring.
_SHIPPED_REFRESH = routing.refresh_assignments


def _shared_prologue(router_state, farm, private, tasks, positions, day, hour):
    """Everything both arms do before the assignment loop: keep still-valid assignments
    and recompute the per-turn caps. Identical in the pre-fix and shipped versions, so it
    is factored out rather than transcribed twice."""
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

    return dict(
        inventory_of=inventory_of,
        kept=kept,
        taken={xy for op, xy in kept.values() if op != "DELIVER"},
        feeders=sum(1 for op, _ in kept.values() if op == "FEED"),
        feeders_allowed=len(tasks["FEED"]),
        can_plant=routing._can_plant(farm, private, day, hour, len(positions)),
        can_build=routing._can_build(farm, private),
        board_size=len(farm["tiles"]),
        n_growers=(max(1, int(len(positions) * routing._GROWER_SHARE))
                   if len(positions) > 2 else 0),
    )


def _single_pass_refresh(router_state, farm, private, tasks, positions, day, hour):
    """**The baseline arm: `agent/routing.py`'s pre-Phase-4 loop, verbatim.**

    One pass, in unit-index order, marking each claimed tile `taken` as it goes -- so a
    unit standing on a tile (distance 0, unbeatable) loses it to a distant, lower-indexed
    unit that happens to be processed first. This is the defect under measurement; do not
    "tidy" it into the shipped shape.
    """
    ctx = _shared_prologue(router_state, farm, private, tasks, positions, day, hour)
    kept, taken, feeders = ctx["kept"], ctx["taken"], ctx["feeders"]

    for idx, position in enumerate(positions):
        if idx in kept:
            continue
        deliver_target = (
            routing._nearest_usable_shed_tile(farm, position, ctx["board_size"])
            if routing._deliverable_items(ctx["inventory_of"](idx)) else None
        )
        tier_order = routing._GROWER_TIER_ORDER if idx < ctx["n_growers"] else routing._TIER_ORDER
        picked = routing._pick_task(
            position, tasks, taken, feeders < ctx["feeders_allowed"],
            ctx["can_plant"], ctx["can_build"], deliver_target, tier_order,
        )
        if picked is None:
            continue
        op, xy = picked
        if op == "FEED":
            feeders += 1
        kept[idx] = (op, xy)
        if op != "DELIVER":
            taken.add(xy)
    return RouterState(assignments=kept)


def _assert_the_arms_actually_differ() -> None:
    """Guard against R4 recurring: if the baseline and the shipped function are the same
    object, this script is comparing a change against itself and every delta it prints is
    meaningless. Fail loudly rather than publish a vacuous 0/8."""
    if _single_pass_refresh is _SHIPPED_REFRESH:
        raise SystemExit(
            "baseline arm is bound to the shipped function -- see finding R4 in the "
            "module docstring; this run would compare the fix against itself"
        )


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
    _assert_the_arms_actually_differ()
    print("=" * 92)
    print("Phase 4 -- assignment-order fix re-measured under the real agent/portfolio.py")
    print("CLAUDE.md rule 7 -- configuration: portfolio.decide (Layer A as shipped in")
    print(f"Phase 4), {len(SEEDS)} seeds {SEEDS}, opponents: pass and mirror self-play.")
    print("Neither of Phase 3.5's figures (+$4,912 / -$1,974) is inherited.")
    print("Baseline arm is this script's own copy of the pre-Phase-4 single-pass loop.")
    print("=" * 92)

    for opponent in ("pass", "mirror"):
        print(f"\n### opponent: {opponent}")
        print(f"{'arm':<32}{'money':>10}{'sd':>8}{'animals':>9}{'plants':>8}"
              f"{'postc':>7}{'disc':>6}{'self-watered':>14}{'seeds better':>14}")
        baseline = None
        for label, refresh in (("pre-fix (unit-index order)", _single_pass_refresh),
                               ("shipped (distance-0 pre-pass)", _SHIPPED_REFRESH)):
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
            delta = "" if baseline is None else f"   delta {mean - sum(baseline) / n:+,.0f}"
            if baseline is None:
                baseline = monies
            print(f"{label:<32}{mean:>10,.0f}{sd:>8,.0f}"
                  f"{sum(r['animals'] for r in rows) / n:>9.2f}{sum(r['plants'] for r in rows) / n:>8.2f}"
                  f"{sum(r['postcond'] for r in rows):>7}{sum(r['discards'] for r in rows):>6}"
                  f"{sum(r['self_watered'] for r in rows) / n:>13.1f}%{better:>14}{delta}")

    print("\nNothing under agent/ was modified; the patch is reverted after every arm.")


if __name__ == "__main__":
    main()
