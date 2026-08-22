"""W-3 (docs/plans/step3-adopt-public-agent.md): run CLAUDE.md rule 5's full
pre-submission checklist against the hardened decoded agent, the same way it is run
for `main.py` before any real submission -- adopted code does not get a lighter bar.

    uv run python docs/research/bench_3094_rule5_checklist.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import telemetry  # noqa: E402

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATH = os.path.join(REPO_ROOT, "scratch", "ext", "decoded", "main_3094_hardened.py")
SEEDS = [1, 2, 3, 7000, 4, 5, 6, 8]
MONEY_GATE = 25_000
ACT_TIMEOUT_MS = 1000.0


def main():
    print(f"File size: {os.path.getsize(PATH):,} bytes ({os.path.getsize(PATH) / (1024*1024):.3f} MiB)\n")

    print("--- random opponent smoke test (seed 1) ---")
    env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": 1, "townCenterSellInterval": 24}, debug=False)
    env.run([PATH, "random"])
    print(f"status={env.state[0].status} final=${env.state[0].reward:,.0f}")
    assert env.state[0].status == "DONE", f"agent did not finish cleanly vs random: {env.state[0].status}"

    print("\n--- starter opponent, money gate + health + timing, 8 seeds ---")
    all_ok = True
    for seed in SEEDS:
        env = make("kaggriculture", configuration={
            "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        }, debug=False)
        env.run([PATH, "starter"])
        m = telemetry.collect_episode_metrics(env, 0, "3094", "starter")
        money = env.state[0].reward
        worst_ms = m.turn_ms_percentile(100)
        gate_ok = money >= MONEY_GATE
        health_ok = m.plants_lost_unwatered == 0 and m.animals_lost_unfed == 0
        noop_ok = m.silent_no_ops == 0
        timeout_ok = worst_ms < ACT_TIMEOUT_MS
        seed_ok = gate_ok and health_ok and noop_ok and timeout_ok and env.state[0].status == "DONE"
        all_ok = all_ok and seed_ok
        print(
            f"seed={seed:>5} status={env.state[0].status} final=${money:,.0f} "
            f"(gate {'OK' if gate_ok else 'FAIL'}) plost={m.plants_lost_unwatered} "
            f"alost={m.animals_lost_unfed} (health {'OK' if health_ok else 'FAIL'}) "
            f"silent_no_ops={m.silent_no_ops} (noop {'OK' if noop_ok else 'FAIL'}) "
            f"worst_turn_ms={worst_ms:.2f} (timing {'OK' if timeout_ok else 'FAIL'})"
        )
    print(f"\nALL SEEDS PASS: {all_ok}")


if __name__ == "__main__":
    main()
