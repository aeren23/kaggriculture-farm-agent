"""Tune K for Fix 1 on both D1 (baseline) and D2 (strawberry stress)."""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent import actions, constants, routing
from sim_strawberry_portfolio import BASELINE, CANDIDATES, run

STRAWBERRY = next(c for c in CANDIDATES if c.name == "S15 no carrot")

_ORIGINAL_MARKET_ORDERS = routing._market_orders

def get_k_market_orders(k_val):
    def _k_market_orders(metrics, farm, private, market_state, intent, day, hour):
        feed_reserve = 0.0
        if hour == 0:
            herd_size = sum(1 for row in farm["tiles"] for tile in row if routing._is_animal(tile))
            herd_size += sum(private["shed"].get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
            if herd_size > 0 and private["shed"].get("WHEAT", 0) < herd_size * constants.FEED_CRITICAL_DAYS_BUFFER:
                topup_mock = routing._wheat_topup_order(metrics, farm, private, market_state, intent, day)
                if topup_mock is not None:
                    qty_mock = int(topup_mock[2]) if len(topup_mock) > 2 else 0
                    from agent import market
                    feed_reserve = market.cumulative_buy_cost("WHEAT", qty_mock, market_state["inventory"]["WHEAT"] - 1)
                
        orders = routing._hire_orders(farm, hour, intent.hire_hands, reserve_for_feed=feed_reserve)
        if hour == 1:
            reserve = routing._cost_to_hire(intent.hire_hands)
            topup = routing._wheat_topup_order(metrics, farm, private, market_state, intent, day)
            if topup is not None:
                orders.append(topup)
                qty = int(topup[2]) if len(topup) > 2 else 0
                from agent import market
                actual_cost = market.cumulative_buy_cost("WHEAT", qty, market_state["inventory"]["WHEAT"] - 1)
                budget = [max(0.0, farm["money"] - reserve - actual_cost)]
            else:
                budget = [max(0.0, farm["money"] - reserve)]

            orders += routing._land_orders(budget, farm, intent)
            orders += routing._animal_orders(metrics, budget, farm, private, intent)
            orders += routing._seed_orders(metrics, budget, farm, private, intent, day)
        herd_size = sum(1 for row in farm["tiles"] for tile in row if routing._is_animal(tile))
        placed_or_held = herd_size + sum(private["shed"].get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
        wants_more_animals = placed_or_held < intent.geese_target + intent.sheep_target + intent.cow_target
        orders += routing._sell_orders(
            metrics, market_state, private["shed"], intent, herd_size, wants_more_animals
        )
        return actions.truncate_market_orders(metrics, orders, constants.MAX_MARKET_ORDERS_PER_TURN)
    return _k_market_orders

def measure(seeds, arm, portfolio):
    opponent = portfolio if arm == "mirror" else None
    return [run(seed, portfolio, opponent) for seed in seeds]

def report(name, rows):
    money = [r["money"] for r in rows]
    print(f"{name}: mean=${statistics.mean(money):.0f} sd=${statistics.pstdev(money):.0f} "
          f"plost={sum(r['plants_lost'] for r in rows)} alost={sum(r['animals_lost'] for r in rows)}")

if __name__ == "__main__":
    SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
    
    print("=== D1 BASELINE (cow, sheep) ===")
    print("--- WITH hands-based gate ---")
    routing._market_orders = get_k_market_orders(0.0)
    report("pass", measure(SEEDS, "pass", BASELINE))
    report("mirror", measure(SEEDS, "mirror", BASELINE))

    print("\n\n=== D2 STRAWBERRY STRESS (S15 no carrot) ===")
    print("--- WITH hands-based gate ---")
    routing._market_orders = get_k_market_orders(0.0)
    report("pass", measure(SEEDS, "pass", STRAWBERRY))
    report("mirror", measure(SEEDS, "mirror", STRAWBERRY))
    
    routing._market_orders = _ORIGINAL_MARKET_ORDERS
