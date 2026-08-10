"""Root-cause diagnosis: why does a 31-41% idle crew coexist with a herd stuck at ~5?

**Research tooling, and a diagnosis, not a candidate policy.** Nothing under `agent/`
is modified -- every intervention below is monkeypatched into the research process and
reverted immediately. Reproduces the evidence behind `agent-design.md` §2.4a.

The Phase 4 pacing grid (`sim_phase4_portfolio.py`) found the goose herd pinned at
4.3-5.6 across all 32 policy cells while the crew idled ~40% of the time and money and
wheat both had headroom. This script tests the four candidate explanations and the one
fix that works.

    uv run python docs/research/sim_phase4_idle_diagnosis.py            # all sections
    uv run python docs/research/sim_phase4_idle_diagnosis.py --quick    # 3 seeds

Sections:
  A  Idle-by-hour and *why* units idle          -> dispatch is NOT broken (0.8% unclaimed)
  B  PLANT -> WATER handoff quality             -> the actual defect (44.3% self-watered)
  C  Intervention sweep                          -> what fixes it and what backfires
"""

from __future__ import annotations

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make  # noqa: E402

from agent import routing, state, telemetry  # noqa: E402
from agent.routing import DayIntent  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402
import sim_phase4_portfolio as grid  # noqa: E402

PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}
_ORIG_REFRESH = routing.refresh_assignments

_PACING = next(p for p in grid.PACINGS if p.label == "P2_gated_ramp")
_MELON = next(m for m in grid.MELONS if m.label == "M2_always")
_BASE_INTENT = grid.build_intent(_PACING, _MELON)


# --------------------------------------------------------------------------
# The one fix that works: the planter waters what it planted.
#
# `refresh_assignments` hands out tasks in UNIT INDEX order, not by proximity, so a
# unit standing ON a freshly planted tile (distance 0) can lose the WATER task to a
# distant, lower-indexed unit processed earlier in the loop. This converts a unit's
# own completed PLANT into a WATER on the same tile before any other unit can claim
# it -- 1 turn, 0 walking.
# --------------------------------------------------------------------------

def handoff_refresh(router_state, farm, private, tasks, positions, day, hour):
    handoff = {}
    for idx, (op, xy) in router_state.assignments.items():
        if op == "PLANT":
            tile = routing._tile_at(farm, xy)
            if routing._is_plant(tile) and not tile.get("watered_today"):
                handoff[idx] = ("WATER", xy)
    if handoff:
        merged = dict(router_state.assignments)
        merged.update(handoff)
        router_state = routing.RouterState(assignments=merged)
    return _ORIG_REFRESH(router_state, farm, private, tasks, positions, day, hour)


def _intent(always_land: bool):
    def f(day, farm, private, market_state):
        it = _BASE_INTENT(day, farm, private, market_state)
        if always_land:
            it = DayIntent(hire_hands=it.hire_hands, land_target=4, geese_target=it.geese_target,
                           sheep_target=it.sheep_target, crop_targets=it.crop_targets,
                           sell_floor=it.sell_floor)
        return it
    return f


def run(seed: int, opponent: str = "pass", always_land: bool = False) -> dict:
    intent_for = _intent(always_land)
    env = make("kaggriculture", configuration={"episodeSteps": 30 * 24, "seed": seed}, debug=False)
    env.reset(2)
    rs0, rs1 = routing.RouterState(), routing.RouterState()
    m0, m1 = EpisodeMetrics("diag", opponent, 0), EpisodeMetrics("diag", "mirror", 1)
    idle = total = 0
    herds: list[int] = []
    while not env.done:
        p = state.parse_observation(env.state[0].observation)
        a0, rs0 = routing.route_turn(p, intent_for(p.day, p.my_farm, p.private, p.market), m0, rs0)
        if opponent == "mirror":
            p1 = state.parse_observation(env.state[1].observation)
            a1, rs1 = routing.route_turn(
                p1, intent_for(p1.day, p1.my_farm, p1.private, p1.market), m1, rs1)
        else:
            a1 = PASS_ACTION
        for act in [a0["farmer"], *a0["hands"]]:
            total += 1
            idle += bool(act and act[0] == "PASS")
        if p.hour == 23 and p.day >= 15:
            herds.append(sum(1 for r in p.my_farm["tiles"] for t in r
                             if isinstance(t, dict) and t.get("animal")))
        env.step([a0, a1])
    farm = env.steps[-1][0].observation.farms[0]
    c = telemetry.collect_episode_metrics(env, 0, "diag", opponent)
    return dict(money=env.state[0].reward, idle=100 * idle / total,
                herd=sum(herds) / len(herds) if herds else 0.0,
                tiles=sum(1 for r in farm["tiles"] for t in r if t != "LOCKED"),
                plants=c.plants_lost_unwatered, animals=c.animals_lost_unfed,
                postcond=c.postcondition_failures, discards=c.shed_discard_events)


def section_a(seed: int = 1) -> None:
    """Idle by hour, and why. Separates 'nothing to do' from 'dispatch refused work'."""
    env = make("kaggriculture", configuration={"episodeSteps": 30 * 24, "seed": seed}, debug=False)
    env.reset(2)
    rs, m = routing.RouterState(), EpisodeMetrics("diag", "pass", 0)
    idle_by_hour, total_by_hour, reason = Counter(), Counter(), Counter()
    idle_total = 0
    intent_for = _intent(False)
    while not env.done:
        p = state.parse_observation(env.state[0].observation)
        farm, priv = p.my_farm, p.private
        tasks = routing.scan_tasks(farm, p.day)
        n_units = len(routing._unit_positions(farm))
        growing = sum(1 for r in farm["tiles"] for t in r
                      if isinstance(t, dict) and t.get("kind") == "PLANT")
        empty = len(tasks["PLANT"])
        seeds_ok = any(n > 0 and not routing.planting_cutoff_passed(c, p.day)
                       for c, n in priv["seeds"].items())
        a, rs = routing.route_turn(p, intent_for(p.day, farm, priv, p.market), m, rs)
        for act in [a["farmer"], *a["hands"]]:
            total_by_hour[p.hour] += 1
            if act and act[0] == "PASS":
                idle_by_hour[p.hour] += 1
                idle_total += 1
                if empty <= 0:
                    reason["no empty tile to plant/build on"] += 1
                elif p.hour > routing._LAST_PLANTING_HOUR:
                    reason[f"PLANT blocked: past _LAST_PLANTING_HOUR({routing._LAST_PLANTING_HOUR})"] += 1
                elif growing >= n_units * routing._CROP_TILES_PER_UNIT:
                    reason["PLANT blocked: growing >= n_units*4 cap"] += 1
                elif not seeds_ok:
                    reason["PLANT blocked: no usable seed"] += 1
                else:
                    reason["PLANT allowed -- dispatch did not claim it"] += 1
        env.step([a, PASS_ACTION])
    grand = sum(total_by_hour.values())
    print(f"\n## A. Idle by hour (seed {seed}): {idle_total}/{grand} = {100*idle_total/grand:.1f}%")
    for h in range(24):
        tot, idl = total_by_hour[h], idle_by_hour[h]
        if not tot:
            continue
        pct = 100 * idl / tot
        tag = " <- planting allowed" if h <= routing._LAST_PLANTING_HOUR else ""
        print(f"   h{h:02d} {pct:5.1f}% {'#' * int(pct / 2.5)}{tag}")
    print("\n   why units idled:")
    for r, n in reason.most_common():
        print(f"     {n:6d}  {100*n/idle_total:5.1f}%  {r}")


def section_b(seed: int = 1) -> None:
    """Who waters a freshly planted tile -- its planter, or someone else?"""
    env = make("kaggriculture", configuration={"episodeSteps": 30 * 24, "seed": seed}, debug=False)
    env.reset(2)
    rs, m = routing.RouterState(), EpisodeMetrics("diag", "pass", 0)
    pending, delays = {}, []
    same = diff = turn = 0
    intent_for = _intent(False)
    while not env.done:
        p = state.parse_observation(env.state[0].observation)
        positions = routing._unit_positions(p.my_farm)
        a, rs = routing.route_turn(p, intent_for(p.day, p.my_farm, p.private, p.market), m, rs)
        for i, act in enumerate([a["farmer"], *a["hands"]]):
            if not act or i >= len(positions):
                continue
            xy = tuple(positions[i])
            if act[0] == "PLANT":
                pending[xy] = (i, turn)
            elif act[0] == "WATER" and xy in pending:
                planter, t0 = pending.pop(xy)
                delays.append(turn - t0)
                same, diff = (same + 1, diff) if planter == i else (same, diff + 1)
        env.step([a, PASS_ACTION])
        turn += 1
    tot = same + diff
    delays.sort()
    print(f"\n## B. PLANT -> WATER handoff (seed {seed}), {tot} matched pairs")
    print(f"   watered by its own planter : {same:4d} ({100*same/tot if tot else 0:.1f}%)")
    print(f"   handed to a different unit : {diff:4d} ({100*diff/tot if tot else 0:.1f}%)")
    if delays:
        print(f"   plant->water turns: median {delays[len(delays)//2]}, "
              f"p90 {delays[int(len(delays)*0.9)]}, max {delays[-1]}")


def section_c(seeds: tuple[int, ...]) -> None:
    """Every candidate intervention, measured. Three backfire; one works."""
    def arm(label, *, handoff=False, cutoff=None, land=False, opponent="pass"):
        original = routing._LAST_PLANTING_HOUR
        routing.refresh_assignments = handoff_refresh if handoff else _ORIG_REFRESH
        if cutoff is not None:
            routing._LAST_PLANTING_HOUR = cutoff
        try:
            rows = [run(s, opponent, land) for s in seeds]
        finally:
            routing.refresh_assignments = _ORIG_REFRESH
            routing._LAST_PLANTING_HOUR = original
        n = len(rows)
        print(f"   {label:<30}{sum(r['money'] for r in rows)/n:>10,.0f}"
              f"{sum(r['tiles'] for r in rows)/n:>7.0f}{sum(r['herd'] for r in rows)/n:>9.1f}"
              f"{sum(r['idle'] for r in rows)/n:>8.1f}{sum(r['plants'] for r in rows)/n:>8.2f}"
              f"{sum(r['animals'] for r in rows)/n:>9.2f}{sum(r['postcond'] for r in rows):>7}"
              f"{sum(r['discards'] for r in rows):>6}")

    for opponent in ("pass", "mirror"):
        print(f"\n## C. Interventions vs {opponent} ({len(seeds)} seeds)")
        print(f"   {'arm':<30}{'money':>10}{'tiles':>7}{'herd_ss':>9}{'idle%':>8}"
              f"{'plants':>8}{'animals':>9}{'postc':>7}{'disc':>6}")
        arm("SHIPPED baseline", opponent=opponent)
        arm("raise cutoff 9->18 only", cutoff=18, opponent=opponent)
        arm("land: buy whenever affordable", land=True, opponent=opponent)
        arm("HANDOFF FIX (cutoff stays 9)", handoff=True, opponent=opponent)
        arm("handoff + cutoff 18", handoff=True, cutoff=18, opponent=opponent)


def main() -> None:
    quick = "--quick" in sys.argv
    seeds = grid.SEEDS[:3] if quick else grid.SEEDS
    print("=" * 92)
    print("Idle-crew / herd-ceiling root-cause diagnosis -- see agent-design.md section 2.4a")
    print("=" * 92)
    section_a()
    section_b()
    section_c(seeds)
    print("\nNothing under agent/ was modified; every patch is reverted after its arm.")


if __name__ == "__main__":
    main()
