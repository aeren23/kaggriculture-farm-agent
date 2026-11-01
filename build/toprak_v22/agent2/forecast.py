"""L2m — market forecast: what one more cow, sheep or goose is worth in THIS town.

The step18 thesis is that the $1 price floor, not the size of the farm, decides the game: both
farms sell into one shared market, and a town with no dairy shop floors milk within days. The
strong opponents adapt their herd to the town (measured: tetsu_new keeps 9 cows where milk is
scarce and 6 where it floors), so the herd split is decided here from the engine's own rules:

  * demand (`_town_consume`): every shop instance takes one unit of each product it lists every
    `SHOP_INTERVAL` steps (two for a one-product shop); the town centre takes one unit of every
    product but fertilizer every `CENTER_INTERVAL` steps; a new instance is drawn uniformly from
    the eight shop types every `SHOP_UNLOCK_DAYS` days until there are `MAX_SHOP_INSTANCES`;
  * supply: both farms' herds, each animal producing on the engine's schedule (the first
    production collects the care bonus of every day since placement, capped at `max_held`);
  * price: the shared inventory rolled forward day by day through the engine's exact curve.

Everything here is a pure function of the World, cached per (player, day).
"""
from __future__ import annotations

from . import engine as E
from . import params as P

_CACHE: dict = {}


def reset(player: int):
    """Forget the cached forecasts of one seat (called when its episode starts)."""
    for key in [k for k in _CACHE if k[0] == player]:
        del _CACHE[key]


# ---- demand ------------------------------------------------------------------------------------
def _shop_units_per_day(shop: str, item: str) -> float:
    products = E.SHOPS[shop]
    if item not in products:
        return 0.0
    multiplier = 2 if len(products) == 1 else 1
    return multiplier * E.TURNS_PER_DAY / P.SHOP_INTERVAL


def demand_now(shops: list, item: str) -> float:
    """Units per day the town takes today."""
    center = 0.0 if item == "FERTILIZER" else E.TURNS_PER_DAY / P.CENTER_INTERVAL
    return center + sum(_shop_units_per_day(s, item) for s in shops)


def _mean_unlock_demand(item: str) -> float:
    return sum(_shop_units_per_day(s, item) for s in E.SHOPS) / len(E.SHOPS)


def demand_on(day: int, today: int, shops: list, item: str) -> float:
    """Expected units per day on a future `day`: today's shops plus the instances still to unlock."""
    unlocks = sum(1 for d in range(today + 1, day + 1) if d % P.SHOP_UNLOCK_DAYS == 0)
    unlocks = min(unlocks, max(0, P.MAX_SHOP_INSTANCES - len(shops)))
    return demand_now(shops, item) + unlocks * _mean_unlock_demand(item)


# ---- supply ------------------------------------------------------------------------------------
def animal_output(species: str, placed_day: int, horizon: int) -> list:
    """Units one fed-and-cared animal yields at the end of each day 0..horizon (engine schedule)."""
    ad = E.ANIMALS[species]
    out = [0.0] * (horizon + 1)
    first = True
    for day in range(placed_day, horizon + 1):
        since = day + 1 - placed_day - ad["first_yield_day"]
        if since < 0 or since % ad["interval"] != 0:
            continue
        banked = (day - placed_day + 1) if first else ad["interval"]   # care bonus days since last
        out[day] = min(ad["max_held"], 1 + banked)
        first = False
    return out


def _opponent_herd(world) -> dict:
    """Species -> placed days on the opponent's board, topped up to the field's usual herd."""
    placed = {a: [] for a in E.ANIMALS}
    for row in world.opp_tiles:
        for t in row:
            if isinstance(t, dict) and "animal" in t:
                placed[t["animal"]].append(int(t.get("placed_day", world.day)))
    for a, schedule in P.FIELD_HERD.items():
        for start, n in schedule:
            while len(placed[a]) < n and start >= world.day:
                placed[a].append(start)
    return placed


def _our_herd(world) -> dict:
    placed = {a: [] for a in E.ANIMALS}
    for x, y in world.all_xy():
        t = world.tiles[y][x]
        if isinstance(t, dict) and "animal" in t:
            placed[t["animal"]].append(int(t.get("placed_day", world.day)))
    for a in E.ANIMALS:                                       # bought, waiting to be placed
        waiting = int(world.shed.get(a, 0)) + sum(int(inv.get(a, 0)) for inv in world.inventories)
        placed[a] += [world.day + 1] * waiting
    return placed


def _flow(herd_days: dict, species: str, horizon: int) -> list:
    total = [0.0] * (horizon + 1)
    for p in herd_days.get(species, []):
        for d, u in enumerate(animal_output(species, p, horizon)):
            total[d] += u
    return total


# ---- price -------------------------------------------------------------------------------------
def rollout_revenues(world, item: str, ours: list, theirs: list) -> tuple:
    """(our revenue, their revenue) when both farms sell each day's output the next day into the
    shared market; both sell through the day while the shops drain it, at the day's mid price."""
    inv = float(world.market_inv.get(item, E.MARKET_I0))
    ours_rev = theirs_rev = 0.0
    for day in range(world.day, E.LAST_DAY + 1):
        demand = demand_on(day, world.day, world.shops, item)
        q_us = ours[day - 1] if day >= 1 else 0.0
        q_op = theirs[day - 1] if day >= 1 else 0.0
        if q_us > 0 or q_op > 0:
            p = E.price(item, inv - demand / 2 + (q_us + q_op) / 2)
            ours_rev += q_us * p
            theirs_rev += q_op * p
        inv += q_us + q_op - demand
    return ours_rev, theirs_rev


def rollout_revenue(world, item: str, ours: list, theirs: list) -> float:
    """Our revenue alone (see rollout_revenues)."""
    return rollout_revenues(world, item, ours, theirs)[0]


def marginal_animal_value(world, species: str, ours: dict, theirs: dict) -> float:
    """What one more animal placed tomorrow adds to our season MARGIN over the opponent (revenue
    the opponent loses to the lower price counts for us, weighted by MARGIN_WEIGHT), net of its
    price, feed and crew."""
    horizon = E.LAST_DAY
    product = E.ANIMALS[species]["product"]
    base_flow = _flow(ours, species, horizon)
    extra = animal_output(species, world.day + 1, horizon)
    their_flow = _flow(theirs, species, horizon)
    us1, them1 = rollout_revenues(world, product, [a + b for a, b in zip(base_flow, extra)], their_flow)
    us0, them0 = rollout_revenues(world, product, base_flow, their_flow)
    # the game is won on the margin: units we add also cheapen every unit the opponent sells
    gain = (us1 - us0) - P.MARGIN_WEIGHT * (them1 - them0)
    days = max(0, E.LAST_DAY - world.day)
    wheat = float(world.prices.get("WHEAT") or E.MARKET_PARAMS["WHEAT"]["base"])
    fertilizer = float(world.prices.get("FERTILIZER") or E.MARKET_PARAMS["FERTILIZER"]["base"])
    running = days * (wheat + P.CREW_COST_PER_ANIMAL_DAY - fertilizer * P.FERTILIZER_VALUE_SHARE)
    return gain - E.ANIMALS[species]["cost"] - running


def herd_split(world, total: int) -> dict:
    """Species counts for a herd of `total`: today's herd plus the best marginal additions.

    Growing the herd past the plan when the town wants more was measured and lost (HERD_MAX 21:
    -$9.0k, 24 with a $2,000 hurdle: -$2.1k, 12 pinned seeds vs tetsu_new): cash and crew bind first.
    """
    key = (world.player, world.day, total)
    if key in _CACHE:
        return dict(_CACHE[key])
    ours = _our_herd(world)
    theirs = _opponent_herd(world)
    counts = {a: len(ours[a]) for a in E.ANIMALS}
    while sum(counts.values()) < total:
        best, best_value = None, 0.0
        for a in E.ANIMALS:
            if counts[a] >= P.SPECIES_CAP.get(a, 10 ** 6):
                continue
            v = marginal_animal_value(world, a, ours, theirs)
            if v > best_value:
                best, best_value = a, v
        if best is None:
            break
        counts[best] += 1
        ours[best].append(world.day + 1)
    if len(_CACHE) > 256:
        _CACHE.clear()
    _CACHE[key] = dict(counts)
    return counts


# ---- strawberry beds -------------------------------------------------------------------------
def bed_output(plant_day: int, horizon: int) -> list:
    """Units one fertilized strawberry bed yields at the end of each day 0..horizon (engine refresh:
    productions when next_day - planted - first_yield_day is a multiple of the interval, max_yield of
    them, two units each when fertilized and watered)."""
    cd = E.CROPS["STRAWBERRY"]
    out = [0.0] * (horizon + 1)
    for k in range(cd["max_yield"]):
        day = plant_day + cd["first_yield_day"] + k * cd["interval"] - 1
        if 0 <= day <= horizon:
            out[day] += P.STRAWBERRY_UNITS_PER_PRODUCTION
    return out


def _bed_days(tiles) -> list:
    return [int(t.get("planted_day", 0)) for row in tiles for t in row
            if isinstance(t, dict) and t.get("crop") == "STRAWBERRY"]


def _bed_flow(days: list, horizon: int) -> list:
    total = [0.0] * (horizon + 1)
    for p in days:
        for d, u in enumerate(bed_output(p, horizon)):
            total[d] += u
    return total


def strawberry_target(world) -> int:
    """Beds we want standing today: ours plus the best new beds planted today, while one more bed
    adds more to our margin over the opponent than the tile's alternative use.

    The opponent's beds are on the public board, so their production dates -- and the day their
    strawberries flood the shared market -- are known exactly; beds they have not planted yet are
    assumed up to the field's usual count within the planting window. Measured on seed 4001: the
    price fell from ~$200 to $1-15 on day 22-23 and stayed there; tetsu_new sold 162 units before
    it, we sold 39.
    """
    key = (world.player, world.day, "straw")
    if key in _CACHE:
        return _CACHE[key]
    horizon = E.LAST_DAY
    ours = _bed_days(world.tiles)
    theirs = _bed_days(world.opp_tiles)
    lo, hi = P.STRAWBERRY_WINDOW
    missing = max(0, P.FIELD_STRAWBERRY_BEDS - len(theirs))
    if missing and world.day <= hi:
        first = max(world.day, lo)
        span = list(range(first, hi + 1))
        for i in range(missing):
            theirs.append(span[min(len(span) - 1, i * len(span) // missing)])
    their_flow = _bed_flow(theirs, horizon)
    fert = float(world.prices.get("FERTILIZER") or E.MARKET_PARAMS["FERTILIZER"]["base"])
    cost = E.CROPS["STRAWBERRY"]["seed"] + 2 * fert + P.STRAWBERRY_BED_CREW_COST
    new = 0
    while len(ours) + new < P.STRAWBERRY_MAX_BEDS:
        base = _bed_flow(ours + [world.day] * new, horizon)
        more = _bed_flow(ours + [world.day] * (new + 1), horizon)
        us1, them1 = rollout_revenues(world, "STRAWBERRY", more, their_flow)
        us0, them0 = rollout_revenues(world, "STRAWBERRY", base, their_flow)
        gain = (us1 - us0) - P.MARGIN_WEIGHT * (them1 - them0) - cost
        if gain <= P.STRAWBERRY_ALT_VALUE:
            break
        new += 1
    target = len(ours) + new
    _CACHE[key] = target
    return target
