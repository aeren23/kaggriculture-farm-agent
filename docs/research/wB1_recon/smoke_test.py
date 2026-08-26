#!/usr/bin/env python3
"""W-B.1 smoke test: baseline vs wB1_melon_to_strawberry, a few seeds, both seats,
against rancher_rita (a LOW-branch opponent per step8 sec 2.1). Reports money margin,
peak melon/strawberry tile counts (confirms the surgery actually applied), and total
BUY_PRODUCT WHEAT units bought as an expert-branch fingerprint (LOW ~522, HIGH ~838
per step8 sec 3.1) -- the mandatory sec 2.2 check that the branch didn't move.
"""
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

SEEDS = [7002, 7000, 7001, 1]
OPPONENT = OPPONENT_PATHS["rancher_rita"]


def tile_product(tile):
    return tile.get("crop") if isinstance(tile, dict) else None


def peak_tiles(steps, seat, product):
    peak = 0
    for t in range(0, len(steps), 4):
        farm = steps[t][0]["observation"]["farms"][seat]
        c = sum(1 for row in farm["tiles"] for tile in row if tile_product(tile) == product)
        peak = max(peak, c)
    return peak


def wheat_bought(steps, seat):
    total = 0
    for t in range(len(steps)):
        act = steps[t][seat].get("action") or {}
        for o in (act.get("market") or []):
            if isinstance(o, list) and len(o) >= 3 and o[0] == "BUY_PRODUCT" and o[1] == "WHEAT":
                total += int(o[2])
    return total


def run_one(agent_path, seed, seat):
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000,
    }, debug=False)
    agents = [agent_path, OPPONENT] if seat == 0 else [OPPONENT, agent_path]
    env.run(agents)
    metrics = telemetry.collect_episode_metrics(env, seat, strategy_tag="wb1-smoke",
                                                 opponent="rancher_rita")
    ours = metrics.final_money[f"player{seat}"]
    theirs = metrics.final_money[f"player{1 - seat}"]
    steps = env.steps
    return {
        "ours": ours, "theirs": theirs, "margin": ours - theirs,
        "melon_peak": peak_tiles(steps, seat, "MELON"),
        "strawberry_peak": peak_tiles(steps, seat, "STRAWBERRY"),
        "wheat_bought": wheat_bought(steps, seat),
        "plost": metrics.plants_lost_unwatered, "alost": metrics.animals_lost_unfed,
    }


def main():
    workdir = tempfile.mkdtemp(prefix="wb1smoke_")
    try:
        baseline = build_variant("baseline", workdir)
        variant = build_variant("wB1_melon_to_strawberry", workdir)
        for seed in SEEDS:
            for seat in (0, 1):
                b = run_one(baseline, seed, seat)
                v = run_one(variant, seed, seat)
                branch_flip = "FLIP!" if abs(b["wheat_bought"] - v["wheat_bought"]) > 100 else "ok"
                print(f"seed={seed} seat={seat}  "
                      f"base: margin={b['margin']:>+9,.0f} melon={b['melon_peak']:>2} "
                      f"straw={b['strawberry_peak']:>2} wheat_buy={b['wheat_bought']:>4} "
                      f"plost={b['plost']} alost={b['alost']}")
                print(f"                 var:  margin={v['margin']:>+9,.0f} melon={v['melon_peak']:>2} "
                      f"straw={v['strawberry_peak']:>2} wheat_buy={v['wheat_bought']:>4} "
                      f"plost={v['plost']} alost={v['alost']}  "
                      f"delta_margin={v['margin']-b['margin']:>+9,.0f}  branch_check={branch_flip}")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
