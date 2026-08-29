"""Is MILK actually being sold LATE relative to when it is available?

The pull-forward candidate only has headroom if milk sits in the shed while the price is
still high. This measures the premise before anything is built: per day, how much milk we
hold, how much we sell, what the market price is, and what the standing oversupply is.

Mirror episode (our shipped build both seats), RNG-matched.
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
ITEM = sys.argv[2] if len(sys.argv) > 2 else "MILK"
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 7000

env = make("kaggriculture", configuration={
    "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
    "runTimeout": 100000}, debug=False)
env.run([SHIPPED, SHIPPED])
steps = env.steps
I0 = kg.MARKET_I0

print(f"seed {seed}  item {ITEM}   (our seat 0; opponent is the same build)")
print(f"{'day':>4}{'shed@dawn':>11}{'inv@dawn':>10}{'sold':>7}{'shedtot':>9}"
      f"{'price@dawn':>12}{'oversupply':>12}{'revenue$':>11}")
prev_money = None
for day in range(30):
    t0 = day * 24
    if t0 >= len(steps):
        break
    s0 = steps[t0]
    priv = s0[0]["observation"].get("private") or {}
    shed = priv.get("shed") or {}
    invs = priv.get("inventories") or []
    held = sum(int(d.get(ITEM, 0) or 0) for d in invs if isinstance(d, dict))
    shed_item = int(shed.get(ITEM, 0) or 0)
    shed_total = sum(int(v or 0) for v in shed.values())
    market = s0[0]["observation"].get("market") or {}
    price = (market.get("prices") or {}).get(ITEM)
    inv = (market.get("inventory") or {}).get(ITEM)
    oversupply = (inv - I0) if inv is not None else None
    sold = 0
    revenue = 0.0
    for t in range(t0, min(t0 + 24, len(steps))):
        act = steps[t][0].get("action") or {}
        for o in (act.get("market") or []):
            if isinstance(o, list) and len(o) >= 3 and o[0] == "SELL" and o[1] == ITEM:
                sold += int(o[2])
        if t > 0:
            d = (steps[t][0]["observation"]["farms"][0]["money"]
                 - steps[t-1][0]["observation"]["farms"][0]["money"])
            if d > 0 and any(isinstance(o, list) and o and o[0] == "SELL"
                             for o in ((steps[t][0].get("action") or {}).get("market") or [])):
                revenue += d
    print(f"{day:>4}{shed_item:>11}{held:>10}{sold:>7}{shed_total:>9}"
          f"{(price if price is not None else 0):>12.0f}"
          f"{(oversupply if oversupply is not None else 0):>12.0f}{revenue:>11,.0f}")
