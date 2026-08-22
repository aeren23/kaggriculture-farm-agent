"""Root-causes every PASS the shipped agent issues, instead of only counting them.

`agent/telemetry.py` already tracks `idle_turns` (a raw count). This answers the harder
question the external meta analysis raised
(`docs/analyzes/external-meta-analysis-2026-08-20.md`): we PASS at a much higher rate than
the reference meta line (5.1% of unit-actions) and the last field-wide measurement
(`competitor-strategy-analysis.md`, submission `55469512`, now stale after
W2a/W2b/ANIMAL_FETCHERS) put us at 36.1%. Neither number says *why* -- and per
`docs/plans/contested-market-benchmark.md` W-1, "why" determines whether the fix is cheap
(Layer B routing/assignment) or requires a portfolio change that has already been measured
and rejected elsewhere (a bigger board position needs more land/crew, both closed axes --
`docs/plans/priority-3/opening-sequence.md`, `docs/plans/priority-3-reopened/crew-ceiling.md`).

Patches `agent.routing.route_turn` (module attribute, per this project's standing
override-technique rule -- `docs/research/sim_priority4_liquidation_day.py`'s docstring)
and drives the real `main.py` through `env.run`, so this measures the exact shipped
decision path, not a hand-rolled substitute. Classifies every emitted PASS by inspecting
the *returned* `RouterState.assignments` (post-`refresh_assignments`) and a fresh
`scan_tasks` call for the same turn:

    A. NOTHING_TO_DO   -- `scan_tasks` returned zero tasks in every tier this turn.
                          Genuine idle; more crew or land would not help *this instant*.
    B. TASK_STARVED    -- tasks exist this turn, but this unit ended the turn with no
                          assignment. Candidate cause: more units than assignable tasks,
                          or this unit is locked out of the tiles that have work.
    C. SILENT_NO_OP    -- this unit HAD an assignment and still emitted PASS. This is the
                          case CLAUDE.md rule 3 calls a bug, not a tuning question -- a
                          guarded op's precondition failed, or a scheduled move produced
                          no legal step. Reported separately; should be ~0 on a healthy
                          agent.
    D. FEED_NO_WHEAT   -- assigned FEED, but the acting unit's inventory AND the shed are
                          both out of wheat. A supply-chain gap, not a routing one.

Analysis only -- no agent code is changed by running it.

    uv run python docs/research/bench_idle_audit.py 3000,3001,3002 pass
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import routing  # noqa: E402

CAUSE_COUNTS: "collections.Counter[str]" = collections.Counter()
CAUSE_BY_DAY: dict[int, "collections.Counter[str]"] = collections.defaultdict(collections.Counter)
STARVED_BY_HOUR: "collections.Counter[int]" = collections.Counter()
UNIT_ACTIONS_TOTAL = [0]
_orig_route_turn = routing.route_turn


def _classify(farm, day, hour, unit_actions, new_router_state) -> None:
    tasks = routing.scan_tasks(farm, day)
    total_tasks = sum(len(v) for v in tasks.values())
    for idx, act in enumerate(unit_actions):
        UNIT_ACTIONS_TOTAL[0] += 1
        if not act or act[0] != "PASS":
            continue
        assignment = new_router_state.assignments.get(idx)
        if assignment is None:
            cause = "A_NOTHING_TO_DO" if total_tasks == 0 else "B_TASK_STARVED"
            if cause == "B_TASK_STARVED":
                STARVED_BY_HOUR[hour] += 1
        elif assignment[0] == "FEED":
            cause = "D_FEED_NO_WHEAT"
        else:
            cause = "C_SILENT_NO_OP"
        CAUSE_COUNTS[cause] += 1
        CAUSE_BY_DAY[day][cause] += 1


def _wrapped_route_turn(parsed, intent, metrics, router_state):
    action, new_router_state = _orig_route_turn(parsed, intent, metrics, router_state)
    unit_actions = [action.get("farmer", ["PASS"]), *action.get("hands", [])]
    _classify(parsed.my_farm, parsed.day, parsed.hour, unit_actions, new_router_state)
    return action, new_router_state


def run(seed: int, opponent: str = "pass") -> tuple[float, float]:
    CAUSE_COUNTS.clear()
    CAUSE_BY_DAY.clear()
    STARVED_BY_HOUR.clear()
    UNIT_ACTIONS_TOTAL[0] = 0
    routing.route_turn = _wrapped_route_turn
    try:
        env = make(
            "kaggriculture",
            configuration={"episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24},
            debug=False,
        )
        env.run(["main.py", opponent])
        return env.state[0].reward, env.state[1].reward
    finally:
        routing.route_turn = _orig_route_turn


if __name__ == "__main__":
    seeds = [int(s) for s in (sys.argv[1].split(",") if len(sys.argv) > 1 else ["3000", "3001", "3002"])]
    opponent = sys.argv[2] if len(sys.argv) > 2 else "pass"
    for seed in seeds:
        our_reward, opp_reward = run(seed, opponent)
        total = UNIT_ACTIONS_TOTAL[0]
        passes = sum(CAUSE_COUNTS.values())
        print(f"\n=== seed {seed} vs {opponent}: us=${our_reward:,.0f} them=${opp_reward:,.0f}  "
              f"unit-actions={total}  PASS={passes} ({100*passes/total:.1f}%) ===")
        for cause, n in sorted(CAUSE_COUNTS.items()):
            print(f"  {cause:20s} {n:>5}  ({100*n/max(passes,1):.1f}% of PASS, "
                  f"{100*n/total:.1f}% of all unit-actions)")
        print("  by day (B_TASK_STARVED + C_SILENT_NO_OP + D_FEED_NO_WHEAT only):")
        for day in sorted(CAUSE_BY_DAY):
            c = CAUSE_BY_DAY[day]
            interesting = c.get("B_TASK_STARVED", 0) + c.get("C_SILENT_NO_OP", 0) + c.get("D_FEED_NO_WHEAT", 0)
            if interesting:
                print(f"    day {day:2d}: starved={c.get('B_TASK_STARVED',0):>3} "
                      f"silent_no_op={c.get('C_SILENT_NO_OP',0):>3} feed_no_wheat={c.get('D_FEED_NO_WHEAT',0):>3}")
        print("  B_TASK_STARVED by hour-of-day (0-23):")
        row = " ".join(f"{STARVED_BY_HOUR.get(h,0):>4}" for h in range(24))
        print(f"    {row}")
