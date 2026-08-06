"""Phase 2: `agent/state.py`'s parsing and engine-format round-trip.

The round-trip test is the item `docs/project_plan.md` Phase 2's review note
calls out to scrutinize: everything in Phase 6's rollout planner depends on
`build_engine_state` producing something the real `interpreter()` accepts
and steps identically to a live episode.

Run with `uv run pytest tests/test_state.py -v` from the repository root.
"""

import copy
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kaggle_environments import make
from kaggle_environments.envs.kaggriculture.kaggriculture import interpreter as engine_interpreter
from kaggle_environments.envs.kaggriculture.kaggriculture import random_agent

from agent import state


def _partial_run(episode_steps: int, turns: int):
    """Drive `turns` real steps of a fresh episode via manual `env.step()`, then stop.

    Deliberately not `env.run()`: `interpreter()` short-circuits entirely
    (`if env.done: return state`) once the *live* env's own state reaches
    DONE, which `env.run()` always leaves it in on return. This round-trip
    test needs `env.done` to still be False when it calls `interpreter()`
    directly on a *copied* state -- exactly the situation Phase 6's planner
    is in mid-episode -- so the episode must be left genuinely in progress,
    not completed. `episode_steps` must stay well above `turns` for that.
    """
    env = make("kaggriculture", configuration={"episodeSteps": episode_steps}, debug=False)
    env.reset(2)
    for _ in range(turns):
        obs0 = env.state[0].observation
        obs1 = env.state[1].observation
        env.step([random_agent(obs0), random_agent(obs1)])
    assert not env.done, "test setup produced a completed episode; increase episode_steps"
    return env


def test_parse_observation_reads_the_right_farm_for_each_player():
    env = make("kaggriculture", configuration={"episodeSteps": 50}, debug=False)
    env.run(["random", "random"])

    obs0 = env.steps[10][0].observation
    obs1 = env.steps[10][1].observation

    parsed0 = state.parse_observation(obs0)
    parsed1 = state.parse_observation(obs1)

    assert parsed0.player == 0
    assert parsed1.player == 1
    assert parsed0.my_farm is obs0.farms[0]
    assert parsed0.opponent_farm is obs0.farms[1]
    assert parsed1.my_farm is obs1.farms[1]
    assert parsed1.opponent_farm is obs1.farms[0]
    assert parsed0.day == obs0.day
    assert parsed0.hour == obs0.hour
    assert parsed0.step == obs0.step


def test_round_trip_matches_live_episode_next_step():
    """Build engine-format state from a mid-episode observation, step it with the
    real interpreter(), and confirm it reaches the same result stepping the live
    env with the identical actions does.
    """
    env = _partial_run(episode_steps=300, turns=150)
    obs0_before = env.steps[150][0].observation
    obs1_before = env.steps[150][1].observation

    # Compute each side's action once and reuse it for both paths below --
    # random_agent draws from the global `random` module, so calling it twice
    # would not necessarily return the same action for the same observation.
    action0 = random_agent(obs0_before)
    action1 = random_agent(obs1_before)

    rebuilt = state.build_engine_state(
        farms=copy.deepcopy(obs0_before.farms),
        market=copy.deepcopy(obs0_before.market),
        town=copy.deepcopy(obs0_before.town),
        privates=[copy.deepcopy(obs0_before.private), copy.deepcopy(obs1_before.private)],
        actions=[action0, action1],
        step=obs0_before.step,
    )
    engine_interpreter(rebuilt, env)

    env.step([action0, action1])  # ground truth: the same actions, on the same live env
    live_obs0_after = env.steps[151][0].observation
    live_obs1_after = env.steps[151][1].observation

    assert rebuilt[0].observation.farms[0]["money"] == live_obs0_after.farms[0]["money"]
    assert rebuilt[0].observation.farms[1]["money"] == live_obs0_after.farms[1]["money"]
    assert rebuilt[0].observation.farms[0]["tiles"] == live_obs0_after.farms[0]["tiles"]
    assert rebuilt[0].observation.farms[1]["tiles"] == live_obs0_after.farms[1]["tiles"]
    assert rebuilt[0].observation.market["inventory"] == live_obs0_after.market["inventory"]
    assert rebuilt[0].observation.market["prices"] == live_obs0_after.market["prices"]
    assert rebuilt[0].observation.day == live_obs0_after.day
    assert rebuilt[0].observation.hour == live_obs0_after.hour
    assert rebuilt[0].observation.private == live_obs0_after.private
    assert rebuilt[1].observation.private == live_obs1_after.private


def test_deepcopy_before_build_protects_the_live_observation():
    """`build_engine_state` does not copy anything itself -- deep-copying
    whatever must survive the call is the caller's job (agent-design.md
    section 2.3: `deepcopy` of both full farms measured at 0.39 ms). This
    confirms that contract holds: stepping a *copied* state through the real
    interpreter must leave the original live observation completely untouched.
    """
    env = _partial_run(episode_steps=50, turns=20)
    obs0_before = env.steps[20][0].observation
    obs1_before = env.steps[20][1].observation
    live_farms_snapshot = copy.deepcopy(obs0_before.farms)

    rebuilt = state.build_engine_state(
        farms=copy.deepcopy(obs0_before.farms),
        market=copy.deepcopy(obs0_before.market),
        town=copy.deepcopy(obs0_before.town),
        privates=[copy.deepcopy(obs0_before.private), copy.deepcopy(obs1_before.private)],
        actions=[{"farmer": ["WATER"], "hands": [], "market": []}, {"farmer": ["PASS"], "hands": [], "market": []}],
        step=obs0_before.step,
    )
    assert not env.done, "interpreter() would silently no-op via `if env.done: return state`"
    engine_interpreter(rebuilt, env)

    assert obs0_before.farms == live_farms_snapshot


def test_round_trip_step_cost_is_recorded():
    """Not a correctness assertion -- records the dev-machine baseline for
    agent-design.md section 2.3's rollout budget (expected ~0.129 ms/step
    full board), so it's visible in test output rather than only in a
    one-off benchmark script.
    """
    env = _partial_run(episode_steps=100_000, turns=150)  # large episode_steps: never let env.done go True mid-benchmark
    obs0_before = env.steps[150][0].observation
    obs1_before = env.steps[150][1].observation
    action = [{"farmer": ["PASS"], "hands": [], "market": []}, {"farmer": ["PASS"], "hands": [], "market": []}]

    n_iterations = 200
    total = 0.0
    for _ in range(n_iterations):
        assert not env.done  # if this ever trips, the timing below is silently measuring a no-op
        farms = copy.deepcopy(obs0_before.farms)
        market = copy.deepcopy(obs0_before.market)
        town = copy.deepcopy(obs0_before.town)
        privates = [copy.deepcopy(obs0_before.private), copy.deepcopy(obs1_before.private)]
        rebuilt = state.build_engine_state(farms, market, town, privates, action, obs0_before.step)
        start = time.perf_counter()
        engine_interpreter(rebuilt, env)
        total += time.perf_counter() - start

    ms_per_step = (total / n_iterations) * 1000
    print(f"\n[round-trip benchmark] {ms_per_step:.4f} ms/step over {n_iterations} iterations "
          f"(agent-design.md section 2.3 expects ~0.129 ms/step full board)")
    assert ms_per_step < 50, "round-trip step cost is far outside any plausible budget -- investigate before trusting Phase 6's planning"
