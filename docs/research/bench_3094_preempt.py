"""W-4 (docs/plans/step3-adopt-public-agent.md): measure whether the decoded agent's
disabled clone-detection/front-run system (`_PREEMPT_ENABLED`) actually helps, using
this project's own multi-seed/health-gated/two-arm rigor (CLAUDE.md rule 7) rather than
trusting the notebook's own unused feature at face value.

Two arms plus a third: `mirror` (agent vs itself -- the one scenario `_clone_distance`
is guaranteed to read as a genuine clone, distance 0) and `pass` (a do-nothing opponent,
whose farm signature should look nothing like ours -- the "does it stay quiet when it
should" check). A third arm against the reference ladder is included since this
project's own external-meta-analysis found many top agents structurally resemble each
other (derived from the same public replay data), so `_clone_distance` may fire there
too, not just in a literal mirror match.

Health (plants_lost_unwatered, animals_lost_unfed) must stay at the hardened baseline's
level in every cell -- the preemption system shifts market SELL orders, not farmer/hand
actions, so it should not interact with the rescue hands at all, but this is checked,
not assumed.

    uv run python docs/research/bench_3094_preempt.py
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
BASELINE = os.path.join(REPO_ROOT, "scratch", "ext", "decoded", "main_3094_hardened.py")
PREEMPT = os.path.join(REPO_ROOT, "scratch", "ext", "decoded", "main_3094_preempt.py")
REF = os.path.join(REPO_ROOT, "data", "external", "reference-agents")
SEEDS = (1, 2, 3, 7000, 4, 5, 6, 8)


def run_one(agent_path, opponent, seed):
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.run([agent_path, opponent])
    m = telemetry.collect_episode_metrics(env, 0, "3094", opponent)
    return env.state[0].reward, m.plants_lost_unwatered, m.animals_lost_unfed


def run_arm(agent_path, opponent, label):
    moneys, plosts, alosts = [], [], []
    for seed in SEEDS:
        money, plost, alost = run_one(agent_path, opponent, seed)
        moneys.append(money)
        plosts.append(plost)
        alosts.append(alost)
    mean = sum(moneys) / len(moneys)
    print(f"  [{label}] mean=${mean:,.0f} per-seed={[f'{m:,.0f}' for m in moneys]} "
          f"plost={plosts} alost={alosts}")
    return mean, plosts, alosts


def main():
    arms = [
        ("mirror", BASELINE),
        ("pass", "pass"),
        ("vs rancher_rita", os.path.join(REF, "rancher_rita.py")),
        ("vs broker_bea", os.path.join(REF, "broker_bea.py")),
        ("vs closer_cleo", os.path.join(REF, "closer_cleo.py")),
    ]
    for arm_name, opponent in arms:
        print(f"\n=== arm: {arm_name} ===")
        baseline_mean, bp, ba = run_arm(BASELINE, opponent, "baseline (disabled)")
        preempt_mean, pp, pa = run_arm(PREEMPT, opponent, "preempt (enabled)")
        delta = preempt_mean - baseline_mean
        health_ok = all(x == 0 for x in bp + ba + pp + pa)
        print(f"  DELTA: {'+' if delta >= 0 else ''}{delta:,.0f}  health_clean={health_ok}")


if __name__ == "__main__":
    main()
