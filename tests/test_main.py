"""Phase 4 housekeeping: `main.py`'s per-turn exception safety net.

Run with `uv run pytest tests/test_main.py -v` from the repository root.

Why this file exists: an uncaught exception inside `agent()` does not cost one turn.
`kaggle_environments` marks the agent ERROR/INVALID and the **whole episode** is
forfeit -- on the live ladder that is a loss where a single `PASS` would not have been.
So `agent()` must degrade to a legal no-op action and keep playing, and it must say so
on stderr, which Kaggle captures into the downloadable per-episode agent log.

`main.py` is a script at the repository root, not part of the `agent` package, so it is
loaded here by path the same way `kaggle_environments` loads it.

**All patching goes through `monkeypatch`, deliberately.** `main.py` does
`from agent import portfolio, routing, state`, so `main_module.portfolio` *is* the shared
`agent.portfolio` module -- assigning to it directly leaks the fault injection into every
later test in the session, which the first draft of this file did (and which showed up as
a `parse_observation` stub still raising two tests later). `monkeypatch` reverts on
teardown; plain assignment does not.
"""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from kaggle_environments import make  # noqa: E402

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MAIN_PATH = os.path.join(_ROOT, "main.py")
_SAFE_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def _load_main():
    """Load `main.py` as a fresh module object, so each test gets clean module globals
    (`_router_state`, `_metrics`, `_last_step`). Note this does *not* isolate the
    `agent.*` modules it imports -- those stay shared, hence `monkeypatch`."""
    spec = importlib.util.spec_from_file_location("submission_main", _MAIN_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def main_module():
    return _load_main()


def _first_observation():
    """A real turn-0 observation, so the happy path runs against real state."""
    env = make("kaggriculture", configuration={"seed": 1}, debug=False)
    env.reset(2)
    return env.state[0].observation


def _boom(*_args, **_kwargs):
    raise RuntimeError("deliberate failure inside the decision path")


def _is_safe_action(action) -> bool:
    return (
        isinstance(action, dict)
        and action.get("farmer") == ["PASS"]
        and action.get("hands") == []
        and action.get("market") == []
    )


# --- The safety net -------------------------------------------------------

def test_agent_returns_a_safe_action_when_the_decision_path_raises(
    main_module, monkeypatch, capsys
):
    """The load-bearing test: a raising decision path must not end the episode."""
    obs = _first_observation()
    monkeypatch.setattr(main_module.portfolio, "decide", _boom)

    action = main_module.agent(obs)   # must not raise

    assert _is_safe_action(action), f"expected the PASS fallback, got {action!r}"
    captured = capsys.readouterr()
    assert "deliberate failure inside the decision path" in captured.err, (
        "the traceback must reach stderr, or the fallback is undebuggable in Kaggle's logs"
    )
    assert "RuntimeError" in captured.err


@pytest.mark.parametrize("module_attr,func_name", [
    ("state", "parse_observation"),
    ("portfolio", "decide"),
    ("routing", "route_turn"),
])
def test_every_stage_of_the_decision_path_is_covered(
    main_module, monkeypatch, module_attr, func_name
):
    """Not just Layer A -- parsing and Layer B sit inside the guarded call too."""
    obs = _first_observation()
    monkeypatch.setattr(getattr(main_module, module_attr), func_name, _boom)
    assert _is_safe_action(main_module.agent(obs))


def test_a_non_exception_error_still_ends_the_episode_rather_than_being_swallowed(
    main_module, monkeypatch
):
    """The net catches `Exception`, not `BaseException`. A `KeyboardInterrupt` or
    `SystemExit` must still propagate -- swallowing those would turn a shutdown signal
    into an infinite no-op loop."""
    def _hard_stop(*_a, **_k):
        raise KeyboardInterrupt

    monkeypatch.setattr(main_module.portfolio, "decide", _hard_stop)
    with pytest.raises(KeyboardInterrupt):
        main_module.agent(_first_observation())


def test_the_fallback_is_a_fresh_object_each_time(main_module, monkeypatch):
    """A caller that mutates the payload must not corrupt the next turn's fallback."""
    obs = _first_observation()
    monkeypatch.setattr(main_module.portfolio, "decide", _boom)

    first = main_module.agent(obs)
    first["hands"].append(["PASS"])
    first["farmer"].append("MUTATED")

    second = main_module.agent(obs)
    assert _is_safe_action(second), "the fallback leaked mutation from a previous turn"


def test_a_failing_turn_does_not_poison_the_next_one(main_module, monkeypatch):
    """`_router_state` is only rebound on a successful `route_turn`, so a raising turn
    leaves the router exactly as it was and the following turn recovers."""
    obs = _first_observation()
    state_before = main_module._router_state

    monkeypatch.setattr(main_module.portfolio, "decide", _boom)
    assert _is_safe_action(main_module.agent(obs))
    assert main_module._router_state is state_before, "router state changed on a failed turn"

    monkeypatch.undo()
    recovered = main_module.agent(obs)
    assert not _is_safe_action(recovered), "the agent should be acting again after a failure"


def test_the_happy_path_is_unchanged_by_the_wrapper(main_module):
    """The net must be invisible when nothing raises."""
    action = main_module.agent(_first_observation())
    assert isinstance(action, dict)
    assert set(action) == {"farmer", "hands", "market"}
    assert any(order and order[0] == "HIRE" for order in action["market"]), (
        "turn 0 should be hiring -- section 6.5's opening step 1"
    )


def test_an_episode_survives_an_agent_that_raises_on_some_turns(main_module, monkeypatch):
    """End-to-end: an episode whose decision path fails intermittently still runs to
    completion instead of being forfeited."""
    env = make("kaggriculture", configuration={"episodeSteps": 3 * 24, "seed": 1}, debug=False)
    env.reset(2)
    real_decide = main_module.portfolio.decide
    calls = {"n": 0}

    def _flaky(parsed):
        calls["n"] += 1
        if calls["n"] % 7 == 0:
            raise RuntimeError("intermittent failure")
        return real_decide(parsed)

    monkeypatch.setattr(main_module.portfolio, "decide", _flaky)
    while not env.done:
        env.step([main_module.agent(env.state[0].observation), dict(_SAFE_ACTION)])

    assert calls["n"] > 7, "the fault was never actually injected"
    assert all(s.status == "DONE" for s in env.state), (
        f"episode was forfeited: {[s.status for s in env.state]}"
    )
