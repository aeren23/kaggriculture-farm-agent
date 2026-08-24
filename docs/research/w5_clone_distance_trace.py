#!/usr/bin/env python3
"""Why did widening _PREEMPT_MAX_CLONE_DISTANCE (6 -> 24) change nothing?

Traces the actual _clone_distance(obs) value, turn by turn, in real games
against the clone and against each ladder opponent -- to see whether 24 is
still too narrow, or whether the metric is structurally incapable of ever
classifying a non-clone opponent as "close enough."

Measurement only.
"""
from __future__ import annotations

import importlib.util
import os
import statistics
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is not 1.32.7")

SHIPPED = os.path.join(REPO, "agent_route", "main.py")
REF = os.path.join(REPO, "data", "external", "reference-agents")
CLONE = os.path.join(REPO, "scratch", "ext", "decoded", "main_3094.py")

OPPONENTS = {
    "clone": CLONE,
    "broker_bea": os.path.join(REF, "broker_bea.py"),
    "closer_cleo": os.path.join(REF, "closer_cleo.py"),
    "ledger_lena": os.path.join(REF, "ledger_lena.py"),
    "rancher_rita": os.path.join(REF, "rancher_rita.py"),
    "slotter_silas": os.path.join(REF, "slotter_silas.py"),
}


def load_agent_module():
    spec = importlib.util.spec_from_file_location("shipped_agent", SHIPPED)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    mod = load_agent_module()
    seed = 7000
    for name, path in OPPONENTS.items():
        env = make("kaggriculture", configuration={
            "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
            "runTimeout": 100000,
        }, debug=False)
        env.run([SHIPPED, path])
        distances = []
        checkpoints = {}
        for step, s in enumerate(env.steps):
            obs = s[0]["observation"]
            if not hasattr(obs, "get"):
                # kaggle_environments Observation supports .get via our _get()
                pass
            d = mod._clone_distance(obs)
            distances.append(d)
            day = step // 24
            if day in (1, 3, 6, 10, 15, 20, 25) and day not in checkpoints:
                checkpoints[day] = d
        print(f"{name:<14} min={min(distances):>4} "
              f"median={statistics.median(distances):>6.0f} "
              f"max={max(distances):>4}  "
              f"turns<=6: {sum(1 for d in distances if d<=6)/len(distances)*100:5.1f}%  "
              f"turns<=24: {sum(1 for d in distances if d<=24)/len(distances)*100:5.1f}%")
        print("   by day: " + "  ".join(f"d{d}={v:.0f}" for d, v in sorted(checkpoints.items())))


if __name__ == "__main__":
    main()
