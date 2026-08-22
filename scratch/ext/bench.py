"""Run our agent against the reference ladder in OUR engine (1.32.6)."""
import sys, os, json, time, itertools
sys.path.insert(0, os.path.abspath("."))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
assert hasattr(kg, "MAX_SHOP_INSTANCES"), "wrong engine"
print("engine ok")

REF = "data/external/reference-agents"
AGENTS = ["fallow_finn","wheat_walter","rotation_rosa","homestead_hana","melon_mateo",
          "rancher_rita","broker_bea","ledger_lena","slotter_silas","closer_cleo"]

def run(a, b, seed, tcsi=None):
    cfg = {"episodeSteps": 720, "seed": seed}
    if tcsi is not None: cfg["townCenterSellInterval"] = tcsi
    env = make("kaggriculture", configuration=cfg, debug=False)
    env.run([a, b])
    return env.state[0].reward, env.state[1].reward

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv)>1 else "verify"
    seeds = [int(s) for s in (sys.argv[2].split(",") if len(sys.argv)>2 else ["7000"])]
    tcsi = None if len(sys.argv)<4 or sys.argv[3]=="default" else int(sys.argv[3])
    if which == "verify":
        for name in ["rancher_rita","broker_bea"]:
            for s in seeds:
                t=time.time(); r=run(f"{REF}/{name}.py", "starter", s, tcsi)
                print(f"{name} vs starter seed={s} tcsi={tcsi}: {r[0]:.0f} / {r[1]:.0f}  ({time.time()-t:.0f}s)", flush=True)
