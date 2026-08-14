"""Phase 6 acceptance: v2 (planner) vs v1 (heuristic only), head-to-head self-play.

**This is the primary gate** (`agent-design.md` section 3.2): v2 must beat v1 in >=60% of
50+ episodes. Unlike `starter`, v1 is a real opponent, and running both in the same
episode holds seed, opponent and configuration fixed so the *only* difference is the
decision layer.

Both sides drive the identical shipped stack -- `portfolio.decide` -> `routing.route_turn`
-- and differ solely in whether `planner.plan` is allowed to substitute a
rollout-selected neighbour of Layer A's intent. Neither side uses `main.py`, so the
Phase 5 canary's probe cost is excluded from both and cannot skew the timing column.

CLAUDE.md rule 7 -- configuration is printed by the run and restated in
`docs/research/simulation-results-planner-scoring.md`.

    uv run python docs/research/sim_phase6_acceptance.py                 # 50 episodes
    uv run python docs/research/sim_phase6_acceptance.py --episodes 8    # quick
    uv run python docs/research/sim_phase6_acceptance.py --floor         # vs `starter`
"""

from __future__ import annotations

import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402

from agent import constants, planner, portfolio, routing, state, telemetry  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

TPD = constants.TURNS_PER_DAY
SEASON_DAYS = 30
LIVE_TOWN_CENTER_SELL_INTERVAL = 24
ACT_TIMEOUT_MS = 1000.0
CONFIG = {"townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL,
          "episodeSteps": SEASON_DAYS * TPD}


def head_to_head(seed: int) -> dict:
    """One episode: player 0 runs v2 (planner ON), player 1 runs v1 (planner OFF)."""
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": seed,
        "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL}, debug=False)
    env.reset(2)
    router_states = {0: routing.RouterState(), 1: routing.RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag=f"p{i}", opponent="h2h", player_index=i)
               for i in (0, 1)}
    planner_state = planner.PlannerState()
    worst_turn_ms = 0.0

    while not env.done:
        payloads = {}
        for index in (0, 1):
            parsed = state.parse_observation(env.state[index].observation)
            started = time.perf_counter()
            base_intent = portfolio.decide(parsed)
            if index == 0:
                intent, planner_state = planner.plan(parsed, base_intent, planner_state, CONFIG)
            else:
                intent = base_intent
            action, router_states[index] = routing.route_turn(
                parsed, intent, metrics[index], router_states[index])
            if index == 0:
                planner_state = planner.observe_turn(parsed, action, planner_state)
                worst_turn_ms = max(worst_turn_ms, (time.perf_counter() - started) * 1000.0)
            payloads[index] = action
        env.step([payloads[0], payloads[1]])

    v2_money = env.state[0].reward
    v1_money = env.state[1].reward
    collected = telemetry.collect_episode_metrics(env, 0, "v2", "v1")
    return dict(
        seed=seed, v2=v2_money, v1=v1_money, delta=v2_money - v1_money,
        result="win" if v2_money > v1_money else ("loss" if v2_money < v1_money else "tie"),
        worst_turn_ms=worst_turn_ms,
        planned=planner_state.turns_planned, skipped=planner_state.turns_skipped,
        evaluated=planner_state.candidates_evaluated,
        abandoned=planner_state.candidates_abandoned,
        bails=planner_state.bail_events, faults=planner_state.fault_events,
        worst_plan_ms=planner_state.worst_plan_ms,
        no_ops=collected.silent_no_ops, plants=collected.plants_lost_unwatered,
        animals=collected.animals_lost_unfed, discards=collected.shed_discard_events,
    )


def floor_check(seed: int) -> dict:
    """v2 vs `starter`, for section 5.3's >= $76,700 regression floor."""
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": seed,
        "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL}, debug=False)
    env.reset(2)
    env.run(["main.py", "starter"])
    collected = telemetry.collect_episode_metrics(env, 0, "v2-floor", "starter")
    durations = collected.turn_durations_seconds or [0.0]
    return dict(seed=seed, money=env.state[0].reward, opp=env.state[1].reward,
                worst_turn_ms=max(durations) * 1000.0,
                no_ops=collected.silent_no_ops, plants=collected.plants_lost_unwatered,
                animals=collected.animals_lost_unfed,
                discards=collected.shed_discard_events)


def main() -> None:
    episodes = 50
    if "--episodes" in sys.argv:
        episodes = int(sys.argv[sys.argv.index("--episodes") + 1])

    print("=" * 104)
    print("Phase 6 acceptance -- v2 (planner) vs v1 (heuristic only), head-to-head self-play")
    print("CLAUDE.md rule 7 -- shipped portfolio.py + routing.py (Phase 4c); the ONLY difference")
    print("between the two sides is whether planner.plan may substitute an intent.")
    print(f"seeds 1..{episodes}; townCenterSellInterval {LIVE_TOWN_CENTER_SELL_INTERVAL} (LIVE); "
          f"rollout depth {planner._ROLLOUT_DAYS}d; budget {planner._PLANNER_BUDGET_MS:.0f} ms.")
    print("=" * 104)

    if "--floor" in sys.argv:
        rows = [floor_check(seed) for seed in range(1, episodes + 1)]
        monies = [r["money"] for r in rows]
        for r in rows:
            print(f"  seed {r['seed']:>2}: ${r['money']:>9,.0f}  worst turn "
                  f"{r['worst_turn_ms']:>7.1f} ms  no_ops={r['no_ops']} "
                  f"losses={r['plants']}p/{r['animals']}a discards={r['discards']}")
        print(f"\n  mean ${statistics.mean(monies):,.0f}  min ${min(monies):,.0f}  "
              f"max ${max(monies):,.0f}")
        print(f"  >= $76,700 floor: {sum(1 for m in monies if m >= 76_700)}/{len(monies)} "
              f"episodes; mean {'MEETS' if statistics.mean(monies) >= 76_700 else 'BELOW'}")
        print(f"  worst turn any episode: {max(r['worst_turn_ms'] for r in rows):.1f} ms "
              f"(actTimeout {ACT_TIMEOUT_MS:.0f} ms)")
        return

    rows = []
    for seed in range(1, episodes + 1):
        row = head_to_head(seed)
        rows.append(row)
        print(f"  seed {row['seed']:>3}: v2 ${row['v2']:>9,.0f} vs v1 ${row['v1']:>9,.0f}  "
              f"{row['delta']:>+9,.0f}  {row['result']:<5} "
              f"plan {row['worst_plan_ms']:>6.1f}ms turn {row['worst_turn_ms']:>6.1f}ms "
              f"eval={row['evaluated']} bail={row['bails']} skip={row['skipped']} "
              f"fault={row['faults']}")

    wins = sum(1 for r in rows if r["result"] == "win")
    losses = sum(1 for r in rows if r["result"] == "loss")
    ties = sum(1 for r in rows if r["result"] == "tie")
    n = len(rows)
    deltas = [r["delta"] for r in rows]

    print("\n" + "=" * 104)
    print(f"HEAD-TO-HEAD over {n} episodes")
    print("=" * 104)
    print(f"  record            {wins}W-{losses}L-{ties}T   win rate "
          f"{100 * wins / n:.1f}%   (section 3.2 gate: >= 60%)")
    print(f"  GATE              {'MET' if wins / n >= 0.60 else '** NOT MET **'}")
    print(f"  v2 mean           ${statistics.mean([r['v2'] for r in rows]):,.0f}")
    print(f"  v1 mean           ${statistics.mean([r['v1'] for r in rows]):,.0f}")
    print(f"  mean delta        ${statistics.mean(deltas):+,.0f}   "
          f"sd ${statistics.pstdev(deltas):,.0f}   "
          f"median ${statistics.median(deltas):+,.0f}")
    print(f"  delta range       ${min(deltas):+,.0f} .. ${max(deltas):+,.0f}")
    print(f"  planner           {statistics.mean([r['evaluated'] for r in rows]):.0f} candidates/episode "
          f"over {statistics.mean([r['planned'] for r in rows]):.0f} planning turns "
          f"= {statistics.mean([r['evaluated'] / max(1, r['planned']) for r in rows]):.1f}/decision")
    print(f"  bails/skips/abandons/faults  "
          f"{sum(r['bails'] for r in rows)}/{sum(r['skipped'] for r in rows)}/"
          f"{sum(r['abandoned'] for r in rows)}/{sum(r['faults'] for r in rows)}")
    print(f"  worst plan        {max(r['worst_plan_ms'] for r in rows):.1f} ms "
          f"(budget {planner._PLANNER_BUDGET_MS:.0f} ms)")
    print(f"  worst FULL turn   {max(r['worst_turn_ms'] for r in rows):.1f} ms "
          f"(actTimeout {ACT_TIMEOUT_MS:.0f} ms)  -> "
          f"{'OK' if max(r['worst_turn_ms'] for r in rows) < ACT_TIMEOUT_MS else '*** VIOLATION ***'}")
    print(f"  health (v2 side)  no_ops {sum(r['no_ops'] for r in rows)} | "
          f"plants lost {sum(r['plants'] for r in rows)} | "
          f"animals lost {sum(r['animals'] for r in rows)} | "
          f"shed discards {sum(r['discards'] for r in rows)}")


if __name__ == "__main__":
    main()
