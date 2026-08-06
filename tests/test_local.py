"""Local test harness: smoke test plus Phase 1 telemetry validation.

Run with `uv run python tests/test_local.py` from the repository root (so
`main.py` resolves as a relative path for `env.run`, per
`docs/game/kaggriculture-getting-started.md`).

Phase 0 (docs/project_plan.md): one full episode of `main.py` vs. `pass`
completes with no exceptions.

Phase 1: validates `agent/telemetry.py` against the built-in `pass` and
`random` agents, before any decision logic exists to instrument. Two
required results: `pass` produces zero no-ops and 720 idle turns; `random`
produces a non-zero postcondition-detected no-op count, proving the
detector actually catches illegal actions rather than trivially passing.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kaggle_environments import make  # noqa: E402

from agent import telemetry  # noqa: E402


def run_smoke_episode() -> None:
    """Phase 0 smoke test: `main.py` vs. `pass` completes cleanly at starting money."""
    env = make("kaggriculture", debug=True)
    env.run(["main.py", "pass"])
    starting_money = env.configuration.startingMoney
    final = env.steps[-1]
    for i, step in enumerate(final):
        print(f"[smoke] Player {i}: reward={step.reward}, status={step.status}")
        assert step.status == "DONE", f"Player {i} did not finish cleanly: {step.status}"
        assert step.reward == starting_money, (
            f"Player {i} finished with {step.reward}, expected {starting_money} "
            "(both agents only PASS in Phase 0)"
        )
    print("[smoke] OK\n")


def _run_and_collect(agents: list, player_index: int, strategy_tag: str, opponent: str):
    env = make("kaggriculture", debug=False)
    env.run(agents)
    metrics = telemetry.collect_episode_metrics(env, player_index, strategy_tag, opponent)
    metrics.write_row()
    return env, metrics


def validate_against_pass() -> None:
    """`main.py` vs. `pass`: expect zero no-ops, zero losses, and 719 idle turns.

    Not 720: `env.run`'s loop stops querying agents the instant the produced
    state reaches `episodeSteps - 1` (verified against `kaggle_environments`
    core.py's run loop), so the agent is asked to act at obs.step 0..718 --
    719 real decisions -- and never asked to act on the terminal obs.step
    719 state itself. `docs/project_plan.md` Phase 1's done-item originally
    said 720; corrected there alongside this assertion.
    """
    _, metrics = _run_and_collect(["main.py", "pass"], player_index=0, strategy_tag="phase0-stub", opponent="pass")
    print(f"[pass]   silent_no_ops={metrics.silent_no_ops} idle_turns={metrics.idle_turns} "
          f"plants_lost={metrics.plants_lost_unwatered} animals_lost={metrics.animals_lost_unfed} "
          f"result={metrics.result}")
    assert metrics.silent_no_ops == 0, "main.py vs pass should produce zero no-ops"
    assert metrics.plants_lost_unwatered == 0
    assert metrics.animals_lost_unfed == 0
    assert metrics.idle_turns == 719, "the farmer PASSes every real decision turn, with no hands hired"
    print("[pass] OK\n")


def validate_against_random() -> None:
    """`random` vs. `random`: the postcondition detector must catch illegal actions.

    A zero count here would mean the detector is broken, not that `random`
    behaved -- `random_agent` issues actions with no regard for tile state.
    """
    env, metrics = _run_and_collect(["random", "random"], player_index=0, strategy_tag="n/a", opponent="random")
    print(f"[random] silent_no_ops={metrics.silent_no_ops} (all from the postcondition path; "
          f"guard_trips={metrics.guard_trips} since the built-in `random_agent` never calls "
          f"agent/actions.py's guards -- only our own routing code will, from Phase 3 onward) "
          f"turn_ms_p50={metrics.turn_ms_percentile(50):.4f} turn_ms_p95={metrics.turn_ms_percentile(95):.4f} "
          f"turn_ms_max={metrics.turn_ms_max():.4f}")
    assert metrics.postcondition_failures > 0, (
        "random vs random produced zero no-ops -- the postcondition detector is not "
        "catching illegal actions and cannot be trusted for phases 3-4"
    )
    print("[random] OK\n")

    mid_turn = len(env.steps) // 2
    farm = env.steps[mid_turn][0].observation.farms[0]
    print(f"[random] board at turn {mid_turn} (day {env.steps[mid_turn][0].observation.day}):")
    print(telemetry.render_board(farm))
    print(f"[random] day summary: {telemetry.summarize_day(farm)}\n")


def run_episode_batch(opponent: str, n: int) -> None:
    """Run `main.py` vs. `opponent` `n` times, writing one run_log.jsonl row each."""
    results = []
    for _ in range(n):
        _, metrics = _run_and_collect(["main.py", opponent], player_index=0, strategy_tag="phase0-stub", opponent=opponent)
        results.append(metrics)

    mean_final = sum(m.final_money["player0"] for m in results) / n
    mean_no_ops = sum(m.silent_no_ops for m in results) / n
    print(f"[batch vs {opponent}] n={n} mean_final_money={mean_final:.1f} mean_no_ops={mean_no_ops:.2f}")
    for i, m in enumerate(results):
        print(f"  run {i}: result={m.result} final={m.final_money} no_ops={m.silent_no_ops}")
    print()


if __name__ == "__main__":
    run_smoke_episode()
    validate_against_pass()
    validate_against_random()
    run_episode_batch("random", n=3)
    print(f"run_log.jsonl written to: {telemetry.RUN_LOG_PATH.resolve()}")
