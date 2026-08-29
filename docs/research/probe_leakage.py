"""Where does a mirror game leak $1,000-scale money on OUR side?

Three candidate leaks, all measurable without touching the recorded tables:
  1. shed overflow silently discarded at the end-of-day inventory drop (shedCapacity=100
     is a TOTAL across items, and the engine drops the excess with no signal);
  2. product still sitting unsold when the game ends (reward = money, inventory scores 0);
  3. market orders that executed for fewer units than requested (shed was empty).
"""
import os, sys, warnings, collections
warnings.filterwarnings("ignore")
REPO = os.environ["KAGG_REPO"]
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "docs", "research"))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
import bench_field as BF

def _rng_matched(farm, board_size, weed_chance, rng):
    for y in range(board_size):
        for x in range(board_size):
            roll = rng.random()
            if farm["tiles"][y][x] is None and roll < weed_chance:
                farm["tiles"][y][x] = {"kind": "WEED"}
kg._spawn_weeds = _rng_matched

SHIPPED = os.path.join(REPO, "agent_route", "main.py")
CAP = 100

def run(seed):
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000}, debug=False)
    env.run([SHIPPED, SHIPPED])
    steps = env.steps
    overflow = collections.Counter()
    shortfall = collections.Counter()
    seat = 0
    for t in range(1, len(steps)):
        prev, cur = steps[t-1], steps[t]
        # (1) end-of-day drop: inventory carried at the last turn of a day, vs shed room
        if t % 24 == 0:
            pinv = prev[seat]["observation"].get("private", {}) or {}
            invs = pinv.get("inventories") or []
            held = sum(sum(d.values()) for d in invs if isinstance(d, dict))
            shed = sum((pinv.get("shed") or {}).values())
            room = max(0, CAP - shed)
            if held > room:
                overflow["units"] += held - room
        # (3) requested vs executed on SELL
        act = cur[seat].get("action") or {}
        for o in (act.get("market") or []):
            if isinstance(o, list) and len(o) >= 3 and o[0] == "SELL":
                pshed = (prev[0]["observation"].get("private") or {})
                pass
    last = steps[-1][0]["observation"]
    priv = steps[-1][seat]["observation"].get("private", {}) or {}
    shed = dict(priv.get("shed") or {})
    invs = priv.get("inventories") or []
    held = collections.Counter()
    for d in invs:
        if isinstance(d, dict): held.update(d)
    prices = (last.get("market") or {}).get("prices") or {}
    unsold_value = sum(n * float(prices.get(k, 0) or 0) for k, n in shed.items())
    unsold_value += sum(n * float(prices.get(k, 0) or 0) for k, n in held.items())
    return {
        "seed": seed,
        "bank": env.state[seat].reward,
        "overflow_units": overflow["units"],
        "shed_end": shed, "held_end": dict(held),
        "unsold_value": unsold_value,
        "prices": {k: prices.get(k) for k in ("STRAWBERRY","MILK","WOOL","MELON","WHEAT","FERTILIZER")},
    }

for s in [int(x) for x in (sys.argv[1:] or ["7000", "1", "5"])]:
    r = run(s)
    print(f"seed {r['seed']}  bank ${r['bank']:,.0f}")
    print(f"   units discarded to shed overflow (season) : {r['overflow_units']}")
    print(f"   shed at game end                          : {r['shed_end']}")
    print(f"   hand inventory at game end                : {r['held_end']}")
    print(f"   value of that at final prices             : ${r['unsold_value']:,.0f}")
    print(f"   final prices                              : {r['prices']}", flush=True)
