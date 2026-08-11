"""Phase 5: canary instrumentation in `main.py`.

Run with `uv run pytest tests/test_canary.py -v` from the repository root.

This is **temporary code**, removed once `agent-design.md` section 6.1's two open
questions are answered by an actual submission (docs/project_plan.md Phase 7 scope).
Coverage here is deliberately lighter than a production module's -- just enough that a
broken probe is caught locally before it burns a day of the 5/day submission budget,
not an exhaustive suite for code that will not outlive this phase.

All patching goes through `monkeypatch`, per the lesson recorded in `test_main.py`'s
module docstring: `main_module.X = ...` mutates the shared `agent.X`/module-level state
directly and leaks into later tests, since `_load_main()` only isolates `main.py`'s own
globals, not the `agent` package it imports.
"""

import importlib.util
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from kaggle_environments import make  # noqa: E402

from agent import portfolio, routing, state as agent_state  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MAIN_PATH = os.path.join(_ROOT, "main.py")

# Locally measured worst case (docs/project_log.md): ~22 ms total across the sampled
# turns on a full-board mirror episode, ~108 ms on one noisy outlier at double the call
# count. 300 ms gives comfortable headroom over the shipped 10-call design without being
# a vacuous bound.
_PROBE_BOUND_MS = 300


def _load_main():
    spec = importlib.util.spec_from_file_location("submission_main_canary", _MAIN_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def main_module():
    return _load_main()


def _observation_at(step: int):
    """A real observation at a specific step, driving a fresh episode so the probe is
    exercised against genuine engine-shaped state, not a hand-built fixture. Self
    -contained per call -- no state carried between calls, unlike `test_main.py`'s
    module-reuse pattern, since each call here drives its own throwaway `env`."""
    env = make("kaggriculture", configuration={"seed": 1}, debug=False)
    env.reset(2)
    router_state = routing.RouterState()
    metrics = EpisodeMetrics(strategy_tag="probe", opponent="pass", player_index=0)
    pass_action = {"farmer": ["PASS"], "hands": [], "market": []}
    while not env.done and env.state[0].observation.step < step:
        parsed = agent_state.parse_observation(env.state[0].observation)
        action0, router_state = routing.route_turn(
            parsed, portfolio.decide(parsed), metrics, router_state)
        env.step([action0, pass_action])
    return env.state[0].observation


# --- Sandbox import verification -------------------------------------------

def test_engine_import_succeeds_locally(main_module):
    """Establishes the local baseline. The live sandbox result is a separate, genuinely
    unverifiable-locally question (agent-design.md section 6.1) -- but if this fails on
    the dev machine, something is already wrong before the canary is even worth shipping.
    """
    assert main_module._CANARY_ENGINE_IMPORT_ERROR is None
    assert main_module._canary_interpreter is not None


def test_engine_import_is_reported_exactly_once(main_module, capsys):
    """`kaggle competitions logs` shows raw stderr -- a line repeated every turn for
    719 turns would bury the one fact it exists to report."""
    main_module._canary_log_engine_import(player=0)
    main_module._canary_log_engine_import(player=0)
    main_module._canary_log_engine_import(player=0)
    captured = capsys.readouterr()
    assert captured.err.count("CANARY_ENGINE_IMPORT=") == 1
    assert "CANARY_ENGINE_IMPORT=OK player=0" in captured.err


# --- Timing probe ------------------------------------------------------------

def test_timing_probe_produces_a_well_formed_line(main_module, capsys):
    obs = _observation_at(50)
    action = main_module._decide_turn(obs)

    main_module._canary_timing_probe(obs, action)

    captured = capsys.readouterr()
    assert "CANARY_TIMING" in captured.err
    assert f"calls={main_module._CANARY_PROBE_CALLS}" in captured.err
    assert "copy_ms=" in captured.err and "interp_ms=" in captured.err
    assert "FAILED" not in captured.err


def test_timing_probe_cost_is_bounded(main_module):
    """The load-bearing safety property: the probe must not itself risk an actTimeout.
    Measured on a real mid-episode observation, not an empty board."""
    obs = _observation_at(200)
    action = main_module._decide_turn(obs)

    t0 = time.perf_counter()
    main_module._canary_timing_probe(obs, action)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    assert elapsed_ms < _PROBE_BOUND_MS, (
        f"probe took {elapsed_ms:.1f} ms, expected well under {_PROBE_BOUND_MS} ms -- "
        f"see docs/project_log.md for the local baseline this bound is set against"
    )


def test_timing_probe_does_not_mutate_the_live_observation(main_module):
    """`state.build_engine_state` does not copy its inputs (by design -- see its own
    docstring); the probe's safety therefore depends entirely on `interpreter()` only
    ever touching the `copy.deepcopy`'d state, never `obs` itself. If this regresses,
    Layer B's next turn would see contaminated state."""
    import copy as copy_module
    obs = _observation_at(150)
    before = copy_module.deepcopy({
        "farms": obs["farms"], "market": obs["market"],
        "town": obs["town"], "private": obs["private"],
    })
    action = main_module._decide_turn(obs)

    main_module._canary_timing_probe(obs, action)

    assert obs["farms"] == before["farms"]
    assert obs["market"] == before["market"]
    assert obs["town"] == before["town"]
    assert obs["private"] == before["private"]


def test_timing_probe_swallows_interpreter_failures(main_module, monkeypatch, capsys):
    """The probe must never be able to affect the real turn's outcome, even if
    `interpreter()` itself misbehaves (e.g. a future engine version changes shape)."""
    obs = _observation_at(50)
    action = main_module._decide_turn(obs)

    def _boom(*_a, **_k):
        raise RuntimeError("simulated interpreter failure")

    monkeypatch.setattr(main_module, "_canary_interpreter", _boom)
    main_module._canary_timing_probe(obs, action)  # must not raise

    captured = capsys.readouterr()
    assert "CANARY_TIMING" in captured.err
    assert "FAILED" in captured.err


def test_timing_probe_is_a_no_op_when_the_engine_import_failed(main_module, monkeypatch, capsys):
    monkeypatch.setattr(main_module, "_canary_interpreter", None)
    obs = _observation_at(50)
    action = main_module._decide_turn(obs)

    main_module._canary_timing_probe(obs, action)

    captured = capsys.readouterr()
    assert "CANARY_TIMING" not in captured.err


# --- Wall-clock summary -------------------------------------------------------

def test_wallclock_summary_prints_only_at_the_configured_interval(main_module, capsys):
    interval = main_module._CANARY_SUMMARY_INTERVAL
    for step in range(interval):
        main_module._canary_record_wallclock(step, 0.001)
    captured = capsys.readouterr()
    # Only step 0 (0 % interval == 0) should have printed among 0..interval-1.
    assert captured.err.count("CANARY_WALLCLOCK") == 1

    main_module._canary_record_wallclock(interval, 0.002)
    captured = capsys.readouterr()
    assert captured.err.count("CANARY_WALLCLOCK") == 1
    assert f"n={interval + 1}" in captured.err


def test_wallclock_summary_reports_milliseconds_multiplied_exactly_once(main_module, capsys):
    """Rule 6/R5's exact failure shape: a value already scaled once, scaled again."""
    main_module._canary_record_wallclock(0, 0.0)
    main_module._canary_record_wallclock(main_module._CANARY_SUMMARY_INTERVAL, 0.100)
    captured = capsys.readouterr()
    assert "max_ms=100.000" in captured.err, captured.err


# --- Integration: the guard around all of it in agent() ----------------------

def test_agent_at_a_probe_turn_still_returns_a_normal_action(main_module):
    """Canary code must be purely observational -- it must not change what a probe-turn
    call to `agent()` returns relative to a non-probe turn."""
    probe_step = next(iter(main_module._CANARY_PROBE_TURNS))
    obs = _observation_at(probe_step)
    assert obs["step"] == probe_step or obs.get("step") == probe_step

    action = main_module.agent(obs)
    assert isinstance(action, dict)
    assert set(action) == {"farmer", "hands", "market"}
    assert action["farmer"], "expected a real decision, not the exception fallback"


def test_canary_code_cannot_break_agent_even_if_everything_in_it_raises(
    main_module, monkeypatch
):
    """Belt-and-suspenders on the outer guard in `agent()`: even if step-extraction
    itself somehow raised, the real action must still come back."""
    def _boom(*_a, **_k):
        raise RuntimeError("canary internals broken")

    monkeypatch.setattr(main_module, "_canary_record_wallclock", _boom)
    monkeypatch.setattr(main_module, "_canary_timing_probe", _boom)

    probe_step = next(iter(main_module._CANARY_PROBE_TURNS))
    obs = _observation_at(probe_step)
    action = main_module.agent(obs)  # must not raise
    assert isinstance(action, dict)
    assert set(action) == {"farmer", "hands", "market"}
