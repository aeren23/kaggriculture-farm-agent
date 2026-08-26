"""Decisive ablation: does deleting 8 melon plants WITHOUT touching the 21 wheat
second-life cells preserve the feed chain? Tests W-B.1's root-cause claim directly."""
import os, sys, tempfile, shutil, statistics as st
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "docs", "research"))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
from bench_strategy_1327 import build_variant, OPPONENT_PATHS
from agent import telemetry
assert hasattr(kg, "HINGE_GAIN")

SEEDS = [7002, 7000, 7001, 1, 2, 3]
OPPONENT = OPPONENT_PATHS["rancher_rita"]

def run_one(agent_path, seed, seat):
    env = make("kaggriculture", configuration={"episodeSteps":720,"seed":seed,"townCenterSellInterval":24,"runTimeout":100000}, debug=False)
    env.run([agent_path, OPPONENT] if seat==0 else [OPPONENT, agent_path])
    m = telemetry.collect_episode_metrics(env, seat, strategy_tag="wb1-del", opponent="rancher_rita")
    ours=m.final_money[f"player{seat}"]; theirs=m.final_money[f"player{1-seat}"]
    steps=env.steps
    wb=sum(int(o[2]) for t in range(len(steps))
           for o in ((steps[t][seat].get("action") or {}).get("market") or [])
           if isinstance(o,list) and len(o)>=3 and o[0]=="BUY_PRODUCT" and o[1]=="WHEAT")
    mel=0
    for t in range(0,len(steps),4):
        f=steps[t][0]["observation"]["farms"][seat]
        c=sum(1 for row in f["tiles"] for x in row if isinstance(x,dict) and x.get("crop")=="MELON")
        mel=max(mel,c)
    return ours-theirs, m.plants_lost_unwatered, m.animals_lost_unfed, wb, mel

workdir = tempfile.mkdtemp(prefix="wb1del_")
try:
    base = build_variant("baseline", workdir)
    dele = build_variant("wB1_melon_delete_only", workdir)
    deltas=[]
    for seed in SEEDS:
        for seat in (0,1):
            bm,bp,ba,bw,bmel = run_one(base, seed, seat)
            dm,dp,da,dw,dmel = run_one(dele, seed, seat)
            deltas.append(dm-bm)
            flip = "BRANCH-FLIP!" if abs(bw-dw)>100 else "ok"
            print(f"seed={seed} seat={seat}  base margin={bm:>+9,.0f} alost={ba} melon={bmel}  |  "
                  f"delete margin={dm:>+9,.0f} alost={da} melon={dmel}  delta={dm-bm:>+9,.0f}  branch={flip}")
    print(f"\nmean delta: {st.mean(deltas):+,.0f}   (n={len(deltas)})")
finally:
    shutil.rmtree(workdir, ignore_errors=True)
