"""Engine mirrors and project thresholds.

The single source of magic numbers for the rest of `agent/` (CLAUDE.md
development rule 4). The `CROPS`/`ANIMALS`/`MARKET_PARAMS`/etc. values below
are transcribed from `kaggle_environments/envs/kaggriculture/kaggriculture.py`
(verified against `docs/architecture/agent-design.md` section 1.2, which was
itself checked against that file) -- they are not configurable per-episode
by this competition, so hardcoding them here (rather than reading them from
`env.configuration`, which only carries the *runtime* parameters below) is
correct, not a shortcut.
"""

from __future__ import annotations

# --- Crops: kaggriculture.py CROPS --------------------------------------
# seed: $ per seed. first_yield_day: earliest HARVEST that returns > 0.
# max_yield_day: one-time crops only, day the yield-bonus window closes.
# interval: ongoing crops only, days between scheduled productions.
# max_yield: one-time crops = lifetime yield_units cap; ongoing crops =
# lifetime *production count* cap, not a per-day rate (agent-design.md
# section 1.1 -- tomato/strawberry are excluded from the portfolio because
# of this). ongoing: whether the crop produces on a schedule rather than
# via watering bonuses.
CROPS: dict[str, dict[str, int | bool]] = {
    "WHEAT":      {"seed": 10, "first_yield_day": 2, "max_yield_day": 4, "interval": 0, "max_yield": 6, "ongoing": False},
    "CARROT":     {"seed": 20, "first_yield_day": 2, "max_yield_day": 3, "interval": 0, "max_yield": 4, "ongoing": False},
    "TOMATO":     {"seed": 50, "first_yield_day": 8, "max_yield_day": 8, "interval": 1, "max_yield": 4, "ongoing": True},
    "STRAWBERRY": {"seed": 100, "first_yield_day": 10, "max_yield_day": 10, "interval": 2, "max_yield": 4, "ongoing": True},
    "MELON":      {"seed": 80, "first_yield_day": 10, "max_yield_day": 12, "interval": 0, "max_yield": 6, "ongoing": False},
}

# --- Animals: kaggriculture.py ANIMALS -----------------------------------
# max_held is a concurrent-holding cap, NOT a lifetime cap -- a fed animal
# produces indefinitely for the rest of the season (agent-design.md 1.4).
ANIMALS: dict[str, dict[str, int | str]] = {
    "GOOSE": {"cost": 300, "structure": "COOP", "first_yield_day": 4, "interval": 1, "max_held": 4, "product": "EGG"},
    "COW":   {"cost": 400, "structure": "PASTURE", "first_yield_day": 8, "interval": 2, "max_held": 6, "product": "MILK"},
    "SHEEP": {"cost": 500, "structure": "PASTURE", "first_yield_day": 6, "interval": 3, "max_held": 6, "product": "WOOL"},
}

PRODUCTS: list[str] = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]

# --- Market price function: kaggriculture.py MARKET_PARAMS --------------
# price(inv) = base + sign * amp * f(|inv - I0|); sign = +1 below I0
# (scarcity), -1 above I0 (glut); amp = target * base / f(T) (derived).
MARKET_I0 = 10_000
PRICE_FLOOR = 1

MARKET_PARAMS: dict[str, dict[str, int | str | float]] = {
    "WHEAT":      {"base": 25, "I0": MARKET_I0, "T": 400, "below_func": "sqrt", "below_target": 0.80, "above_func": "log", "above_target": 0.20},
    "CARROT":     {"base": 35, "I0": MARKET_I0, "T": 450, "below_func": "log", "below_target": 0.20, "above_func": "sqrt", "above_target": 0.70},
    "TOMATO":     {"base": 60, "I0": MARKET_I0, "T": 200, "below_func": "linear", "below_target": 0.40, "above_func": "sqrt", "above_target": 0.60},
    "STRAWBERRY": {"base": 120, "I0": MARKET_I0, "T": 100, "below_func": "sqrt", "below_target": 0.70, "above_func": "linear", "above_target": 1.60},
    "MELON":      {"base": 250, "I0": MARKET_I0, "T": 300, "below_func": "log", "below_target": 0.20, "above_func": "sq", "above_target": 3.60},
    "EGG":        {"base": 50, "I0": MARKET_I0, "T": 332, "below_func": "linear", "below_target": 0.40, "above_func": "log", "above_target": 0.20},
    "MILK":       {"base": 160, "I0": MARKET_I0, "T": 122, "below_func": "sqrt", "below_target": 0.60, "above_func": "linear", "above_target": 1.60},
    "WOOL":       {"base": 200, "I0": MARKET_I0, "T": 105, "below_func": "log", "below_target": 0.20, "above_func": "sq", "above_target": 3.20},
    "FERTILIZER": {"base": 100, "I0": MARKET_I0, "T": 200, "below_func": "linear", "below_target": 0.40, "above_func": "linear", "above_target": 0.40},
}

# --- Town demand: kaggriculture.py SHOPS / TOWN_CENTER_* -----------------
SHOPS: dict[str, list[str]] = {
    "BAKERY": ["EGG", "WHEAT"],
    "PIZZA_SHOP": ["MILK", "TOMATO", "WHEAT"],
    "BRUNCH_SPOT": ["EGG", "WHEAT", "STRAWBERRY"],
    "YARN_STORE": ["WOOL"],
    "ICE_CREAM_SHOP": ["STRAWBERRY", "MILK", "WHEAT"],
    "PET_CAFE": ["CARROT"],
    "SMOOTHIE_SHOP": ["STRAWBERRY", "MILK"],
    "FARMERS_MARKET": ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY"],
}

TOWN_CENTER_PRODUCTS: list[str] = [p for p in PRODUCTS if p != "FERTILIZER"]

# (day_threshold, multiplier), highest threshold first -- kaggriculture.py
# TOWN_CENTER_DEMAND_SCHEDULE.
TOWN_CENTER_DEMAND_SCHEDULE: list[tuple[int, int]] = [(20, 4), (10, 2), (0, 1)]

# --- Land and hiring: kaggriculture.py LAND_ORDER / LAND_PRICES / _fib ---
LAND_ORDER: list[str] = ["NE", "SW", "SE"]
LAND_PRICES: list[int] = [1000, 2000, 4000]
FARM_HAND_COST_MULT = 1

# --- Runtime parameters (kaggriculture.py defaults; overridable via
# env.configuration -- prefer reading them from there when an `env` is
# available, and fall back to these only when it is not, e.g. inside a
# guard function that has no env reference).
SHED_CAPACITY = 100
MAX_MARKET_ORDERS_PER_TURN = 10
TURNS_PER_DAY = 24
BOARD_SIZE = 10
STARTING_MONEY = 3000
WEED_SPAWN_CHANCE = 0.005
TOWN_SHOP_UNLOCK_INTERVAL = 3
TOWN_SHOP_SELL_INTERVAL = 4
TOWN_CENTER_SELL_INTERVAL = 12
