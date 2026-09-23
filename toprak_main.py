"""Submission entry for Agent v2 (TOPRAK). Kaggle runs the LAST callable in this file.

The `agent2` package sits next to this file. Kaggle's loader (`kaggle_environments.agent.
get_last_callable`) execs this file without `__file__` and appends the file's directory to the END
of `sys.path`, so the directory is found from, in order: `__file__`, the loader's appended entry,
the working directory, the Kaggle mount. It is then put FIRST on `sys.path`, and an `agent2` that
another build already imported in this process is dropped -- a local bench that loads two builds
side by side must get each build's own package (a bench once ran the repo's `agent2` for both).
"""
import os
import sys


def _package_dir():
    for cand in (globals().get("__file__"), sys.path[-1] if sys.path else None, os.getcwd(),
                 "/kaggle_simulations/agent"):
        if not cand:
            continue
        d = cand if os.path.isdir(cand) else os.path.dirname(os.path.abspath(cand))
        if os.path.isfile(os.path.join(d, "agent2", "__init__.py")):
            return os.path.abspath(d)
    return None


_HERE = _package_dir()
if _HERE is not None:
    if not sys.path or sys.path[0] != _HERE:
        sys.path.insert(0, _HERE)
    _loaded = sys.modules.get("agent2")
    if _loaded is not None and not os.path.abspath(getattr(_loaded, "__file__", "") or "").startswith(
            os.path.join(_HERE, "agent2")):
        for _name in [n for n in sys.modules if n == "agent2" or n.startswith("agent2.")]:
            del sys.modules[_name]

from agent2.agent import agent as _toprak  # noqa: E402


def agent(observation, configuration=None):
    return _toprak(observation, configuration)
