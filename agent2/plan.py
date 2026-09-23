"""L2 + L3 — season plan (herd, land) and board layout (structures, crop per empty tile).

Pure functions of the World: the same state gives the same plan, so every target is
self-correcting when an earlier purchase was deferred for cash.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import engine as E
from . import forecast
from . import params as P


def _plan_value(schedule, day: int) -> int:
    value = 0
    for start, n in schedule:
        if day >= start:
            value = n
    return value


def herd_target(world, day: int) -> dict:
    """Head count per species wanted by `day`.

    Day 0 buys the fixed opening herd; after that the total follows HERD_TOTAL_PLAN and the species
    split is the forecast's best marginal value in this town (forecast.herd_split).
    """
    if not P.MARKET_HERD:
        return {a: _plan_value(P.HERD_PLAN.get(a, []), day) for a in E.ANIMALS}
    if day == 0:
        return {a: int(P.OPENING_ANIMALS.get(a, 0)) for a in E.ANIMALS}
    return forecast.herd_split(world, _plan_value(P.HERD_TOTAL_PLAN, day))


def structure_target(world, day: int) -> dict:
    """Pastures/coops wanted now: the herd plan a few days ahead, so a bought animal can be placed."""
    ahead = herd_target(world, day + P.STRUCTURE_LOOKAHEAD_DAYS)
    return {"PASTURE": ahead["COW"] + ahead["SHEEP"], "COOP": ahead["GOOSE"]}


def centrality(xy) -> tuple:
    """Distance to the shed; animals (visited 3-4 times a day) take the most central tiles."""
    return (min(E.manhattan(xy, s) for s in E.SHED_ACCESS), xy[1], xy[0])


@dataclass
class Layout:
    build: dict = field(default_factory=dict)     # (x, y) -> "PASTURE" | "COOP"
    crop: dict = field(default_factory=dict)      # (x, y) -> crop for an empty owned tile
    seeds_wanted: dict = field(default_factory=dict)


def choose_crop(day: int, counts: dict, cash: float = float("inf"),
                straw_target: int | None = None) -> str | None:
    """The crop an empty tile gets today, given how many of each are already standing/assigned.

    `cash` is what is left for seeds: a tile that cannot be given a strawberry today gets cheap
    wheat instead of standing empty (wheat is off the tile again within the strawberry window).
    """
    if day <= P.LAST_PLANT_DAY["MELON"] and counts.get("MELON", 0) < P.OPENING_MELON and day == 0:
        return "MELON"
    lo, hi = P.STRAWBERRY_WINDOW
    target = P.STRAWBERRY_TARGET if straw_target is None else straw_target
    if lo <= day <= hi and counts.get("STRAWBERRY", 0) < target             and cash >= E.CROPS["STRAWBERRY"]["seed"]:
        return "STRAWBERRY"
    if P.CARROT_FROM_DAY <= day <= P.LAST_PLANT_DAY["CARROT"]:
        return "CARROT"
    if day <= P.LAST_PLANT_DAY["WHEAT"]:
        return "WHEAT"
    return None


def layout(world) -> Layout:
    lay = Layout()
    day = world.day
    empty = sorted([(x, y) for x, y in world.all_xy() if world.tiles[y][x] is None], key=centrality)

    want = structure_target(world, day)
    have = {"PASTURE": len(world.structures("PASTURE")), "COOP": len(world.structures("COOP"))}
    queue = []
    for kind in ("PASTURE", "COOP"):
        queue += [kind] * max(0, want[kind] - have[kind])
    for xy in empty[:len(queue)]:
        lay.build[xy] = queue.pop(0)

    counts = {c: len(world.plants(c)) for c in E.CROPS}
    lo, hi = P.STRAWBERRY_WINDOW
    straw_target = forecast.strawberry_target(world) if P.MARKET_STRAWBERRY and lo <= day <= hi else None
    cash = world.money - P.SEED_CASH_RESERVE +         sum(E.CROPS[c]["seed"] * int(n) for c, n in world.seeds.items() if c in E.CROPS)
    free = [xy for xy in empty if xy not in lay.build]

    def assign(xy, crop):
        nonlocal cash
        cash -= E.CROPS[crop]["seed"]
        lay.crop[xy] = crop
        counts[crop] = counts.get(crop, 0) + 1

    # long-lived crops (strawberry) are assigned first and so take the outer tiles; the
    # short-cycle wheat/carrot that is harvested and replanted every few days stays near the shed
    for xy in reversed(free):
        if xy in lay.crop:
            continue
        crop = choose_crop(day, counts, cash if P.CASH_AWARE_CROPS else float("inf"), straw_target)
        if crop is None:
            continue
        assign(xy, crop)
    for crop in lay.crop.values():
        lay.seeds_wanted[crop] = lay.seeds_wanted.get(crop, 0) + 1
    if P.SEED_PREBUY:
        # seeds for the tiles that free up today (a ripe one-time crop, a weed to dig): with the seed
        # already in stock the unit that harvests or digs plants and waters in the same visit,
        # instead of leaving and someone walking back after the market has bought it
        for x, y in world.all_xy():
            t = world.tiles[y][x]
            if not isinstance(t, dict):
                continue
            if t.get("kind") == "PLANT":
                cd = E.CROPS[t["crop"]]
                ripe_age = min(P.HARVEST_AGE.get(t["crop"], cd["max_yield_day"]), cd["max_yield_day"])
                if cd["ongoing"] or E.crop_age(t, day) < ripe_age:
                    continue
            elif t.get("kind") != "WEED":
                continue
            crop = choose_crop(day, counts, cash if P.CASH_AWARE_CROPS else float("inf"), straw_target)
            if crop is None:
                continue
            cash -= E.CROPS[crop]["seed"]
            counts[crop] = counts.get(crop, 0) + 1
            lay.seeds_wanted[crop] = lay.seeds_wanted.get(crop, 0) + 1
    return lay


def land_wanted(world) -> str | None:
    """The next quadrant due by the plan (cash is checked by the market layer)."""
    owned = set(world.unlocked)
    for start, quad in P.LAND_PLAN:
        if quad in owned:
            continue
        if start <= world.day <= P.LAND_LAST_DAY and E.LAND_ORDER[len(owned) - 1] == quad:
            return quad
        break
    return None
