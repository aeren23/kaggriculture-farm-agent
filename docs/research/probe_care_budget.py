"""Premise check for an "idle unit -> CARE" guard: is there uncared animal-time, and is
there idle crew standing free to cover it?

Engine facts this relies on (kaggriculture.py, verified):
  * CARE needs the unit ON the animal tile and no-ops if `cared_today` is already set.
  * `pending_care_bonus` increments only when the animal is BOTH cared and fed that day.
  * The bonus is consumed on the next production day: `yield = min(max_held, yield+1+bonus)`
    -- so a care-day is forgone yield ONLY if the animal is below `max_held` when it
    produces. Animals sitting at the cap waste the bonus, so those days are excluded.

Measurement only -- nothing is modified. Mirror episode, RNG-matched.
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
TPD = 24
IDLE = {"PASS", ""}

def animal_tiles(farm):
    out = {}
    for y, row in enumerate(farm.get("tiles") or []):
        for x, tile in enumerate(row if isinstance(row, list) else [row]):
            if isinstance(tile, dict) and "animal" in tile:
                out[(x, y)] = tile
    return out

for seed in [int(a) for a in (sys.argv[1:] or ["7000", "1", "5"])]:
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000}, debug=False)
    env.run([SHIPPED, SHIPPED])
    steps = env.steps

    animal_days = cared_days = 0
    below_cap_days = 0
    uncared_below_cap = 0
    idle_unit_turns = 0
    uncared_with_idle = 0
    care_actions = 0

    for day in range(30):
        t_end = min(day * TPD + TPD - 1, len(steps) - 1)
        if day * TPD >= len(steps):
            break
        farm_end = steps[t_end][0]["observation"]["farms"][SEAT]
        tiles = animal_tiles(farm_end)
        if not tiles:
            continue
        # idle unit-turns available on this day
        day_idle = 0
        for t in range(day * TPD, min(day * TPD + TPD, len(steps))):
            act = steps[t][SEAT].get("action") or {}
            units = [act.get("farmer") or []] + list(act.get("hands") or [])
            for u in units:
                op = (u[0] if isinstance(u, list) and u else "")
                if str(op).upper() in IDLE:
                    day_idle += 1
                if str(op).upper() == "CARE":
                    care_actions += 1
        idle_unit_turns += day_idle

        for pos, tile in tiles.items():
            animal_days += 1
            cared = bool(tile.get("cared_today"))
            cared_days += 1 if cared else 0
            species = kg.ANIMALS.get(str(tile.get("animal")), {})
            cap = int(species.get("max_held", 6))
            below = int(tile.get("yield_units", 0) or 0) < cap
            if below:
                below_cap_days += 1
                if not cared:
                    uncared_below_cap += 1
                    if day_idle > 0:
                        uncared_with_idle += 1

    print(f"seed {seed}  bank ${env.state[SEAT].reward:,.0f}")
    print(f"   animal-days                                  : {animal_days}")
    print(f"   ...cared                                     : {cared_days} "
          f"({100*cared_days/max(1,animal_days):.1f}%)")
    print(f"   ...below max_held (a care bonus would land)   : {below_cap_days}")
    print(f"   UNCARED and below cap  = the prize            : {uncared_below_cap}")
    print(f"   ...of those, days with >=1 idle unit-turn     : {uncared_with_idle}")
    print(f"   idle unit-turns in the season                 : {idle_unit_turns}")
    print(f"   CARE actions issued                           : {care_actions}", flush=True)
