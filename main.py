"""Kaggriculture submission entry point.

Kaggle loads this file from `/kaggle_simulations/agent/` at runtime, so the
sibling `agent/` package must be importable relative to this file's own
directory rather than the process's working directory. The sys.path
insertion below must run before importing anything from `agent`, and must
stay the first executable statement in this file.

`__file__` is read via `globals().get(...)`, not the bare name: local
testing through `kaggle_environments` (`env.run(["main.py", ...])`) loads
this file with `exec(compile(...), {})` -- an empty globals dict that never
defines `__file__` -- and referencing the bare name there raises NameError
before `agent` is even reachable. That loader appends this file's own
directory to `sys.path` itself before executing it, so skipping the insert
in that case is safe, not just a workaround. Whether Kaggle's live
submission sandbox defines `__file__` is unverified -- see
`docs/architecture/agent-design.md` section 6.1 and `docs/project_plan.md`
Phase 5's canary. If it does, the insert below runs and pins bundle-relative
resolution explicitly, which is the safer of the two outcomes either way.
"""

import os
import sys
import traceback

_this_file = globals().get("__file__")
if _this_file:
    sys.path.insert(0, os.path.dirname(os.path.abspath(_this_file)))

from agent import portfolio, routing, state  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

def _fallback_action():
    """The one action legal from every state: no unit acts, no order is queued.

    Built fresh on each call rather than shared from a module constant, so a caller
    that mutates the returned payload cannot corrupt the next turn's fallback.
    """
    return {"farmer": ["PASS"], "hands": [], "market": []}

# Layer B's per-turn assignment state, threaded across calls. `agent()` is invoked once
# per turn with no continuity of its own, so it has to live here -- but it stays an
# explicit object rather than hidden module state, because Phase 6's planner deep-copies
# it alongside engine state when it replays Layer B inside a rollout
# (`agent-design.md` section 2.3). Layer A holds nothing: `portfolio.decide` is a pure
# function of the observation, which is what lets the planner replay it too (section 2.1).
_router_state = routing.RouterState()
_metrics = EpisodeMetrics(strategy_tag="v1", opponent="unknown", player_index=0)
_last_step = -1


def _decide_turn(obs):
    """Produce this turn's action payload. May raise; `agent()` owns the safety net.

    Layer A (`portfolio.decide`) reads state and produces the day's `DayIntent`;
    Layer B (`routing.route_turn`) executes it and returns the action payload plus its
    next `RouterState`. `state.parse_observation` is the only thing that touches the raw
    observation dict (CLAUDE.md rule 2).
    """
    global _router_state, _metrics, _last_step

    parsed = state.parse_observation(obs)

    # A step that does not advance means a fresh episode reusing this process (local
    # test harnesses do this). Reset rather than carry stale assignments into it.
    if parsed.step <= _last_step:
        _router_state = routing.RouterState()
        _metrics = EpisodeMetrics(strategy_tag="v1", opponent="unknown", player_index=parsed.player)
    _last_step = parsed.step

    intent = portfolio.decide(parsed)
    action, _router_state = routing.route_turn(parsed, intent, _metrics, _router_state)
    return action


def agent(obs):
    """Kaggriculture per-turn entry point, called once per turn with the raw observation.

    Delegates to `_decide_turn` and **never lets an exception escape**. An uncaught
    exception here does not cost one turn -- `kaggle_environments` marks the agent
    ERROR/INVALID and the whole episode is forfeit, which on the live ladder is a loss
    that a single `PASS` would not have been. So a raising turn degrades to
    `_fallback_action()` (legal from every state) and the episode continues; the next
    turn gets a fresh attempt, since `_router_state` is only rebound on a successful
    `route_turn` and is therefore never left half-updated.

    The traceback goes to **stderr**, which Kaggle captures into the per-episode agent
    log that `kaggle competitions logs <EPISODE_ID>` downloads -- so a silent fallback is
    still a debuggable one. Logging is itself guarded: a failure to report must not
    become the failure that ends the episode.

    This deliberately catches broadly. CLAUDE.md's ban on silent `except: pass` is about
    swallowing errors, not about reporting them and continuing -- here the alternative to
    catching is forfeiting the match.
    """
    try:
        return _decide_turn(obs)
    except Exception:  # noqa: BLE001 -- see docstring: forfeiting the episode is worse
        try:
            step = getattr(obs, "step", None)
            if step is None and isinstance(obs, dict):
                step = obs.get("step")
            print(f"[agent] unhandled exception at step {step}; returning PASS",
                  file=sys.stderr)
            traceback.print_exc(file=sys.stderr)
            sys.stderr.flush()
        except Exception:  # noqa: BLE001 -- reporting must never end the episode
            pass
        return _fallback_action()
