"""L4 — crew dispatcher: every task carries a dollar value, units take the best value net of travel.

Every unit (farmer = index 0, hired hands after it) gets at most one task per turn. The global
greedy match takes the (unit, task) pair with the highest `value - VALUE_STEP x travel` first, so a
task on the tile a unit already stands on costs nothing to reach (FEED/CARE/COLLECT/HARVEST on one
animal are done in one visit). A task that needs an item the unit does not carry (FEED needs WHEAT,
FERTILIZE needs FERTILIZER, PLACE needs the animal) is served in two legs: shed PICKUP, then the tile.

Values follow the engine's refresh rules (`_daily_refresh_plants` / `_daily_refresh_animals`):
  * a plant dies after two unwatered days, an animal escapes after two unfed days (V_SURVIVE / V_ESCAPE);
  * a watering inside a one-time crop's yield window adds 1 unit (2 if fertilized);
  * an ongoing crop's production is doubled only when it is fertilized AND watered that day;
  * an animal fed and cared for on a day adds one unit to its next fed production (the care bonus);
  * fertilizer appears on every animal every day and is lost if not collected that day.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import engine as E
from . import params as P

CARRY_DELIVER = 6            # a unit carrying this many sellable units goes to drop them


@dataclass
class Task:
    kind: str
    xy: tuple
    value: float
    op: list
    need: str | None = None          # item that must be in the unit's inventory
    seed: str | None = None          # crop whose seed a PLANT consumes

    @property
    def key(self) -> tuple:
        return (self.kind, self.xy)


@dataclass
class CrewMemory:
    jobs: dict = field(default_factory=dict)     # unit index -> task key
    zone_key: tuple = ()                         # (day, unit count) the sectors were cut for
    zone_of: dict = field(default_factory=dict)  # (x, y) -> unit index


def _angular(xy) -> float:
    c = (E.BOARD - 1) / 2
    return math.atan2(xy[1] - c, xy[0] - c)


def _split_even(tiles: list, weights: dict, n: int) -> list:
    """Tiles (already in walking order) cut into n consecutive runs of equal total weight."""
    zones = [[] for _ in range(n)]
    total = sum(weights[xy] for xy in tiles) or 1.0
    acc = 0.0
    for xy in tiles:
        zones[min(n - 1, int(acc / total * n))].append(xy)
        acc += weights[xy]
    return zones


def _cut_zones(world, n_units: int) -> list:
    """Owned tiles cut into one zone per unit: herders walk the animal block, field hands a sector.

    Hands spawn on the shed tiles at the board centre. The animals sit in a block around the shed
    and each needs FEED, CARE, COLLECT and HARVEST in one visit, so a few herders walk that block
    tile by tile (with the wheat they picked up at spawn); the others each own an angular sector of
    the fields, a strip they walk out along and back. Mixing the two in one sector sent units back
    and forth between a far strawberry bed and the animals.
    """
    animals, fields, weights = [], [], {}
    for x, y in world.all_xy():
        t = world.tiles[y][x]
        if t == "LOCKED":
            continue
        xy = (x, y)
        if isinstance(t, dict) and "animal" in t:
            animals.append(xy)
            weights[xy] = P.ZONE_W_ANIMAL
            continue
        fields.append(xy)
        weights[xy] = P.ZONE_W_PLANT if isinstance(t, dict) and t.get("kind") == "PLANT" else P.ZONE_W_OTHER
    order = lambda xy: (_angular(xy), abs(xy[0] - 4.5) + abs(xy[1] - 4.5))  # noqa: E731
    animals.sort(key=order)
    fields.sort(key=order)
    if n_units < 2 or not P.HERDER_ZONES:
        return _split_even(sorted(animals + fields, key=order), weights, n_units)
    herders = round(len(animals) * P.HERD_TURNS_PER_ANIMAL / P.TURNS_PER_UNIT)
    herders = max(1 if animals else 0, min(n_units - 1, herders))
    return _split_even(animals, weights, herders) + _split_even(fields, weights, n_units - herders)


def _assign_zones(world, memory: CrewMemory):
    """Cut sectors once per (day, unit count) and give each unit the sector nearest to it."""
    n = len(world.units)
    key = (world.day, n)
    if memory.zone_key == key:
        return
    zones = [z for z in _cut_zones(world, n)]
    pairs = sorted((min(E.manhattan(world.units[u], xy) for xy in z) if z else 99, u, i)
                   for u in range(n) for i, z in enumerate(zones))
    unit_zone, used = {}, set()
    for _, u, i in pairs:
        if u in unit_zone or i in used:
            continue
        unit_zone[u] = i
        used.add(i)
    memory.zone_of = {xy: u for u, i in unit_zone.items() for xy in zones[i]}
    memory.zone_key = key


def _price(world, item: str) -> float:
    p = world.prices.get(item)
    return float(p) if p else float(E.MARKET_PARAMS[item]["base"])


def _plant_tasks(world, xy, t, tasks):
    day, hour, step = world.day, world.hour, world.step
    last_day = day >= E.LAST_DAY
    crop = t["crop"]
    cd = E.CROPS[crop]
    age = E.crop_age(t, day)
    yu = int(t.get("yield_units", 0))
    fert = int(t.get("fertilized_until_day", -1)) >= day
    bonus = 2 if fert else 1
    price = _price(world, crop)
    finished = cd["ongoing"] and E.ongoing_productions_left(t, day) == 0 and not E.ongoing_produces_tonight(t, day)

    if not t.get("watered_today") and not last_day:
        value = 0.0
        if int(t.get("consecutive_unwatered", 0)) >= 1 and not finished:
            value += P.V_SURVIVE
        if E.in_yield_window(t, day):
            value += price * min(bonus, cd["max_yield"] - yu)
        elif cd["ongoing"] and fert and E.ongoing_produces_tonight(t, day):
            value += price                                    # the fertilizer's second unit needs water
        if value > 0:
            tasks.append(Task("WATER", xy, value, ["WATER"]))

    if cd["ongoing"]:
        if yu > 0:
            value = P.ANIMAL_HARVEST_PER_UNIT * yu
            if last_day or finished:                          # it turns to WEED tonight with its yield
                value += yu * price
            elif P.STRAWBERRY_OVERFLOW_HARVEST and E.ongoing_produces_tonight(t, day):  # cap would swallow tonight's units
                value += price * max(0, yu + 2 - cd["max_yield"])
            tasks.append(Task("HARVEST", xy, value, ["HARVEST"]))
        if E.ongoing_produces_tonight(t, day) and not fert and not last_day:
            covered = 2 if E.ongoing_productions_left(t, day) >= 2 else 1
            value = price * covered - _price(world, "FERTILIZER")
            if value > 0:
                tasks.append(Task("FERTILIZE", xy, value, ["FERTILIZE"], need="FERTILIZER"))
        return

    if age < cd["first_yield_day"] or yu <= 0:
        return
    target = P.HARVEST_AGE.get(crop, cd["max_yield_day"])
    dies_tonight = age >= cd["max_yield_day"] or step >= int(t.get("max_lifespan_step", 10 ** 9)) - 2
    grown = yu >= cd["max_yield"] or t.get("watered_today") or not E.in_yield_window(t, day)
    late = hour >= P.HARVEST_DEADLINE_HOUR
    race = P.MELON_RACE and crop == "MELON" and yu >= P.MELON_RACE_MIN_UNITS    # sold first beats one more unit
    if age > target or (age == target and (grown or late or race)) or dies_tonight or (last_day and hour >= 12):
        value = P.V_TILE_TURNOVER
        if crop == "MELON":
            value += (P.MELON_RACE_SHARE if P.MELON_RACE else P.MELON_HARVEST_SHARE) * yu * price
        if dies_tonight or last_day:
            value += yu * price
        tasks.append(Task("HARVEST", xy, value, ["HARVEST"]))


def _animal_tasks(world, xy, t, tasks):
    last_day = world.day >= E.LAST_DAY
    a = t["animal"]
    ad = E.ANIMALS[a]
    care_value = _price(world, ad["product"]) * P.CARE_SHARE
    if not t.get("fed_today") and not last_day:
        value = care_value * (2 if t.get("cared_today") else 1)
        if int(t.get("consecutive_unfed", 0)) >= 1:
            value += P.V_ESCAPE
        tasks.append(Task("FEED", xy, value, ["FEED"], need="WHEAT"))
    if not t.get("cared_today") and not last_day:
        tasks.append(Task("CARE", xy, care_value * (2 if t.get("fed_today") else 1), ["CARE"]))
    if t.get("fertilizer_available"):
        tasks.append(Task("COLLECT", xy, _price(world, "FERTILIZER"), ["COLLECT_FERTILIZER"]))
    yu = int(t.get("yield_units", 0))
    if yu > 0:
        value = P.ANIMAL_HARVEST_PER_UNIT * yu
        if yu >= ad["max_held"] - 1 or last_day:
            value += yu * _price(world, ad["product"])
        tasks.append(Task("HARVEST", xy, value, ["HARVEST"]))


def _tile_tasks(world, lay) -> list:
    tasks = []
    animals_waiting = {a: int(world.shed.get(a, 0)) + sum(int(inv.get(a, 0)) for inv in world.inventories)
                       for a in E.ANIMALS}
    for x, y in world.all_xy():
        t = world.tiles[y][x]
        xy = (x, y)
        if t == "LOCKED":
            continue
        if t is None:
            if xy in lay.build:
                tasks.append(Task("BUILD", xy, P.V_BUILD, ["BUILD_" + lay.build[xy]]))
            elif xy in lay.crop:
                tasks.append(Task("PLANT", xy, P.V_PLANT, ["PLANT", lay.crop[xy]], seed=lay.crop[xy]))
            continue
        kind = t.get("kind")
        if kind == "WEED":
            tasks.append(Task("DIG", xy, P.V_DIG, ["DIG"]))
        elif kind == "PLANT":
            _plant_tasks(world, xy, t, tasks)
        elif "animal" in t:
            _animal_tasks(world, xy, t, tasks)
        elif kind in ("PASTURE", "COOP"):
            for a, ad in E.ANIMALS.items():
                if ad["structure"] == kind and animals_waiting.get(a, 0) > 0:
                    tasks.append(Task("PLACE", xy, P.V_PLACE, ["PLACE", a, 1], need=a))
                    animals_waiting[a] -= 1
                    break
    return tasks


def _goods(inv: dict) -> int:
    return sum(int(n) for k, n in inv.items() if k in E.PRODUCTS and k not in ("WHEAT", "FERTILIZER")) + \
        max(0, int(inv.get("WHEAT", 0)) - P.PICKUP_WHEAT_MAX)


def _travel(world, u: int, task: Task, stock: dict):
    """Turns before the unit can act on the task (None: infeasible for this unit now)."""
    pos = world.units[u]
    inv = world.inventories[u]
    if task.need and int(inv.get(task.need, 0)) <= 0:
        if stock.get(task.need, 0) <= 0:
            return None
        shed = E.nearest_shed(pos)
        return E.manhattan(pos, shed) + 1 + E.manhattan(shed, task.xy)
    return E.manhattan(pos, task.xy)


def _count_move(telemetry: dict, what: str):
    mv = telemetry.setdefault("move_for", {})
    mv[what] = mv.get(what, 0) + 1


def plan_units(world, lay, memory: CrewMemory, telemetry: dict) -> list:
    """One action per unit (farmer first). Market orders are decided afterwards by market.py."""
    tasks = _tile_tasks(world, lay)
    n_units = len(world.units)
    last_day = world.day >= E.LAST_DAY

    # per-unit delivery tasks: goods carried to the shed so they can be sold today
    for u in range(n_units):
        inv = world.inventories[u]
        g = _goods(inv)
        race = int(inv.get("MELON", 0)) if P.MELON_RACE else 0
        if g >= CARRY_DELIVER or race > 0 or (last_day and g > 0) or \
                (world.hour >= 20 and world.day >= P.LIQUIDATION_DAY and g > 0):
            value = P.V_DELIVER + 3 * g + race * _price(world, "MELON") * P.MELON_RACE_SHARE
            if last_day:
                value += sum(int(n) * _price(world, k) for k, n in inv.items() if k in E.PRODUCTS)
            # private to unit u: its key carries the unit index so two carriers never collide
            tasks.append(Task("DELIVER%d" % u, E.nearest_shed(world.units[u]), value, ["DROP"]))

    stock = {k: int(world.shed.get(k, 0)) for k in list(E.PRODUCTS) + list(E.ANIMALS)}
    seeds = {c: int(world.seeds.get(c, 0)) for c in E.CROPS}
    _assign_zones(world, memory)
    urgent = world.hour >= P.URGENT_HOUR

    by_key = {}
    for t in tasks:
        if t.key not in by_key or t.value > by_key[t.key].value:
            by_key[t.key] = t
    taken, plan = set(), {}

    def usable(t: Task) -> bool:
        return t.seed is None or seeds.get(t.seed, 0) > 0

    def claim(u: int, t: Task):
        plan[u] = t
        taken.add(t.key)
        if t.seed is not None:
            seeds[t.seed] -= 1

    # provisioning: a unit on a shed tile first picks up what its own zone's FEED / FERTILIZE tasks
    # need. Hands respawn there every morning, so this costs one turn; a later shed trip costs a
    # round trip that the dispatcher (rightly) rarely pays -- measured: 11 of 88 strawberry
    # productions fertilized in a seed where fertilizer sat in the shed all day.
    provision = {}
    if P.SPAWN_PROVISIONING:
        for u in range(n_units):
            if not E.is_shed_access(world.units[u]):
                continue
            for item, cap in (("WHEAT", P.PICKUP_WHEAT_MAX), ("FERTILIZER", P.PICKUP_FERT_MAX)):
                need = sum(1 for t in by_key.values() if t.need == item and memory.zone_of.get(t.xy) == u)
                n = min(cap, need - int(world.inventories[u].get(item, 0)), stock.get(item, 0))
                if n > 0:
                    provision[u] = ["PICKUP", item, int(n)]
                    stock[item] -= n
                    plan[u] = None
                    break

    # keep jobs that are still valid (no thrashing between equally good targets)
    for u in range(n_units):
        k = memory.jobs.get(u)
        if u in provision:
            continue
        if k in by_key and k not in taken and not by_key[k].kind.startswith("DELIVER"):
            t = by_key[k]
            if usable(t) and _travel(world, u, t, stock) is not None:
                claim(u, t)

    pairs = []
    for u in range(n_units):
        if u in plan:
            continue
        for t in by_key.values():
            if t.key in taken:
                continue
            if t.kind.startswith("DELIVER") and t.kind != "DELIVER%d" % u:
                continue
            d = _travel(world, u, t, stock)
            if d is None:
                continue
            score = t.value - P.VALUE_STEP * d
            owner = u if t.kind.startswith("DELIVER") else memory.zone_of.get(t.xy, u)
            if owner != u and not (urgent and t.value >= P.V_SURVIVE):
                score -= P.ZONE_PENALTY
            pairs.append((-score, u, t.key))
    pairs.sort()
    for _, u, k in pairs:
        if u in plan or k in taken:
            continue
        t = by_key[k]
        if not usable(t):
            continue
        claim(u, t)

    # pickup sizing: a carrier takes what the feed/fertilize tasks of its own sector need
    pickup_max = {"WHEAT": P.PICKUP_WHEAT_MAX, "FERTILIZER": P.PICKUP_FERT_MAX}

    def sector_need(u: int, item: str) -> int:
        n = sum(1 for t in by_key.values() if t.need == item and memory.zone_of.get(t.xy, u) == u)
        return max(1, n - int(world.inventories[u].get(item, 0)))

    actions = []
    for u in range(n_units):
        pos = world.units[u]
        inv = world.inventories[u]
        t = plan.get(u)
        memory.jobs[u] = t.key if t else None
        if u in provision:
            actions.append(provision[u])
            continue
        if t is None:
            actions.append(["PASS"])
            telemetry["idle"] = telemetry.get("idle", 0) + 1
            continue
        if t.need and int(inv.get(t.need, 0)) <= 0:
            if E.is_shed_access(pos):
                want = 1
                if t.need in pickup_max:
                    want = min(pickup_max[t.need], sector_need(u, t.need))
                want = min(want, stock.get(t.need, 0))
                stock[t.need] = stock.get(t.need, 0) - want
                actions.append(["PICKUP", t.need, int(want)])
            else:
                actions.append(E.step_toward(pos, E.nearest_shed(pos)))
                _count_move(telemetry, "pickup:" + t.need)
            continue
        if tuple(pos) == tuple(t.xy):
            actions.append(list(t.op))
        else:
            actions.append(E.step_toward(pos, t.xy))
            _count_move(telemetry, "DELIVER" if t.kind.startswith("DELIVER") else t.kind)
    return actions
