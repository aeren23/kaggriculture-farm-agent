#!/usr/bin/env python3
"""Read the package's own telemetry for its SE program, instead of inferring it from the board.

`router.py` keeps a counter dict (`_V219_REPORT`) and per-seat state (`_V219_STATES`) for its
fourth-quadrant tomato investment, and binds the dict to `agent.telemetry`. A board-level check
("did SE get unlocked?") only ever answers *no*, which is the same answer for six different
reasons: the eligibility test failed, the hire request never completed, the parent's own hand
count did not match the plan, the market queue had no room, or the commitment was abandoned.

This loads the agent as a module rather than by path -- `env.run` accepts a callable -- so after
the episode the counters can be read directly. That is the difference between "it did not fire"
and "it did not fire *because*".

`v219_gate_probe.py` evaluates the six gates readable from an observation. This covers the rest:
the seventh gate and everything downstream of qualification.

    python v219_trace.py <arm main.py> <opponent main.py> [seed ...]
"""
import importlib.util
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from kaggle_environments import make                      # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")


def load(path, alias):
    spec = importlib.util.spec_from_file_location(alias, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[alias] = module
    spec.loader.exec_module(module)
    return module


def router_of(module):
    """The loaded router module behind this agent, found by the symbols it owns."""
    for mod in list(sys.modules.values()):
        if mod is None:
            continue
        if hasattr(mod, "_V219_REPORT") and hasattr(mod, "_V219_STATES"):
            return mod
    return None


def entry_of(module):
    for name in ("_gr_entry", "_sh_entry", "_ex_entry", "agent"):
        fn = getattr(module, name, None)
        if callable(fn):
            return fn
    raise SystemExit("no callable entry point found in %s" % module)


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    arm_path, opp_path = sys.argv[1], sys.argv[2]
    seeds = [int(s) for s in sys.argv[3:]] or [4001]

    module = load(arm_path, "_v219_trace_arm")
    entry = entry_of(module)
    router = router_of(module)
    if router is None:
        raise SystemExit("this agent has no _V219 program to trace")

    print("arm      : %s" % arm_path)
    print("opponent : %s\n" % opp_path)

    for seed in seeds:
        for key in list(router._V219_REPORT):
            router._V219_REPORT[key] = 0
        router._V219_STATES.clear()

        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed})
        env.reset(2)
        env.run([entry, opp_path])

        state = router._V219_STATES.get(0) or {}
        report = dict(router._V219_REPORT)
        print("seed %-6d bank %-11s  eligible=%-7s committed=%-7s workers=%s"
              % (seed, format(float(env.state[0].reward or 0), ",.0f"),
                 state.get("eligible"), state.get("committed"),
                 sorted((state.get("workers") or {}).keys())))
        print("    telemetry: %s"
              % ", ".join("%s=%s" % (k, v) for k, v in sorted(report.items()) if v))
        if not any(report.values()):
            print("    telemetry: all counters zero -- the program never reached a request")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
