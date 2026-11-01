"""Submission entry for Agent v2 (TOPRAK). Kaggle runs the LAST callable in this file."""
import os
import sys

for _p in (os.path.dirname(os.path.abspath(globals().get("__file__", "") or ".")), "/kaggle_simulations/agent"):
    if _p and _p not in sys.path and os.path.isdir(os.path.join(_p, "agent2")):
        sys.path.insert(0, _p)

from agent2.agent import agent as _toprak  # noqa: E402


def agent(observation, configuration=None):
    return _toprak(observation, configuration)
