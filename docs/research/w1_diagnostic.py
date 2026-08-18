import sys
from collections import defaultdict
import numpy as np
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6"

import agent.routing as routing
from agent.actions import truncate_market_orders

# Global tracking
diagnostic_stats = defaultdict(list)

# Hook truncate_market_orders
original_truncate = routing.actions.truncate_market_orders
def hook_truncate(metrics, orders, max_orders):
    if len(orders) > max_orders:
        diagnostic_stats["truncations"].append(len(orders) - max_orders)
    return original_truncate(metrics, orders, max_orders)
routing.actions.truncate_market_orders = hook_truncate

# Hook topup
original_topup = routing._wheat_topup_order
def hook_topup(metrics, farm, private, market_state, intent, day):
    res = original_topup(metrics, farm, private, market_state, intent, day)
    if res is not None:
        diagnostic_stats["topup_wheat_bought"].append(int(res[2]))
        diagnostic_stats["topup_cash_balance"].append(farm["money"])
    return res
routing._wheat_topup_order = hook_topup

from sim_strawberry_portfolio import BASELINE, Candidate, run

def measure(candidate, seeds, arm="pass"):
    print(f"\nMeasuring {candidate.name} ({arm} arm)...")
    results_money = []
    results_truncations = []
    results_topup_bought = []
    results_cash_balance = []
    
    for seed in seeds:
        # Reset globals
        diagnostic_stats.clear()
        diagnostic_stats["truncations"] = []
        diagnostic_stats["topup_wheat_bought"] = []
        diagnostic_stats["topup_cash_balance"] = []
        
        # Run episode
        steps = run(seed, candidate, candidate if arm == "mirror" else None)
        money = steps["money"] # run() returns a dict summarizing the run, let's see its keys if we can
        results_money.append(money)
        
        # Aggregate
        truncations = sum(diagnostic_stats["truncations"])
        avg_topup_bought = np.mean(diagnostic_stats["topup_wheat_bought"]) if diagnostic_stats["topup_wheat_bought"] else 0
        avg_cash_balance = np.mean(diagnostic_stats["topup_cash_balance"]) if diagnostic_stats["topup_cash_balance"] else 0
        
        results_truncations.append(truncations)
        results_topup_bought.append(avg_topup_bought)
        results_cash_balance.append(avg_cash_balance)
        
    print(f"  Money: ${np.mean(results_money):,.0f}")
    print(f"  Total truncations/episode: {np.mean(results_truncations):.1f}")
    print(f"  Avg top-up qty bought/purchase: {np.mean(results_topup_bought):.1f} wheat")
    print(f"  Avg cash balance when top-up called: ${np.mean(results_cash_balance):.1f}")


if __name__ == "__main__":
    seeds = range(1, 9)
    four_crop = Candidate("4-crop", strawberry=5)
    
    measure(BASELINE, seeds, "pass")
    measure(four_crop, seeds, "pass")
    
    measure(BASELINE, seeds, "mirror")
    measure(four_crop, seeds, "mirror")
