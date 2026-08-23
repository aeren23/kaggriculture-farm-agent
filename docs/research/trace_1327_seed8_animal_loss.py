#!/usr/bin/env python3
"""Trace the exact turn/mechanism of seed=8's `animals_lost_unfed=1` under engine 1.32.7.

`tests/test_routing.py::test_multi_seed_loss_rate_bounded` started failing after the
market-model migration to 1.32.7 (agent/constants.py, agent/market.py updated for the
new `hinge` CARROT/TOMATO/EGG curves). Rather than assume the cause, this replays the
exact same harness turn by turn and calls `telemetry._count_animals_lost` directly (the
authoritative predicate, not a hand-rolled diff -- W-1 of the route-adoption plan found
that shortcut wrong once already) to find the precise turn, tile, and money/feed state
around the loss.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402

from agent import portfolio, routing, state, telemetry  # noqa: E402

_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}
SEED = 8


def main():
    env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": SEED}, debug=False)
    env.reset(2)
    router_state = routing.RouterState()
    metrics = telemetry.EpisodeMetrics(strategy_tag="trace", opponent="pass", player_index=0)

    turn = 0
    carrot_sells = []
    target_tile = (3, 3)
    while not env.done:
        farm_before = env.state[0].observation.farms[0]
        obs0 = env.state[0].observation
        parsed = state.parse_observation(obs0)
        intent = portfolio.decide(parsed)
        action0, router_state = routing.route_turn(parsed, intent, metrics, router_state)
        env.step([action0, _PASS_ACTION])
        turn += 1

        farm_after = env.state[0].observation.farms[0]
        for order in action0.get("market") or []:
            if order and order[0] == "SELL" and order[1] == "CARROT":
                carrot_sells.append((turn, order[2], farm_before["money"],
                                     obs0["market"]["prices"].get("CARROT"),
                                     obs0["market"]["inventory"].get("CARROT")))

        # Window on unit index 10 (hands[9]) specifically -- it stays assigned to
        # tile (3,3)'s FEED task the whole window; the question is why it never closes.
        UNIT = 10
        if 648 <= turn <= 697:
            tx, ty = target_tile
            positions = [farm_before["farmer"]] + list(farm_before["hands"])
            pos = positions[UNIT] if UNIT < len(positions) else None
            inv = (parsed_priv := env.state[0].observation.private)["inventories"]
            wheat = inv[UNIT].get("WHEAT", 0) if UNIT < len(inv) else "N/A"
            shed_wheat = parsed_priv["shed"].get("WHEAT", 0)
            dist = abs(pos[0] - tx) + abs(pos[1] - ty) if pos else None
            act9 = action0["hands"][UNIT - 1] if UNIT - 1 < len(action0["hands"]) else None
            print(f"t{turn:>4}(d{turn//24}h{turn%24:>2}): unit10 pos={pos} dist={dist} "
                  f"wheat_carried={wheat} shed_wheat={shed_wheat} action={act9}")

        lost = telemetry._count_animals_lost(farm_before, farm_after)
        if lost:
            day, hour = turn // 24, turn % 24
            print(f"\n=== ANIMAL LOST at turn {turn} (day {day}, hour {hour}) ===")
            for y in range(len(farm_before["tiles"])):
                for x in range(len(farm_before["tiles"][y])):
                    tb, ta = farm_before["tiles"][y][x], farm_after["tiles"][y][x]
                    if telemetry._is_animal_tile(tb) and isinstance(ta, dict) and not ta.get("animal"):
                        print(f"  tile ({x},{y}): {tb}")
            print(f"  money before: {farm_before['money']:.0f}  after: {farm_after['money']:.0f}")
            print(f"  hands: {len(farm_before['hands'])}  hires_today: {farm_before['hires_today']}")
            shed = obs0["private"]["shed"] if "private" in obs0 else None
            print(f"  our action this turn: {action0}")

    print(f"\nTotal CARROT sells: {len(carrot_sells)}")
    print("First 10:", carrot_sells[:10])
    print("Around day 20-26 (turns 480-624):")
    for t, qty, money, price, inv in carrot_sells:
        if 400 <= t <= 650:
            print(f"  turn {t:>4} (day {t//24:>2}): sold {qty:>3} @ ${price} "
                  f"(inv {inv}), money before ${money:,.0f}")

    collected = telemetry.collect_episode_metrics(env, 0, "trace", "pass")
    print(f"\nfinal: plost={collected.plants_lost_unwatered} "
          f"alost={collected.animals_lost_unfed} money={collected.final_money}")


if __name__ == "__main__":
    main()
