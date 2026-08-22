import importlib.util, os, sys
sys.path.insert(0, ".")
sys.path.insert(0, "docs/research")
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
assert hasattr(kg, "MAX_SHOP_INSTANCES")

DECODED_PATH = "scratch/ext/decoded/main_3094.py"
spec = importlib.util.spec_from_file_location("m3094_dbg", DECODED_PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

import patch_3094_water_rescue as rescue

original_agent = module.agent
get = module._get
seat_fn = module._seat
farm_fn = module._farm

PRINTED = [0]

def hardened(obs):
    action = original_agent(obs)
    step = min(max(0, int(get(obs, "step", 0) or 0)), 719)
    hour = int(get(obs, "hour", 0) or 0)
    before = (list(action.get("farmer", [])), [list(h) for h in action.get("hands", [])])
    action2 = rescue._water_rescue_guard(dict(obs) if isinstance(obs, dict) else obs, action, step, get, seat_fn, farm_fn)
    if hour >= 18 and PRINTED[0] < 40:
        farm = farm_fn(obs, seat_fn(obs))
        n_threats = sum(
            1 for row in (get(farm, "tiles", []) or []) for t in (row or [])
            if isinstance(t, dict) and t.get("kind") == "PLANT" and not t.get("watered_today", False)
        )
        after = (list(action2.get("farmer", [])), [list(h) for h in action2.get("hands", [])])
        if before != after or n_threats:
            print(f"step={step} day={step//24} hour={hour} threats={n_threats} before={before} after={after}")
            PRINTED[0] += 1
    return action2

env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": 1, "townCenterSellInterval": 24}, debug=False)
env.run([hardened, "starter"])
print("final:", env.state[0].reward, env.state[1].reward, env.state[0].status)
