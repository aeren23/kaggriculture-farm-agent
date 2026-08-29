"""How often is `_PREEMPT_MAX_CLONE_DISTANCE = 6` actually satisfied, per opponent?

Preemption is the one guard measured to move a mirror matchup (16.7% -> 87.5% vs a
clone, agent_route/README.md). Live, the same-planting-profile bucket is 46 episodes at
34.8%, where +$1k would buy +24pp -- so whether the gate is even open there is the first
thing to check before tuning anything.
"""
import os, sys, warnings, statistics as st
warnings.filterwarnings("ignore")
REPO = os.environ["KAGG_REPO"]
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "docs", "research"))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
import importlib.util, tempfile, shutil
import bench_field as BF

def _rng_matched(farm, board_size, weed_chance, rng):
    for y in range(board_size):
        for x in range(board_size):
            roll = rng.random()
            if farm["tiles"][y][x] is None and roll < weed_chance:
                farm["tiles"][y][x] = {"kind": "WEED"}
kg._spawn_weeds = _rng_matched

spec = importlib.util.spec_from_file_location("ar", os.path.join(REPO, "agent_route", "main.py"))
AR = importlib.util.module_from_spec(spec); spec.loader.exec_module(AR)
SHIPPED = os.path.join(REPO, "agent_route", "main.py")
WORK = tempfile.mkdtemp(prefix="clonedist_")

def opp_path(name):
    bucket, override = BF.LADDER[name]
    if override is None: return BF.OPPONENT_PATHS[name]
    if override.startswith("file:"): return override[len("file:"):]
    p = os.path.join(WORK, f"opp_{name}.py"); shutil.copyfile(SHIPPED, p)
    open(p, "a", encoding="utf-8").write("\n\n" + override)
    return p

WINDOW = (AR._PREEMPT_START, AR._PREEMPT_STOP)
LIMIT = AR._PREEMPT_MAX_CLONE_DISTANCE
print(f"gate: distance <= {LIMIT}, steps {WINDOW[0]}..{WINDOW[1]}\n")
print(f"{'opponent':<26}{'open%':>8}{'median d':>10}{'p90 d':>8}{'max d':>8}")
for name in sys.argv[1:]:
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": 5, "townCenterSellInterval": 24,
        "runTimeout": 100000}, debug=False)
    env.run([SHIPPED, opp_path(name)])
    ds = []
    for t in range(WINDOW[0], min(WINDOW[1], len(env.steps))):
        obs = env.steps[t][0]["observation"]
        ds.append(AR._clone_distance(obs))
    openpct = 100 * sum(1 for d in ds if d <= LIMIT) / len(ds)
    ds_s = sorted(ds)
    print(f"{name:<26}{openpct:>7.1f}%{st.median(ds):>10.0f}"
          f"{ds_s[int(0.9*len(ds_s))]:>8.0f}{max(ds):>8.0f}", flush=True)
