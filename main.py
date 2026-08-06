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

_this_file = globals().get("__file__")
if _this_file:
    sys.path.insert(0, os.path.dirname(os.path.abspath(_this_file)))

from agent import constants  # noqa: F401,E402 -- proves the bundle-relative import path resolves


def agent(obs):
    """Kaggriculture per-turn entry point, called once per turn with the raw observation.

    Phase 0 stub (docs/project_plan.md): always passes. Decision logic lands
    in Phases 3 and 4.
    """
    return {"farmer": ["PASS"], "hands": [], "market": []}
