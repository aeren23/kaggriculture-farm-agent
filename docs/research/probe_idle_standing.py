"""What can an IDLE unit do without moving? Moving is off-limits.

A recorded route's next action for a unit assumes where that unit is standing, so an idle
hand that walks somewhere useful breaks the recording one turn later. The only strictly
additive use of an idle unit is one that costs nothing and does not move it. This counts
the standing-still opportunities, per op, so a guard is only built if a budget exists.

Ops considered, all free and position-preserving:
  CARE               -- needs an animal tile, not yet `cared_today`
  COLLECT_FERTILIZER -- needs an animal tile with `fertilizer_available`
  HARVEST            -- needs a mature plant/animal with `yield_units > 0`
  WATER              -- needs a PLANT not yet watered today
  DIG                -- needs a WEED tile
"""
import os, sys, warnings, collections
warnings.filterwarnings("ignore")
REPO = os.environ["KAGG_REPO"]
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "docs", "research"))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg

def _rng_matched(farm, board_size, weed_chance, rng):
    for y in range(board_size):
        for x in range(board_size):
            roll = rng.random()
            if farm["tiles"][y][x] is None and roll < weed_chance:
                farm["tiles"][y][x] = {"kind": "WEED"}
kg._spawn_weeds = _rng_matched

SHIPPED = os.path.join(REPO, "agent_route", "main.py")
SEAT = 0
IDLE = {"PASS", ""}

def positions(farm):
    out = [tuple(farm.get("farmer") or (0, 0))]
    out += [tuple(p) for p in (farm.get("hands") or [])]
    return out

for seed in [int(a) for a in (sys.argv[1:] or ["7000", "1", "5"])]:
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000}, debug=False)
    env.run([SHIPPED, SHIPPED])
    steps = env.steps
    idle = 0
    chances = collections.Counter()
    for t in range(len(steps)):
        obs = steps[t][0]["observation"]
        farm = obs["farms"][SEAT]
        act = steps[t][SEAT].get("action") or {}
        units = [act.get("farmer") or []] + list(act.get("hands") or [])
        pos = positions(farm)
        for i, u in enumerate(units):
            op = str(u[0]).upper() if isinstance(u, list) and u else ""
            if op not in IDLE:
                continue
            idle += 1
            if i >= len(pos):
                continue
            x, y = pos[i]
            try:
                tile = farm["tiles"][y][x]
            except Exception:
                continue
            if not isinstance(tile, dict):
                continue
            if "animal" in tile:
                if not tile.get("cared_today"):
                    chances["CARE"] += 1
                if tile.get("fertilizer_available"):
                    chances["COLLECT_FERTILIZER"] += 1
                if int(tile.get("yield_units", 0) or 0) > 0:
                    chances["HARVEST(animal)"] += 1
            elif tile.get("kind") == "PLANT":
                if int(tile.get("yield_units", 0) or 0) > 0:
                    chances["HARVEST(plant)"] += 1
                if not tile.get("watered_today"):
                    chances["WATER"] += 1
            elif tile.get("kind") == "WEED":
                chances["DIG"] += 1
    print(f"seed {seed}  bank ${env.state[SEAT].reward:,.0f}   idle unit-turns (our seat): {idle}")
    if not chances:
        print("   no standing-still opportunity of any kind")
    for k, v in chances.most_common():
        print(f"   idle AND standing on a tile where {k:<18} would work : {v}")
    print(flush=True)
