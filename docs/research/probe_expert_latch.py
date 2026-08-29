"""Probe which expert the shipped selector latches, per seed, and why."""
import os, sys, warnings
warnings.filterwarnings("ignore")
REPO = r"c:\Users\alihe\OneDrive\Masaustu\kaggriculture-farm-agent"
if not os.path.isdir(REPO):
    REPO = os.environ["KAGG_REPO"]
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO,"docs","research"))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg

def _spawn_weeds_rng_matched(farm, board_size, weed_chance, rng):
    for y in range(board_size):
        for x in range(board_size):
            roll = rng.random()
            if farm["tiles"][y][x] is None and roll < weed_chance:
                farm["tiles"][y][x] = {"kind": "WEED"}
kg._spawn_weeds = _spawn_weeds_rng_matched

SHIPPED = os.path.join(REPO, "agent_route", "main.py")

def probe(seed):
    env = make("kaggriculture", configuration={
        "episodeSteps": 170, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000}, debug=False)
    env.run([SHIPPED, SHIPPED])
    idx = min(168, len(env.steps)-1)
    town = env.steps[idx][0]["observation"].get("town") or {}
    shops = tuple(str(v) for v in (town.get("unlocked_shops") or []))
    dominated = (len(shops) >= 2 and shops[0]=="ICE_CREAM_SHOP" and shops[1]=="YARN_STORE")
    expert = "high" if ("YARN_STORE" in shops and not dominated) else "low"
    return shops, expert, dominated

if __name__ == "__main__":
    seeds = [int(x) for x in sys.argv[1:]] or list(range(1, 41))
    n_high=n_dom=n_noyarn=0
    hi=[];dom=[];noy=[]
    for s in seeds:
        shops, expert, d = probe(s)
        tag = "DOMINATED->low" if d else ("no-YARN->low" if "YARN_STORE" not in shops else "")
        print("seed %5d  expert=%-4s  %-16s shops=%s" % (s, expert, tag, ",".join(x[:4] for x in shops)), flush=True)
        n_high += expert=="high"; n_dom += d; n_noyarn += "YARN_STORE" not in shops
        (hi if expert=="high" else (dom if d else noy)).append(s)
    n=len(seeds)
    print("\n%d seeds: HIGH %d (%.0f%%) | LOW-dominated %d (%.0f%%) | LOW-no-yarn %d (%.0f%%)"
          % (n, n_high, 100*n_high/n, n_dom, 100*n_dom/n, n_noyarn, 100*n_noyarn/n))
    print("HIGH seeds:", hi)
    print("DOMINATED seeds:", dom)
    print("NO-YARN seeds:", noy)
