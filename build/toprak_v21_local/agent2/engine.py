"""L0 — engine facts and exact formulas (kaggle-environments 1.32.7, `kaggriculture.py`).

The constants are transcribed from the engine; when the engine module is importable (it is, live —
v1's canary logged `CANARY_ENGINE_IMPORT=OK`) its own `_apply_unit_action` is used by the guard to
simulate our unit actions exactly. Nothing here is a policy choice; policy lives in `params.py`.
"""
from __future__ import annotations

import math

try:  # the real engine: used only for exact simulation in guard.py
    from kaggle_environments.envs.kaggriculture import kaggriculture as ENGINE
except Exception:  # pragma: no cover - guard degrades to rule checks without it
    ENGINE = None

BOARD = 10
TURNS_PER_DAY = 24
EPISODE_STEPS = 720
LAST_DAY = 29
SHED_CAPACITY = 100
MAX_ORDERS = 10

CROPS = {
    "WHEAT":      {"seed": 10, "first_yield_day": 2, "max_yield_day": 4, "interval": 0, "max_yield": 6, "ongoing": False},
    "CARROT":     {"seed": 20, "first_yield_day": 2, "max_yield_day": 3, "interval": 0, "max_yield": 4, "ongoing": False},
    "TOMATO":     {"seed": 50, "first_yield_day": 8, "max_yield_day": 8, "interval": 1, "max_yield": 4, "ongoing": True},
    "STRAWBERRY": {"seed": 100, "first_yield_day": 10, "max_yield_day": 10, "interval": 2, "max_yield": 4, "ongoing": True},
    "MELON":      {"seed": 80, "first_yield_day": 10, "max_yield_day": 12, "interval": 0, "max_yield": 6, "ongoing": False},
}

ANIMALS = {
    "GOOSE": {"cost": 300, "structure": "COOP", "first_yield_day": 4, "interval": 1, "max_held": 4, "product": "EGG"},
    "COW":   {"cost": 400, "structure": "PASTURE", "first_yield_day": 8, "interval": 2, "max_held": 6, "product": "MILK"},
    "SHEEP": {"cost": 500, "structure": "PASTURE", "first_yield_day": 6, "interval": 3, "max_held": 6, "product": "WOOL"},
}

PRODUCTS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]

MARKET_I0 = 10000
PRICE_FLOOR = 1
HINGE_GAIN = 8.0
MARKET_PARAMS = {
    "WHEAT":      {"base": 25, "T": 400, "below_func": "sqrt", "below_target": 0.80, "above_func": "log", "above_target": 0.20},
    "CARROT":     {"base": 35, "T": 450, "below_func": "hinge", "below_target": 1.00, "above_func": "sqrt", "above_target": 0.70},
    "TOMATO":     {"base": 60, "T": 200, "below_func": "hinge", "below_target": 0.40, "above_func": "sqrt", "above_target": 0.60},
    "STRAWBERRY": {"base": 120, "T": 100, "below_func": "sqrt", "below_target": 0.70, "above_func": "linear", "above_target": 1.60},
    "MELON":      {"base": 250, "T": 300, "below_func": "log", "below_target": 0.20, "above_func": "sq", "above_target": 3.60},
    "EGG":        {"base": 50, "T": 332, "below_func": "hinge", "below_target": 0.40, "above_func": "log", "above_target": 0.20},
    "MILK":       {"base": 160, "T": 122, "below_func": "sqrt", "below_target": 0.60, "above_func": "linear", "above_target": 1.60},
    "WOOL":       {"base": 200, "T": 105, "below_func": "log", "below_target": 0.20, "above_func": "sq", "above_target": 3.20},
    "FERTILIZER": {"base": 100, "T": 200, "below_func": "linear", "below_target": 0.40, "above_func": "linear", "above_target": 0.40},
}

LAND_ORDER = ["NE", "SW", "SE"]
LAND_PRICES = [1000, 2000, 4000]
SHED_ACCESS = [(4, 4), (5, 4), (4, 5), (5, 5)]
FARMER_SPAWN = (4, 4)
MOVES = {"NORTH": (0, -1), "SOUTH": (0, 1), "EAST": (1, 0), "WEST": (-1, 0)}

SHOPS = {
    "BAKERY": ["EGG", "WHEAT"], "PIZZA_SHOP": ["MILK", "TOMATO", "WHEAT"],
    "BRUNCH_SPOT": ["EGG", "WHEAT", "STRAWBERRY"], "YARN_STORE": ["WOOL"],
    "ICE_CREAM_SHOP": ["STRAWBERRY", "MILK", "WHEAT"], "PET_CAFE": ["CARROT"],
    "SMOOTHIE_SHOP": ["STRAWBERRY", "MILK"], "FARMERS_MARKET": ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY"],
}


def _shape(func: str, x: float, T: float) -> float:
    x = max(0.0, x)
    if func == "linear":
        return x
    if func == "sq":
        return x * x
    if func == "sqrt":
        return math.sqrt(x)
    if func == "log":
        return math.log(1.0 + x)
    if func == "log10":
        return math.log10(1.0 + x)
    if func == "hinge":
        u = x / T
        return u + HINGE_GAIN * max(0.0, u - 1.0) ** 2
    return x


def price(item: str, inventory: float) -> int:
    """The engine's `market_price` (floored at $1)."""
    p = MARKET_PARAMS[item]
    base, T = p["base"], p["T"]
    if inventory < MARKET_I0:
        amp = p["below_target"] * base / _shape(p["below_func"], T, T)
        value = base + amp * _shape(p["below_func"], MARKET_I0 - inventory, T)
    else:
        amp = p["above_target"] * base / _shape(p["above_func"], T, T)
        value = base - amp * _shape(p["above_func"], inventory - MARKET_I0, T)
    return max(PRICE_FLOOR, int(round(value)))


def sale_value(item: str, inventory: float, units: int) -> float:
    """Revenue of selling `units` one by one into `inventory` (no rival in the same slot)."""
    total = 0.0
    inv = inventory
    for _ in range(units):
        p = price(item, inv)
        total += p
        if p > 1:
            inv += 1
    return total


def fib(n: int) -> int:
    a, b = 1, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def hire_cost(hired_today: int) -> int:
    return fib(hired_today)


def quadrant(x: int, y: int) -> str:
    return ("N" if y < BOARD // 2 else "S") + ("W" if x < BOARD // 2 else "E")


def is_shed_access(pos) -> bool:
    return (int(pos[0]), int(pos[1])) in SHED_ACCESS


def manhattan(a, b) -> int:
    return abs(int(a[0]) - int(b[0])) + abs(int(a[1]) - int(b[1]))


def nearest_shed(pos):
    return min(SHED_ACCESS, key=lambda t: (manhattan(pos, t), SHED_ACCESS.index(t)))


def step_toward(pos, target):
    """One Manhattan step (x first, then y); None when already there."""
    x, y = int(pos[0]), int(pos[1])
    tx, ty = int(target[0]), int(target[1])
    if x < tx:
        return ["EAST"]
    if x > tx:
        return ["WEST"]
    if y < ty:
        return ["SOUTH"]
    if y > ty:
        return ["NORTH"]
    return None


def crop_age(tile: dict, day: int) -> int:
    return day - int(tile.get("planted_day", day))


def in_yield_window(tile: dict, day: int) -> bool:
    """One-time crops: a watering on `day` adds yield (engine WATER branch)."""
    cd = CROPS[tile["crop"]]
    if cd["ongoing"]:
        return False
    age = crop_age(tile, day)
    return (cd["max_yield_day"] + 1) // 2 <= age <= cd["max_yield_day"] and \
        int(tile.get("yield_units", 0)) < cd["max_yield"]


def ongoing_produces_tonight(tile: dict, day: int) -> bool:
    """Ongoing crops: whether the refresh at the end of `day` schedules a production."""
    cd = CROPS[tile["crop"]]
    if not cd["ongoing"]:
        return False
    since = (day + 1) - int(tile["planted_day"]) - cd["first_yield_day"]
    if since < 0 or since % cd["interval"] != 0:
        return False
    return since // cd["interval"] + 1 <= cd["max_yield"]


def ongoing_productions_left(tile: dict, day: int) -> int:
    cd = CROPS[tile["crop"]]
    done = 0
    first = int(tile["planted_day"]) + cd["first_yield_day"]
    for d in range(first, day + 1, cd["interval"]):
        done += 1
    return max(0, cd["max_yield"] - done)
