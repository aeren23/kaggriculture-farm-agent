"""P4-1: Audits the baseline sell timing and market state.
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import constants, portfolio, routing, state, telemetry, market
from agent.routing import RouterState
from agent.telemetry import EpisodeMetrics

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
SEASON_DAYS = 30
TPD = 24
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

PRODUCTS_TO_TRACK = ["MELON", "MILK", "WOOL", "EGG", "WHEAT", "CARROT", "FERTILIZER"]
I0_VALS = {p: constants.MARKET_PARAMS[p]["I0"] for p in PRODUCTS_TO_TRACK}
BASE_PRICES = {p: constants.MARKET_PARAMS[p]["base"] for p in PRODUCTS_TO_TRACK}

def run_one(seed: int, mirror: bool) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="p41", opponent="x", player_index=i) for i in (0, 1)}

    sell_events = []

    while not env.done:
        obs0 = env.state[0].observation
        day = obs0.step // 24
        hour = obs0.step % 24
        
        market_inv = obs0.market["inventory"]
        current_prices = {p: market.price(p, market_inv[p]) for p in PRODUCTS_TO_TRACK}
        
        payloads = {}
        for index in (0, 1):
            if index == 1 and not mirror:
                payloads[index] = _PASS_ACTION
                continue
            parsed = state.parse_observation(env.state[index].observation)
            action, router_states[index] = routing.route_turn(
                parsed, portfolio.decide(parsed), metrics[index], router_states[index]
            )
            payloads[index] = action

        sold_this_turn = collections.defaultdict(int)
        for order in payloads[0].get("market", []):
            parts = order.split() if isinstance(order, str) else order
            if len(parts) >= 3 and parts[0] == "SELL":
                item = parts[1]
                try:
                    qty = int(parts[2])
                    sold_this_turn[item] += qty
                except ValueError:
                    pass
        
        for p in PRODUCTS_TO_TRACK:
            sell_events.append({
                "day": day,
                "hour": hour,
                "product": p,
                "inventory": market_inv.get(p, 0),
                "price": current_prices.get(p, 0),
                "sold": sold_this_turn.get(p, 0)
            })

        env.step([payloads[0], payloads[1]])

    return sell_events

def analyze(all_events):
    by_product = collections.defaultdict(list)
    for e in all_events:
        by_product[e["product"]].append(e)
        
    print("\n--- TABLE A: Do we ever actually glut? ---")
    print(f"{'Product':12s} {'Min(I-I0)':10s} {'Med(I-I0)':10s} {'Max(I-I0)':10s} {'% turns at $1':15s}")
    for p in PRODUCTS_TO_TRACK:
        events = by_product[p]
        inv_offsets = [e["inventory"] - I0_VALS[p] for e in events]
        if not inv_offsets: continue
        inv_offsets.sort()
        min_io = inv_offsets[0]
        max_io = inv_offsets[-1]
        med_io = inv_offsets[len(inv_offsets)//2]
        floor_turns = sum(1 for e in events if e["price"] == 1)
        pct_floor = (floor_turns / len(events)) * 100
        print(f"{p:12s} {min_io:<10d} {med_io:<10d} {max_io:<10d} {pct_floor:.1f}%")

    print("\n--- TABLE B: What do we realize? ---")
    print(f"{'Product':12s} {'Base Price':12s} {'Realized $/unit':15s} {'Total Vol':10s}")
    for p in PRODUCTS_TO_TRACK:
        events = by_product[p]
        total_revenue = sum(e["sold"] * e["price"] for e in events)
        total_sold = sum(e["sold"] for e in events)
        realized = total_revenue / total_sold if total_sold > 0 else 0
        print(f"{p:12s} ${BASE_PRICES[p]:<11.0f} ${realized:<14.2f} {total_sold:<10d}")

    print("\n--- TABLE C: How much is mistimed? (hour % 4 == 0) ---")
    print(f"{'Product':12s} {'% Vol Mistimed':15s} {'Est. $ Cost':15s}")
    for p in PRODUCTS_TO_TRACK:
        events = by_product[p]
        total_sold = sum(e["sold"] for e in events)
        mistimed_sold = sum(e["sold"] for e in events if e["hour"] % 4 == 0)
        pct_mistimed = (mistimed_sold / total_sold) * 100 if total_sold > 0 else 0
        
        drains = {"WHEAT": 5, "MILK": 3, "CARROT": 3, "WOOL": 2, "EGG": 2, "MELON": 0, "FERTILIZER": 0}
        cost = 0
        for e in events:
            if e["hour"] % 4 == 0 and e["sold"] > 0:
                drain = drains[p]
                price_now = e["price"]
                price_if_waited = market.price(p, e["inventory"] - drain)
                cost += e["sold"] * max(0, price_if_waited - price_now)
        
        print(f"{p:12s} {pct_mistimed:>5.1f}%          ${cost:<14.2f}")

    print("\n--- TABLE D: How much sells unfloored? (days < 15) ---")
    print(f"{'Product':12s} {'Vol < d15':12s} {'Realized $/unit':15s}")
    for p in PRODUCTS_TO_TRACK:
        events = [e for e in by_product[p] if e["day"] < 15]
        total_revenue = sum(e["sold"] * e["price"] for e in events)
        total_sold = sum(e["sold"] for e in events)
        realized = total_revenue / total_sold if total_sold > 0 else 0
        print(f"{p:12s} {total_sold:<12d} ${realized:<14.2f}")

    print("\n--- TABLE E: What does liquidation realize? (days >= 25) ---")
    print(f"{'Product':12s} {'Vol >= d25':12s} {'Realized $/unit':15s}")
    for p in PRODUCTS_TO_TRACK:
        events = [e for e in by_product[p] if e["day"] >= 25]
        total_revenue = sum(e["sold"] * e["price"] for e in events)
        total_sold = sum(e["sold"] for e in events)
        realized = total_revenue / total_sold if total_sold > 0 else 0
        print(f"{p:12s} {total_sold:<12d} ${realized:<14.2f}")

if __name__ == "__main__":
    for arm, mirror in (("mirror", True), ("pass", False)):
        print(f"\n================ ARM: {arm.upper()} ================\n")
        all_events = []
        for s in SEEDS:
            all_events.extend(run_one(s, mirror))
        analyze(all_events)
