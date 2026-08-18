import os
import sys
import dataclasses
import numpy as np

from kaggle_environments.envs.kaggriculture import kaggriculture as kg

# §4.1 Interpreter trap assertion
assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 — wrong interpreter (use .venv / uv run)"

import agent.routing as routing
import agent.portfolio as portfolio
from agent.telemetry import EpisodeMetrics
from docs.research.sim_strawberry_portfolio import run, summarize, CANDIDATES

# Diagnostic counters
_total_requested_animal_buys = 0
_total_realized_animal_buys = 0
_total_dropped_feed_tasks = 0

_orig_animal_orders = routing._animal_orders
def _hook_animal_orders(metrics, farm, private, intent):
    day = len(metrics.days) - 1 if hasattr(metrics, 'days') else 1
    global _total_requested_animal_buys, _total_realized_animal_buys
    
    # Reimplements the demand logic to count "requests" before budget
    from agent.routing import _empty_structure_count, _can_build
    from agent import constants
    
    shed = private["shed"]
    orders = []
    
    goose_cap = min(12 if day < 15 else 20, constants.ANIMALS["GOOSE"]["max_held"])
    goose_held = shed.get("GOOSE", 0) + sum(
        1 for row in farm["tiles"] for tile in row 
        if isinstance(tile, dict) and tile.get("animal") == "GOOSE"
    )
    if goose_held < goose_cap and farm["money"] >= 300: # We count intent to buy.
        _total_requested_animal_buys += 1
        
    sheep_cap = 0 if day < 15 else 2
    sheep_held = shed.get("SHEEP", 0) + sum(
        1 for row in farm["tiles"] for tile in row 
        if isinstance(tile, dict) and tile.get("animal") == "SHEEP"
    )
    if sheep_held < sheep_cap and farm["money"] >= 500:
        _total_requested_animal_buys += 1
        
    actual = _orig_animal_orders(metrics, farm, private, intent)
    _total_realized_animal_buys += len(actual)
    return actual

routing._animal_orders = _hook_animal_orders

_orig_refresh_assignments = routing.refresh_assignments
def _hook_refresh_assignments(router_state, farm, private, tasks, positions, day, hour):
    global _total_dropped_feed_tasks
    result = _orig_refresh_assignments(router_state, farm, private, tasks, positions, day, hour)
    
    # tasks["FEED"] has all feed tasks
    feed_tasks_total = len(tasks.get("FEED", []))
    
    # How many are actually assigned?
    feed_assigned = sum(1 for op, _ in result.assignments.values() if op == "FEED")
    
    if feed_tasks_total > feed_assigned:
        _total_dropped_feed_tasks += (feed_tasks_total - feed_assigned)
        
    return result

routing.refresh_assignments = _hook_refresh_assignments

def run_w2():
    global _total_requested_animal_buys, _total_realized_animal_buys, _total_dropped_feed_tasks
    seeds = list(range(1, 9))
    
    for candidate in [CANDIDATES[4]]:
        print(f"\\n--- Running {candidate.name} (mirror) ---")
        _total_requested_animal_buys = 0
        _total_realized_animal_buys = 0
        _total_dropped_feed_tasks = 0
        
        metrics_list = []
        for s in seeds:
            res = run(s, candidate, candidate)
            metrics_list.append(res)
            print(f"Seed {s} plost: {res['plants_lost']}")
            
        res_dict = summarize(candidate.name, metrics_list)
        print(res_dict)
        print(f"Diagnostic Counters:")
        print(f"  Requested Animal Buys: {_total_requested_animal_buys}")
        print(f"  Realized Animal Buys : {_total_realized_animal_buys}")
        print(f"  Dropped FEED tasks   : {_total_dropped_feed_tasks}")

if __name__ == "__main__":
    run_w2()
