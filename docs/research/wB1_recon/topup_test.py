import os, sys, tempfile, shutil
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "docs", "research"))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
from bench_strategy_1327 import build_variant, OPPONENT_PATHS
from agent import telemetry

assert hasattr(kg, "HINGE_GAIN")
SEEDS = [7002, 7000, 7001, 1]
OPPONENT = OPPONENT_PATHS["rancher_rita"]

def run_one(agent_path, seed, seat):
    env = make("kaggriculture", configuration={"episodeSteps":720,"seed":seed,"townCenterSellInterval":24,"runTimeout":100000}, debug=False)
    agents = [agent_path, OPPONENT] if seat==0 else [OPPONENT, agent_path]
    env.run(agents)
    metrics = telemetry.collect_episode_metrics(env, seat, strategy_tag="wb1-topup", opponent="rancher_rita")
    ours = metrics.final_money[f"player{seat}"]
    theirs = metrics.final_money[f"player{1-seat}"]
    return ours-theirs, metrics.plants_lost_unwatered, metrics.animals_lost_unfed

def main():
    workdir = tempfile.mkdtemp(prefix="wb1topup_")
    try:
        baseline = build_variant("baseline", workdir)
        topup = build_variant("wB1_melon_to_strawberry_wheat_topup", workdir)
        deltas = []
        for seed in SEEDS:
            for seat in (0,1):
                bm, bp, ba = run_one(baseline, seed, seat)
                tm, tp, ta = run_one(topup, seed, seat)
                deltas.append(tm-bm)
                print(f"seed={seed} seat={seat}  base margin={bm:>+9,.0f} plost={bp} alost={ba}  "
                      f"topup margin={tm:>+9,.0f} plost={tp} alost={ta}  delta={tm-bm:>+9,.0f}")
        print(f"\nmean delta: {sum(deltas)/len(deltas):+,.0f}")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

if __name__ == "__main__":
    main()
