"""W-2 (docs/plans/step3-adopt-public-agent.md): wall-clock timing of the decoded
3094 agent's own per-turn decision function, following `main.py`'s own canary
methodology (time the agent() call itself, not just `interpreter()`) rather than
inventing a new approach.

The existing §2.3 numbers (34.2/50.3/65.4/104.4 ms worst-turn) came from exactly 4
seeds -- too few to trust as a worst case per this project's own rule 7 discipline
(a single-digit sample is a hypothesis, not a finding). This widens the sample and
reports the full p50/p95/max distribution per seed plus the aggregate worst turn
across all of them, so the go/no-go judgment against the 8x Kaggle-hardware derate
assumption rests on more than 4 data points.

    uv run python docs/research/bench_3094_timing.py
"""
from __future__ import annotations

import importlib.util
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HARDENED_PATH = os.path.join(REPO_ROOT, "scratch", "ext", "decoded", "main_3094_hardened.py")
SEEDS = [1, 2, 3, 7000, 4, 5, 6, 8, 42, 100, 200, 300]
ACT_TIMEOUT_MS = 1000.0
DERATE = 8.0
SAFE_LOCAL_BUDGET_MS = ACT_TIMEOUT_MS / DERATE


def _load_agent(path):
    spec = importlib.util.spec_from_file_location("m3094_timing", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.agent


def _percentile(ordered, p):
    n = len(ordered)
    index = min(n - 1, int(round(p / 100 * (n - 1))))
    return ordered[index]


def run_seed(seed, agent_fn):
    durations_ms = []

    def timed(obs, configuration=None):
        # The decoded agent's real entry point (`kaggriculture_e283_agent`) takes
        # exactly one positional argument -- calling it with two raises `TypeError`
        # (hit once already this session decoding the notebook). `configuration` is
        # accepted here only because `kaggle_environments` may call with two args;
        # it is never forwarded.
        t0 = time.perf_counter()
        result = agent_fn(obs)
        durations_ms.append((time.perf_counter() - t0) * 1000.0)
        return result

    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.run([timed, "starter"])
    ordered = sorted(durations_ms)
    return {
        "n": len(ordered),
        "p50": _percentile(ordered, 50),
        "p95": _percentile(ordered, 95),
        "max": max(ordered),
        "final": env.state[0].reward,
    }


def main():
    agent_fn = _load_agent(HARDENED_PATH)
    print(f"Safe local per-turn budget at {DERATE:.0f}x derate: {SAFE_LOCAL_BUDGET_MS:.1f} ms\n")
    all_max = []
    for seed in SEEDS:
        # Fresh module per seed -- the E279 selector's per-seat state must not leak
        # across episodes (mirrors `_last_step` reset logic main.py itself relies on).
        agent_fn = _load_agent(HARDENED_PATH)
        result = run_seed(seed, agent_fn)
        all_max.append(result["max"])
        derated_max = result["max"] * DERATE
        flag = "  <-- OVER derated budget!" if derated_max > ACT_TIMEOUT_MS else ""
        print(
            f"seed={seed:>5} n={result['n']} p50={result['p50']:.2f}ms "
            f"p95={result['p95']:.2f}ms max={result['max']:.2f}ms "
            f"(x{DERATE:.0f} = {derated_max:.1f}ms of {ACT_TIMEOUT_MS:.0f}ms){flag} "
            f"final=${result['final']:,.0f}"
        )
    print(f"\nWorst turn across all {len(SEEDS)} seeds: {max(all_max):.2f} ms local "
          f"-> {max(all_max) * DERATE:.1f} ms at {DERATE:.0f}x derate "
          f"(budget {ACT_TIMEOUT_MS:.0f} ms)")


if __name__ == "__main__":
    main()
