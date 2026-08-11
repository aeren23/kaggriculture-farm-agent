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

import copy
import os
import sys
import time
import traceback

_this_file = globals().get("__file__")
if _this_file:
    sys.path.insert(0, os.path.dirname(os.path.abspath(_this_file)))

from agent import constants, portfolio, routing, state  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

# --- Phase 5 canary: engine-import probe -------------------------------------------
# `agent-design.md` section 6.1 has never verified whether `kaggle_environments` is
# importable at all inside the live submission sandbox. Attempted at module load time
# (so it happens exactly once, cheaply) but *reported* lazily from inside `agent()`'s
# first call, not here -- see `_canary_log_engine_import`'s docstring for why.
try:
    from kaggle_environments.envs.kaggriculture.kaggriculture import (
        interpreter as _canary_interpreter,
    )
    _CANARY_ENGINE_IMPORT_ERROR = None
except Exception as _canary_import_exc:  # noqa: BLE001 -- observing *whether* this raises is the point
    _canary_interpreter = None
    _CANARY_ENGINE_IMPORT_ERROR = _canary_import_exc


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


# --- Phase 5 canary: timing instrumentation -----------------------------------------
# Both questions this block exists to answer are recorded as open in
# `agent-design.md` section 6.1: whether the engine import above actually works live,
# and what `interpreter()` really costs on Kaggle's 1.6 vCPU, replacing the *assumed*
# 8x dev-machine derate that section 2.3's rollout budget is sized against.
#
# **Remove this whole block, its three call sites inside `agent()`, and the import
# probe above once both questions are answered** -- `docs/project_plan.md` Phase 7
# scope ("submit v2 with the canary instrumentation removed").
#
# All output goes to stderr (captured into the per-episode agent log Kaggle exposes via
# `kaggle competitions logs <EPISODE_ID> 0`), one greppable line per event:
#   CANARY_ENGINE_IMPORT=OK player=<p>  |  CANARY_ENGINE_IMPORT=FAILED: <error> player=<p>
#   CANARY_TIMING step=<n> calls=<n> copy_ms=<f> copy_ms_per_call=<f> interp_ms=<f> interp_ms_per_call=<f>
#   CANARY_WALLCLOCK step=<n> n=<n> p50_ms=<f> p95_ms=<f> max_ms=<f>

# Measured locally against a full-board mirror self-play episode (docs/project_log.md):
# worst observed total probe cost was ~22 ms across 6 sampled turns at 10 calls each,
# with deepcopy dominating interpreter() cost (as agent-design.md section 2.2 already
# notes: deepcopy of both full farms is ~0.39 ms locally against ~0.13 ms/step for
# interpreter() alone). 10 keeps a comfortable margin under the 1,000 ms actTimeout even
# at a pessimistic derate, while still being enough calls to average out per-call noise.
_CANARY_PROBE_CALLS = 10

# Four samples spread across the season -- not every turn. The probe adds real cost on
# top of whatever the turn's own decision already costs, so it must stay a small
# fraction of the ~719 real per-turn decisions in an episode (Phase 1's measured count,
# not 720 -- see project_log.md). Chosen to span early/mid/late board states rather than
# cluster near the empty opening or the endgame liquidation scramble.
_CANARY_PROBE_TURNS = frozenset({100, 300, 500, 700})

_CANARY_SUMMARY_INTERVAL = constants.TURNS_PER_DAY  # once per in-game day

_canary_engine_import_logged = False
_canary_turn_durations_seconds: list[float] = []


class _CanaryEnv:
    """Minimal stand-in for `kaggle_environments`' `Environment` -- `interpreter()`
    reads only two things from it. `state.AttrDict`, not a plain dict, because
    `interpreter()` reads most config keys through the dict-safe `get(cfg, key,
    default)` helper but one (`episodeSteps`, for the last-turn watering-skip check) via
    bare `cfg.episodeSteps` attribute access; a plain dict fails that one.
    """

    def __init__(self):
        self.configuration = state.AttrDict({
            "turnsPerDay": constants.TURNS_PER_DAY,
            "boardSize": constants.BOARD_SIZE,
            "shedCapacity": constants.SHED_CAPACITY,
            "weedSpawnChance": constants.WEED_SPAWN_CHANCE,
            "townShopSellInterval": constants.TOWN_SHOP_SELL_INTERVAL,
            "townCenterSellInterval": constants.TOWN_CENTER_SELL_INTERVAL,
            "townShopUnlockInterval": constants.TOWN_SHOP_UNLOCK_INTERVAL,
            # docs/spec.md: "720 turns = 24 turns/day x 30 days" -- not a constants.py
            # entry of its own since nothing in the shipping agent needs it, only this
            # temporary probe's config stand-in.
            "episodeSteps": constants.TURNS_PER_DAY * 30,
        })
        self.done = False


def _canary_log_engine_import(player):
    """Reported lazily, from inside `agent()`'s first call, not at module-import time.

    Kaggle's per-turn log capture almost certainly wraps the call to `agent(obs)`
    itself, not the one-time module-level code that runs before it -- printing here
    instead of at the `try/except` above guarantees the line lands inside a turn's
    captured output rather than risking being emitted before capture starts.
    """
    global _canary_engine_import_logged
    if _canary_engine_import_logged:
        return
    _canary_engine_import_logged = True
    status = "OK" if _CANARY_ENGINE_IMPORT_ERROR is None else f"FAILED: {_CANARY_ENGINE_IMPORT_ERROR!r}"
    print(f"CANARY_ENGINE_IMPORT={status} player={player}", file=sys.stderr)
    sys.stderr.flush()


def _canary_timing_probe(obs, our_action):
    """Sampled at `_CANARY_PROBE_TURNS` only. Times `_CANARY_PROBE_CALLS` real
    `interpreter()` steps on a deep-copied engine-format state, with deepcopy timed
    separately from `interpreter()` itself so both can be compared against
    `agent-design.md` section 2.3's two dev-machine baselines independently.

    **Approximation, stated plainly:** the opponent's private (shed/seeds/inventories)
    is never visible to us, live or locally, so this reuses OUR OWN private as a
    structural stand-in for theirs. `interpreter()` cost scales with unit/shed content,
    which this preserves the order of magnitude of -- it is not a claim that the probe
    replays the real opponent's actual state.
    """
    if _canary_interpreter is None:
        return  # already reported by _canary_log_engine_import; nothing to time
    try:
        base_state = state.build_engine_state(
            obs["farms"], obs["market"], obs["town"],
            [obs["private"], obs["private"]],
            [our_action, _fallback_action()], obs.get("step", 0),
        )
        env_stub = _CanaryEnv()

        t0 = time.perf_counter()
        copies = [copy.deepcopy(base_state) for _ in range(_CANARY_PROBE_CALLS)]
        copy_elapsed = time.perf_counter() - t0

        t0 = time.perf_counter()
        for one_copy in copies:
            _canary_interpreter(one_copy, env_stub)
        interp_elapsed = time.perf_counter() - t0

        print(
            f"CANARY_TIMING step={obs.get('step')} calls={_CANARY_PROBE_CALLS} "
            f"copy_ms={copy_elapsed * 1000:.3f} "
            f"copy_ms_per_call={copy_elapsed / _CANARY_PROBE_CALLS * 1000:.4f} "
            f"interp_ms={interp_elapsed * 1000:.3f} "
            f"interp_ms_per_call={interp_elapsed / _CANARY_PROBE_CALLS * 1000:.4f}",
            file=sys.stderr,
        )
        sys.stderr.flush()
    except Exception:  # noqa: BLE001 -- the probe must never affect the real turn's outcome
        print(f"CANARY_TIMING step={obs.get('step')} FAILED", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        sys.stderr.flush()


def _canary_record_wallclock(step, duration_seconds):
    """Accumulates every turn's wall-clock and prints a running p50/p95/max summary
    once per in-game day, rather than only at the very end -- Phase 1 already found the
    exact final step count is not always what you'd assume (719 real decisions, not
    720; see `docs/project_log.md`), so a periodic summary survives even if something
    about the episode's length is unexpected.
    """
    _canary_turn_durations_seconds.append(duration_seconds)
    if step is None or step % _CANARY_SUMMARY_INTERVAL != 0:
        return
    ordered = sorted(_canary_turn_durations_seconds)
    n = len(ordered)

    def _pct(p):
        index = min(n - 1, int(round(p / 100 * (n - 1))))
        return ordered[index] * 1000  # seconds -> ms, multiplied exactly once (R5)

    print(
        f"CANARY_WALLCLOCK step={step} n={n} p50_ms={_pct(50):.3f} "
        f"p95_ms={_pct(95):.3f} max_ms={max(ordered) * 1000:.3f}",
        file=sys.stderr,
    )
    sys.stderr.flush()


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

    Also carries Phase 5's canary instrumentation (see the block above this function):
    reports the engine-import result once, records this turn's wall-clock, and on a
    handful of sampled turns runs a bounded `interpreter()` timing probe. All of it is
    wrapped in its own guard below -- canary code must never be able to affect the real
    turn's outcome, only observe it.
    """
    step = obs.get("step") if isinstance(obs, dict) else getattr(obs, "step", None)
    player = obs.get("player") if isinstance(obs, dict) else getattr(obs, "player", None)
    _canary_log_engine_import(player)
    turn_start = time.perf_counter()

    try:
        action = _decide_turn(obs)
    except Exception:  # noqa: BLE001 -- see docstring: forfeiting the episode is worse
        try:
            print(f"[agent] unhandled exception at step {step}; returning PASS",
                  file=sys.stderr)
            traceback.print_exc(file=sys.stderr)
            sys.stderr.flush()
        except Exception:  # noqa: BLE001 -- reporting must never end the episode
            pass
        action = _fallback_action()

    turn_duration = time.perf_counter() - turn_start
    try:
        if step is not None:
            _canary_record_wallclock(step, turn_duration)
            if step in _CANARY_PROBE_TURNS:
                _canary_timing_probe(obs, action)
    except Exception:  # noqa: BLE001 -- canary instrumentation must never affect a real turn
        pass

    return action
