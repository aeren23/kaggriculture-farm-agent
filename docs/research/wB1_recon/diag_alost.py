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

workdir = tempfile.mkdtemp(prefix="wb1diag_")
try:
    baseline = build_variant("baseline", workdir)
    ablation = build_variant("wB1_melon_only_ablation", workdir)
    base_steps = run(baseline)
    abl_steps = run(ablation)

    def unfed_events(steps):
        events = []
        prev = {}
        for t in range(len(steps)):
            farm = steps[t][0]["observation"]["farms"][SEAT]
            for y, row in enumerate(farm["tiles"]):
                for x, tile in enumerate(row):
                    if isinstance(tile, dict) and "animal" in tile:
                        pos = (x, y)
                        cu = tile.get("consecutive_unfed")
                        if prev.get(pos) != cu:
                            events.append((t, pos, tile.get("animal"), cu))
                            prev[pos] = cu
        return events

    be = unfed_events(base_steps)
    ae = unfed_events(abl_steps)
    print("BASELINE unfed-transition events (t, pos, animal, consecutive_unfed):")
    for e in be:
        if e[3] and e[3] >= 1:
            print(" ", e)
    print("\nABLATION unfed-transition events:")
    for e in ae:
        if e[3] and e[3] >= 1:
            print(" ", e)
finally:
    shutil.rmtree(workdir, ignore_errors=True)

print("\n--- re-run: full transition dump around t=500-560 for ABLATION ---")
for t in range(500, 560):
    farm = abl_steps[t][0]["observation"]["farms"][SEAT]
    animals = [(x,y,tile.get('animal'),tile.get('consecutive_unfed')) for y,row in enumerate(farm['tiles']) for x,tile in enumerate(row) if isinstance(tile,dict) and 'animal' in tile]
    inv = abl_steps[t][0]["observation"]["farms"][SEAT].get("private",{}).get("inventory",{})
    wheat_inv = inv.get("WHEAT", 0) if isinstance(inv, dict) else "?"
    n_unfed = sum(1 for a in animals if a[3] and a[3]>=1)
    n_unfed2 = sum(1 for a in animals if a[3] and a[3]>=2)
    if n_unfed2 or (t % 24 == 0):
        print(t, 'wheat_inv=', wheat_inv, 'n_unfed>=1:', n_unfed, 'n_unfed>=2:', n_unfed2, 'total animals', len(animals))
