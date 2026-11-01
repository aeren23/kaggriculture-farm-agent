"""L5 — market orders (v0): sell to keep cash flowing, buy what today's plan needs.

Queue order matters (engine `_process_market` settles slot by slot): sells go first so the cash
they raise funds the purchases behind them, and a turn never lists more than 10 orders.
"""
from __future__ import annotations

import math

from . import engine as E
from . import params as P
from . import plan as PL


def _carried(world, item: str) -> int:
    return sum(int(inv.get(item, 0)) for inv in world.inventories)


def workload_hands(world, lay) -> int:
    """Hands needed today: every mandatory action plus walking, spread over ~20 useful turns."""
    if world.day == 0:
        return P.OPENING_HANDS
    plants = len(world.plants())
    animals = world.placed_animals()
    work = plants + 3.5 * animals + 1.5 * (len(lay.crop) + len(lay.build)) + 8
    hands = math.ceil(work / P.ACTIONS_PER_HAND) - 1
    return max(P.MIN_HANDS, min(P.MAX_HANDS, hands))


def _sell_orders(world, shed_after: dict, keep: dict, panic: bool = False) -> list:
    """Continuous metered selling: holding goods fills the shared 100-unit shed and ends in a dump."""
    day = world.day
    orders = []
    for item in E.PRODUCTS:
        have = int(shed_after.get(item, 0)) - int(keep.get(item, 0))
        if have <= 0:
            continue
        inv = float(world.market_inv.get(item, E.MARKET_I0))
        qty = have
        if not panic and day < P.LIQUIDATION_DAY and item in P.STEEP:
            qty = min(have, P.STEEP_PER_TURN)
        orders.append((E.sale_value(item, inv, qty), ["SELL", item, int(qty)]))
    orders.sort(key=lambda vo: -vo[0])
    return orders


def orders(world, lay, shed_after: dict, telemetry: dict) -> list:
    day, hour = world.day, world.hour
    herd = world.herd()
    n_animals = sum(herd.values())
    last = day >= E.LAST_DAY

    # ---- what the shed must keep (capacity 100 is shared by every item) --------------------------
    keep = {}
    carried_total = sum(int(v) for inv in world.inventories for k, v in inv.items() if k in E.PRODUCTS)
    load = sum(int(v) for k, v in shed_after.items() if k in E.PRODUCTS) + carried_total
    crowded = load > P.SHED_PANIC or (hour >= 18 and load > P.SHED_NIGHT_LIMIT)
    wheat_stock = int(shed_after.get("WHEAT", 0)) + _carried(world, "WHEAT")
    if not last:
        keep["WHEAT"] = int(shed_after.get("WHEAT", 0))          # default: wheat is feed, not stock
        if wheat_stock > n_animals * P.WHEAT_SELL_ABOVE:
            keep["WHEAT"] = max(0, int(n_animals * P.WHEAT_SELL_DOWNTO) - _carried(world, "WHEAT"))
    if world.plants("STRAWBERRY") and day < P.LIQUIDATION_DAY:
        keep["FERTILIZER"] = 5 if crowded else P.FERTILIZER_KEEP

    sells = _sell_orders(world, shed_after, keep, crowded)
    cash = world.money + 0.8 * sum(v for v, _ in sells)
    queue = [o for _, o in sells]
    shed_room = E.SHED_CAPACITY - sum(int(v) for v in shed_after.values()) + sum(o[2] for o in queue)
    reserve = 0 if hour == 0 else P.HIRE_RESERVE
    buys = []

    def afford(cost: float) -> bool:
        return cash - cost >= reserve

    # ---- 1. feed wheat (survival first; ignores the reserve) ---------------------------------
    if not last:
        need = 0
        if wheat_stock < n_animals * P.WHEAT_BUY_BELOW:
            need = int(n_animals * P.WHEAT_BUY_UPTO) - wheat_stock
        if day == 0:
            need = max(need, P.OPENING_WHEAT_FEED_BUY - int(shed_after.get("WHEAT", 0)))
        if need > 0 and shed_room >= need:
            cost = E.sale_value("WHEAT", float(world.market_inv.get("WHEAT", E.MARKET_I0)) - need, need)
            if cash >= cost:
                buys.append(["BUY_PRODUCT", "WHEAT", int(need)])
                cash -= cost
                shed_room -= need

    # ---- 2. crew (hour 0-2: hands spawn next turn and last until the day ends) ----------------
    if hour <= 2 and (not last or P.HIRE_ON_LAST_DAY):     # the last day still has harvests to sell
        target = workload_hands(world, lay)
        have = len(world.units) - 1
        hired = world.hires_today
        todo = max(0, target - have - (world.hires_today - have if hour > 0 else 0))
        if hour == 0:
            todo = min(todo, P.HIRES_AT_HOUR0)
        for _ in range(todo):
            cost = E.hire_cost(hired)
            if cash - cost < 0:
                break
            buys.append(["HIRE"])
            cash -= cost
            hired += 1

    # ---- 3. land ---------------------------------------------------------------------------------
    quad = PL.land_wanted(world)
    if quad is not None:
        price = E.LAND_PRICES[len(world.unlocked) - 1]
        if cash - price >= reserve + P.LAND_CASH_BUFFER:
            buys.append(["BUY_LAND"])
            cash -= price

    # ---- 4. animals (need a structure now or planned in today's layout) -------------------------
    if day <= P.LAST_ANIMAL_BUY_DAY:
        target = PL.herd_target(world, day)
        for a in ("COW", "SHEEP", "GOOSE"):
            kind = E.ANIMALS[a]["structure"]
            waiting_same_kind = sum(int(world.shed.get(b, 0)) + _carried(world, b)
                                    for b, bd in E.ANIMALS.items() if bd["structure"] == kind)
            slots = len(world.empty_structures(kind)) + sum(1 for k in lay.build.values() if k == kind) \
                - waiting_same_kind
            want = min(target[a] - herd[a], slots, shed_room)
            n = 0
            while n < want and afford(E.ANIMALS[a]["cost"]):
                cash -= E.ANIMALS[a]["cost"]
                n += 1
            if n > 0:
                buys.append(["BUY_ANIMAL", a, n])
                shed_room -= n

    # ---- 5. seeds for today's empty tiles --------------------------------------------------------
    for crop in sorted(lay.seeds_wanted, key=lambda c: E.CROPS[c]["seed"]):
        want = lay.seeds_wanted[crop] - int(world.seeds.get(crop, 0))
        n = 0
        while n < want and afford(E.CROPS[crop]["seed"]):
            cash -= E.CROPS[crop]["seed"]
            n += 1
        if n > 0:
            buys.append(["BUY_SEED", crop, n])

    # at most 10 orders: the most valuable sells first (cash and shed room), then the buys; a sell
    # squeezed out waits one turn, a buy squeezed out is retried next turn by the same rule
    queue = queue + buys
    if len(queue) > E.MAX_ORDERS:
        n_sell = max(min(len(sells), 3), E.MAX_ORDERS - len(buys))
        queue = ([o for _, o in sells][:n_sell] + buys)[:E.MAX_ORDERS]
    telemetry["orders"] = telemetry.get("orders", 0) + len(queue)
    return queue
