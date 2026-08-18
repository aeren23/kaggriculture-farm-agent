import sys
import json
import logging

sys.path.insert(0, ".")
from docs.research import sim_strawberry_portfolio
from agent import routing

def run():
    original_route = routing.route_turn
    day_money = {}
    day_units = {}

    def trace_route(parsed, intent, metrics, state):
        res = original_route(parsed, intent, metrics, state)
        if parsed.hour == 0 and metrics.player_index == 0:
            day_money[parsed.day] = parsed.my_farm["money"]
        if parsed.hour == 1 and metrics.player_index == 0:
            positions = routing._unit_positions(parsed.my_farm)
            day_units[parsed.day] = len(positions)
            
        return res

    routing.route_turn = trace_route

    cand = next(c for c in sim_strawberry_portfolio.CANDIDATES if c.name == 'S15 no carrot')
    env = sim_strawberry_portfolio.run(3, cand, cand)
    
    print("\n--- Player 0 Start of Day (Hour 0) ---")
    for day, money in sorted(day_money.items()):
        print(f"Day {day:2d}: ${money:7.2f} | Units: {day_units.get(day)}")

if __name__ == "__main__":
    run()
