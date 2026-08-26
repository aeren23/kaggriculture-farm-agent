#!/usr/bin/env python3
"""Isolate whether the animal-death spike comes from the melon->strawberry swap
itself or from the wheat->water retargeting, by testing the swap-only ablation."""
import os
import shutil
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "docs", "research"))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402
from bench_strategy_1327 import build_variant, OPPONENT_PATHS  # noqa: E402
from agent import telemetry  # noqa: E402

assert hasattr(kg, "HINGE_GAIN")

SEEDS = [7002, 7000, 1]
OPPONENT = OPPONENT_PATHS["rancher_rita"]


def run_one(agent_path, seed, seat):
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000,
    }, debug=False)
    agents = [agent_path, OPPONENT] if seat == 0 else [OPPONENT, agent_path]
    env.run(agents)
    metrics = telemetry.collect_episode_metrics(env, seat, strategy_tag="wb1-ablation",
                                                 opponent="rancher_rita")
    ours = metrics.final_money[f"player{seat}"]
    theirs = metrics.final_money[f"player{1 - seat}"]
    return ours - theirs, metrics.plants_lost_unwatered, metrics.animals_lost_unfed


def main():
    workdir = tempfile.mkdtemp(prefix="wb1abl_")
    try:
        baseline = build_variant("baseline", workdir)
        ablation = build_variant("wB1_melon_only_ablation", workdir)
        for seed in SEEDS:
            for seat in (0, 1):
                bm, bp, ba = run_one(baseline, seed, seat)
                am, ap, aa = run_one(ablation, seed, seat)
                print(f"seed={seed} seat={seat}  base margin={bm:>+9,.0f} plost={bp} alost={ba}  "
                      f"ablation margin={am:>+9,.0f} plost={ap} alost={aa}  "
                      f"delta_margin={am-bm:>+9,.0f}")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
