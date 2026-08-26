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

def tile_product(tile):
    return tile.get("crop") if isinstance(tile, dict) else None

def peak_tiles(steps, seat, product):
    peak = 0
    for t in range(0, len(steps), 4):
        farm = steps[t][0]["observation"]["farms"][seat]
        c = sum(1 for row in farm["tiles"] for tile in row if tile_product(tile) == product)
        peak = max(peak, c)
    return peak

def run_one(agent_path, seed, seat):
    env = make("kaggriculture", configuration={"episodeSteps":720,"seed":seed,"townCenterSellInterval":24,"runTimeout":100000}, debug=False)
    agents = [agent_path, OPPONENT] if seat==0 else [OPPONENT, agent_path]
    env.run(agents)
    metrics = telemetry.collect_episode_metrics(env, seat, strategy_tag="wb1c-smoke", opponent="rancher_rita")
    ours = metrics.final_money[f"player{seat}"]
    theirs = metrics.final_money[f"player{1-seat}"]
    steps = env.steps
    return {
        "margin": ours-theirs, "wheat_peak": peak_tiles(steps, seat, "WHEAT"),
        "carrot_peak": peak_tiles(steps, seat, "CARROT"), "melon_peak": peak_tiles(steps, seat, "MELON"),
        "plost": metrics.plants_lost_unwatered, "alost": metrics.animals_lost_unfed,
    }

def main():
    workdir = tempfile.mkdtemp(prefix="wb1csmoke_")
    try:
        baseline = build_variant("baseline", workdir)
        variant = build_variant("wB1_wheat_replant_to_carrot", workdir)
        deltas=[]
        for seed in SEEDS:
            for seat in (0,1):
                b = run_one(baseline, seed, seat)
                v = run_one(variant, seed, seat)
                deltas.append(v["margin"]-b["margin"])
                print(f"seed={seed} seat={seat}  base margin={b['margin']:>+9,.0f} wheat={b['wheat_peak']} carrot={b['carrot_peak']} melon={b['melon_peak']} plost={b['plost']} alost={b['alost']}")
                print(f"                 var  margin={v['margin']:>+9,.0f} wheat={v['wheat_peak']} carrot={v['carrot_peak']} melon={v['melon_peak']} plost={v['plost']} alost={v['alost']}  delta={v['margin']-b['margin']:>+9,.0f}")
        print(f"\nmean delta: {sum(deltas)/len(deltas):+,.0f}")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

if __name__ == "__main__":
    main()
