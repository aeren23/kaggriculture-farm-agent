"""W2g-3: confirms or refutes the collapse mechanism hypothesized in
`docs/plans/priority-2-w2g-topup-ordering-and-variance.md` section 2.3 --
that topup-last ordering lets herd growth outrun feed, so both mirror players
buy wheat from the SAME market, draining its inventory and driving the price up
before money diverges. Traces mirror seed 1 (a collapse seed under `master`'s
ordering: $30,926 vs. the current tree's $50,756) day-by-day under both
orderings, logging shed WHEAT, market WHEAT inventory/price, herd size, money,
and each player's cumulative WHEAT bought.

    uv run python docs/research/sim_priority2_w2g3_collapse_trace.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import actions, constants, market, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402
from sim_strawberry_portfolio import BASELINE  # noqa: E402

SEED = 1
SEASON_DAYS = 30
TPD = 24


def _fixed_topup(metrics, farm, private, market_state, intent, day, hire_reserve=0.0):
    """The 2026-08-19 check-order + maintenance-past-cutoff fix (both reverted from
    `agent/routing.py`, reproduced here to match V2 in `sim_priority2_w2g_ordering_ablation.py`
    exactly -- V2 is what showed the collapse, and a topup-last trace must use the SAME
    sizing V2 used, not the currently-shipped (buggy, rarely-firing) sizing."""
    total_target = intent.geese_target + intent.sheep_target + intent.cow_target
    if total_target <= 0:
        return None
    shed = private["shed"]
    herd = sum(1 for row in farm["tiles"] for tile in row if routing._is_animal(tile))
    herd += sum(shed.get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
    if day <= routing._FEED_TOPUP_LAST_DAY:
        target_herd = min(herd + routing._FEED_TOPUP_LOOKAHEAD, total_target)
    else:
        target_herd = herd
    want = routing._FEED_DAYS_BUFFER * target_herd + routing._FEED_TOPUP_MARGIN
    need = want - shed.get("WHEAT", 0)
    if need <= 0:
        return None
    unit_price = market.price("WHEAT", market_state["inventory"]["WHEAT"] - 1)
    room = constants.SHED_CAPACITY - sum(shed.values())
    available = max(0.0, farm["money"] - hire_reserve)
    budget_units = int(available * routing._FEED_TOPUP_MONEY_FRACTION) // max(1, unit_price)
    quantity = min(need, room, budget_units)
    if quantity <= 0:
        return None
    guarded = actions.guarded_buy_shed_item(
        metrics, "BUY_PRODUCT", "WHEAT", quantity, shed, constants.SHED_CAPACITY,
        farm["money"], unit_price,
    )
    return None if guarded == ["PASS"] else guarded


def make_market_orders_topup_last():
    """`master`'s queue order (land -> animals -> seeds -> topup), FIXED sizing --
    matches V2 in sim_priority2_w2g_ordering_ablation.py exactly."""
    def _market_orders(metrics, farm, private, market_state, intent, day, hour):
        feed_reserve = 0.0
        if hour == 0:
            herd = sum(1 for row in farm["tiles"] for t in row if routing._is_animal(t))
            herd += sum(private["shed"].get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
            if herd > 0 and private["shed"].get("WHEAT", 0) < herd * constants.FEED_CRITICAL_DAYS_BUFFER:
                mock = _fixed_topup(metrics, farm, private, market_state, intent, day)
                if mock is not None:
                    qty = int(mock[2]) if len(mock) > 2 else 0
                    feed_reserve = market.cumulative_buy_cost(
                        "WHEAT", qty, market_state["inventory"]["WHEAT"] - 1)

        orders = routing._hire_orders(farm, hour, intent.hire_hands, reserve_for_feed=feed_reserve)
        if hour == 1:
            current_hands = len(farm["hands"])
            reserve = (routing._cost_to_hire(intent.hire_hands)
                       if max(0, intent.hire_hands - current_hands) > 0 else 0.0)
            budget = [max(0.0, farm["money"] - reserve)]
            orders += routing._land_orders(budget, farm, intent)
            orders += routing._animal_orders(metrics, budget, farm, private, intent)
            orders += routing._seed_orders(metrics, budget, farm, private, intent, day)
            topup = _fixed_topup(metrics, farm, private, market_state, intent, day, hire_reserve=reserve)
            if topup is not None:
                orders.append(topup)

        herd = sum(1 for row in farm["tiles"] for t in row if routing._is_animal(t))
        placed = herd + sum(private["shed"].get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
        wants_more = placed < intent.geese_target + intent.sheep_target + intent.cow_target
        orders += routing._sell_orders(metrics, market_state, private["shed"], intent, herd, wants_more)
        return actions.truncate_market_orders(metrics, orders, constants.MAX_MARKET_ORDERS_PER_TURN)
    return _market_orders


def run_traced(label: str, use_topup_last: bool) -> None:
    print(f"\n{'=' * 70}\n{label}\n{'=' * 70}")
    original = routing._market_orders
    if use_topup_last:
        routing._market_orders = make_market_orders_topup_last()

    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": SEED, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="t", opponent="x", player_index=i) for i in (0, 1)}
    players = {0: BASELINE, 1: BASELINE}

    wheat_bought = {0: 0, 1: 0}
    last_key = None
    try:
        while not env.done:
            payloads = {}
            for index in (0, 1):
                parsed = state.parse_observation(env.state[index].observation)
                action, router_states[index] = routing.route_turn(
                    parsed, players[index].decide(parsed), metrics[index], router_states[index]
                )
                payloads[index] = action
                for order in action.get("market", []):
                    if order and order[0] == "BUY_PRODUCT" and len(order) > 2 and order[1] == "WHEAT":
                        wheat_bought[index] += int(order[2])

            p0 = env.state[0].observation
            day, hour = p0.day, p0.hour
            f0, f1 = p0.farms[0], p0.farms[1]
            pr0, pr1 = p0.private, env.state[1].observation.private
            m = p0.market
            wheat_inv = m["inventory"]["WHEAT"]
            wheat_price = market.price("WHEAT", wheat_inv)
            herd0 = sum(1 for row in f0["tiles"] for t in row if routing._is_animal(t))
            herd1 = sum(1 for row in f1["tiles"] for t in row if routing._is_animal(t))

            land0 = len(f0["unlocked_quadrants"])
            land1 = len(f1["unlocked_quadrants"])
            milk_inv = m["inventory"].get("MILK", 0)
            milk_price = market.price("MILK", milk_inv)
            n_hands0 = len(f0["hands"])
            n_hands1 = len(f1["hands"])
            shed_milk0 = pr0["shed"].get("MILK", 0)
            shed_milk1 = pr1["shed"].get("MILK", 0)

            key = (herd0, herd1, wheat_bought[0], wheat_bought[1], land0, land1, n_hands0, n_hands1)
            if hour == 0 or key != last_key:
                print(f"day={day:2d} hr={hour:2d} | P0: money=${f0['money']:8.0f} herd={herd0:2d} "
                      f"hands={n_hands0:2d} land={land0} shedMilk={shed_milk0:3d} "
                      f"shedW={pr0['shed'].get('WHEAT', 0):3d} boughtW={wheat_bought[0]:4d} | "
                      f"P1: money=${f1['money']:8.0f} herd={herd1:2d} hands={n_hands1:2d} "
                      f"land={land1} shedMilk={shed_milk1:3d} shedW={pr1['shed'].get('WHEAT', 0):3d} "
                      f"boughtW={wheat_bought[1]:4d} | "
                      f"mktW_px=${wheat_price:.2f} mktMilk_inv={milk_inv:5d} mktMilk_px=${milk_price:.2f}")
            last_key = key
            env.step([payloads[0], payloads[1]])
    finally:
        routing._market_orders = original

    c0 = telemetry.collect_episode_metrics(env, 0, "t", "x")
    c1 = telemetry.collect_episode_metrics(env, 1, "t", "x")
    print(f"\nFINAL: P0 money=${env.state[0].reward:.0f} (plost={c0.plants_lost_unwatered} "
          f"alost={c0.animals_lost_unfed})  P1 money=${env.state[1].reward:.0f} "
          f"(plost={c1.plants_lost_unwatered} alost={c1.animals_lost_unfed})")
    print(f"Total WHEAT bought: P0={wheat_bought[0]}  P1={wheat_bought[1]}")


if __name__ == "__main__":
    run_traced("CURRENT TREE ordering (topup FIRST) -- seed 1, mirror", use_topup_last=False)
    run_traced("MASTER-style ordering (topup LAST) -- seed 1, mirror", use_topup_last=True)
