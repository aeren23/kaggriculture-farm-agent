import os, sys, tempfile, shutil
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "docs", "research"))
from kaggle_environments import make
from bench_strategy_1327 import build_variant, OPPONENT_PATHS

SEED = 7002
SEAT = 0
OPPONENT = OPPONENT_PATHS["rancher_rita"]

def run(agent_path):
    env = make("kaggriculture", configuration={"episodeSteps":720,"seed":SEED,"townCenterSellInterval":24,"runTimeout":100000}, debug=False)
    env.run([agent_path, OPPONENT])
    return env.steps

workdir = tempfile.mkdtemp(prefix="wb1diagtopup_")
try:
    topup = build_variant("wB1_melon_to_strawberry_wheat_topup", workdir)
    steps = run(topup)
    for t in range(490, 560, 2):
        farm = steps[t][0]["observation"]["farms"][SEAT]
        priv = farm.get("private", {})
        inv = priv.get("inventory", {})
        shed = priv.get("shed", {})
        wheat_inv = inv.get("WHEAT", 0) if isinstance(inv, dict) else "?"
        wheat_shed = shed.get("WHEAT", 0) if isinstance(shed, dict) else "?"
        money = farm.get("money")
        print(t, "wheat_inv=", wheat_inv, "wheat_shed=", wheat_shed, "money=", money)
finally:
    shutil.rmtree(workdir, ignore_errors=True)
