"""θ — every policy number of Agent v2 in one place (CLAUDE.md rule 4: no magic numbers inline).

Starting values come from measured profiles of strong agents (step18 §1: dmitrii's opening and
season on 158 real games; 09-21 top-band profiles), not from any agent's code. They are the
parameters the day-5 search tunes.
"""

# --- opening (day 0) ------------------------------------------------------------------------
OPENING_ANIMALS = {"COW": 2, "SHEEP": 2}   # herd first: fertilizer every day from day 1
OPENING_MELON = 10                          # one melon block, harvested at age 10 (6 units each; 12: -$4.8k margin)
OPENING_WHEAT_FEED_BUY = 6                  # wheat bought on day 0 to feed the herd on days 0-1
OPENING_HANDS = 5

# --- herd plan: target head count by day (monotone; purchases are cash-gated) -------------------
HERD_PLAN = {
    "COW":   [(0, 2), (2, 3), (3, 4), (6, 6), (7, 7), (8, 8), (9, 9)],
    "SHEEP": [(0, 2), (8, 4), (9, 5)],
    "GOOSE": [(10, 2), (11, 3)],
}
HERD_TOTAL_PLAN = [(0, 4), (2, 5), (3, 6), (6, 8), (7, 9), (8, 12), (9, 14), (10, 16), (11, 17)]
FIELD_HERD = HERD_PLAN                      # what the opponent is assumed to build (the field's usual herd)
MARKET_HERD = True                          # split HERD_TOTAL_PLAN by forecast marginal value (forecast.py)
CREW_COST_PER_ANIMAL_DAY = 25               # $ of crew an animal costs a day (FEED+CARE+COLLECT+HARVEST)
FERTILIZER_VALUE_SHARE = 0.5                # share of the fertilizer's price an animal's daily unit is worth
SHOP_INTERVAL = 4                           # engine townShopSellInterval (steps between shop consumption ticks)
SHOP_UNLOCK_DAYS = 3                        # engine townShopUnlockInterval (a new shop instance every 3 days)
CENTER_INTERVAL = 24                        # engine townCenterSellInterval, live value
MAX_SHOP_INSTANCES = 8
MARGIN_WEIGHT = 1.0                         # herd split maximises our revenue minus this x the opponent's (0: margin -$45.4k, 1.0: -$41.1k, 1.5: -$41.7k; 12 pinned seeds vs tetsu_new)
SPECIES_CAP = {}                            # optional head-count cap per species on the forecast split
LAST_ANIMAL_BUY_DAY = 16                    # an animal bought later barely repays its price

# --- land -------------------------------------------------------------------------------------
LAND_PLAN = [(6, "NE"), (11, "SW")]        # (earliest day, quadrant) — SE is not bought
LAND_CASH_BUFFER = 800                      # cash that must remain after a land purchase
LAND_LAST_DAY = 14

# --- crops ------------------------------------------------------------------------------------
HARVEST_AGE = {"WHEAT": 3, "CARROT": 3, "MELON": 10}   # wheat at 3: 3 units in a 3-day cycle with a day of
                                                      # slack (at 4 the last watering was missed: 3 units in 4 days)
STRAWBERRY_WINDOW = (4, 13)                # plant days that still get all four productions
STRAWBERRY_TARGET = 30
MARKET_STRAWBERRY = True                    # beds chosen by forecast.strawberry_target (+$3.3k margin vs tetsu_new, 8/12 seeds)
FIELD_STRAWBERRY_BEDS = 33                  # beds the opponent is assumed to plant within the window
STRAWBERRY_MAX_BEDS = 40
STRAWBERRY_UNITS_PER_PRODUCTION = 2         # fertilized and watered
STRAWBERRY_BED_CREW_COST = 150              # $ of crew a bed takes over its life (~13 visits)
STRAWBERRY_ALT_VALUE = 400                  # $ the tile earns with wheat instead over the bed's life
CARROT_FROM_DAY = 22                        # late short-cycle filler
LAST_PLANT_DAY = {"WHEAT": 27, "CARROT": 27, "MELON": 2, "STRAWBERRY": 19, "TOMATO": 21}

# measured and removed 09-23 (margin vs tetsu_new, 12 pinned seeds): fertilizing wheat/carrot at age 2
# as the top segment does -$2.1k; land on days 6/9 -$3.1k; harvest/delivery time value -$0.4k..-$3.2k;
# strawberry seeds before animals -$0.5k. Our crew cannot absorb the extra work (see top-segment analysis).
# vs cha22 (09-27): exact-DP tour planning of each zone's tiles: walking 50.6% -> 47.7% but PASS 6.8% -> 8.9%, margin -$4.4k
# (tasks, not walking, then bind; 10-17 animals lost because pick-up legs were not in the tour); two-step lookahead in the dispatcher -$0.6k..-$1.6k (walking 52%); melon delivery before kept jobs -$0.5k..-$0.7k; selling fertilizer until day 13/16 +$0.5k/-$0.1k (noise);
# cow-heavy fixed herd -$5.5k; no geese +$0.3k (noise).
# Re-tested wheat fertilizing with fertilize-before-water and a strawberry-first ration: -$5.3k again; in
# seed 4003 it lifted our wheat but tetsu_new answered with more sheep (+$20.7k wool) and won the market.
SEED_PREBUY = True                          # buy seeds for tiles that free up today (harvest/dig -> plant in one visit)
SEED_CASH_RESERVE = 160                     # strawberry seeds only from cash above this; the rest gets wheat

# --- structures -------------------------------------------------------------------------------
STRUCTURE_LOOKAHEAD_DAYS = 1                # build pastures/coops this many days ahead of the herd (3 left 6 idle pastures on the start quadrant)

# --- crew -------------------------------------------------------------------------------------
MIN_HANDS, MAX_HANDS = 5, 12
ACTIONS_PER_HAND = 10                       # useful actions a hand delivers per day (~55% of turns are walking)
LAST_DAY_HARVEST_HOUR = 0                   # on day 29 every ripe crop is harvested from this hour, to be sold by the end (12 -> 0: +$0.2k)
HARVEST_DEADLINE_HOUR = 16                  # a crop due today becomes priority 0 from this hour

# --- crew task values ($; the dispatcher maximises value - VALUE_STEP x turns of travel) --------
VALUE_STEP = 100                            # $ a turn of travel costs: distance decides, value breaks near-ties (50: zigzag, -$3.3k / 12 seeds)
V_ESCAPE = 2000                             # feed an animal that went unfed yesterday (it escapes tonight; 600 lost 7 animals / 12 seeds)
V_SURVIVE = 250                             # water a plant that went unwatered yesterday (it dies tonight; pricing it
                                            # by the plant's remaining units: -$3.9k..-$16.6k, walking 54-57%, no fewer deaths)
CARE_SHARE = 0.6                            # FEED and CARE each carry this share of the care bonus (1 unit/day)
V_TILE_TURNOVER = 40                        # harvesting a finished one-time crop frees the tile for replanting
MELON_HARVEST_SHARE = 0.25                  # without the race plan: a ripe melon's harvest is worth this share
MELON_RACE = True                           # a ripe melon is harvested at once and run to the shed (town-centre race)
MELON_RACE_SHARE = 0.5                      # ... share of its sale value riding on who sells first (1.0: -$0.9k, 0.5: +$0.6k, 12 seeds)
# melon beds in a ring 2-5 steps from the shed, with or without race share 1.0: -$1.5k..-$3.7k (09-24)
MELON_RACE_MIN_UNITS = 5                    # a ripe melon holding this many is harvested without waiting to water
V_PLANT = 80
V_DIG = 40
V_BUILD = 60
V_PLACE = 600                               # an animal waiting in the shed produces nothing and banks no care
                                            # bonus (120: day-0 sheep placed at hour 22; 600: +$1.9k margin, 10/12 seeds)
V_DELIVER = 30
ANIMAL_HARVEST_PER_UNIT = 5                 # harvesting below the holding cap only saves a later trip
PICKUP_WHEAT_MAX = 10                       # wheat one carrier takes for a feeding round
PICKUP_FERT_MAX = 6

# --- crew zones: owned tiles are cut into one angular sector per unit around the shed ------------
ZONE_W_ANIMAL = 4.0                         # workload weights: FEED+CARE+COLLECT+HARVEST on an animal ...
ZONE_W_PLANT = 1.5                          # ... a watering most days plus harvest/replant ...
ZONE_W_OTHER = 0.5                          # ... an empty tile, weed or structure
SPAWN_PROVISIONING = True                   # a unit on a shed tile picks up its zone's wheat/fertilizer first
CARRY_DELIVER = 6                           # a unit carrying this many sellable units walks them to the shed
                                            # (never mid-day: -$7.6k; dropping kept jobs at a sector recut: -$3.7k)
HERDER_ZONES = True                         # animals get their own herders; fields are cut into sectors
HERD_TURNS_PER_ANIMAL = 5                   # FEED + CARE + COLLECT + HARVEST and a step to the next animal
TURNS_PER_UNIT = 22                         # useful turns of a hand hired at hour 0
ZONE_PENALTY = 400                          # $ a task outside the unit's own sector must beat
URGENT_HOUR = 17                            # from this hour survival tasks ignore sector borders (12: -$2.0k, 8: -$1.9k;
                                            # an hourly survival ramp -$1.8k: rescuing plants costs more crew than they are worth)

# --- cash -------------------------------------------------------------------------------------
HIRE_RESERVE = 160                          # tomorrow's crew is always affordable
FEED_DAYS_RESERVE = 2                       # days of feed wheat kept in the shed / funded
WHEAT_BUY_BELOW = 0.5                       # buy feed wheat only when stock < herd x this ...
WHEAT_BUY_UPTO = 1.5                        # ... and then up to herd x this
WHEAT_SELL_ABOVE = 3.0                      # sell wheat only when stock > herd x this ...
WHEAT_SELL_DOWNTO = 2.0                     # ... and only down to herd x this (dead band: no round trips)

# --- selling ----------------------------------------------------------------------------------
STEEP = ("MILK", "WOOL", "STRAWBERRY")      # melon is a first-seller race (town centre only): sold at once
STEEP_PER_TURN = 8                          # steep goods are metered: at most this many units a turn
SHED_PANIC = 70                             # above this total (shed + carried) reserves shrink and prices are ignored
SHED_NIGHT_LIMIT = 85                       # the nightly inventory drop must fit: shed + carried under this
HIRE_ON_LAST_DAY = True                     # day 29 was worked by the farmer alone: its harvests went unsold
HIRES_AT_HOUR0 = 7                          # leave queue slots for sells at hour 0; the rest are hired at hour 1
LIQUIDATION_DAY = 28                        # from this day everything sellable goes
FERTILIZER_KEEP = 15                        # fertilizer kept for strawberry production days (keeping the
                                            # next 2 days' need instead: -$2.8k; also fertilizing wheat/carrot: -$10.3k)

# --- feature switches (kept while each is measured on/off; a loser is deleted, not left off) ---------
STRAWBERRY_OVERFLOW_HARVEST = True          # harvest an ongoing crop before tonight's production overflows its cap
CASH_AWARE_CROPS = True                     # a tile that cannot afford a strawberry seed gets wheat

# bench-only override: TOPRAK_PARAMS='{"NAME": value}' (never set on Kaggle)
import json as _json
import os as _os

if _os.environ.get("TOPRAK_PARAMS"):
    globals().update(_json.loads(_os.environ["TOPRAK_PARAMS"]))
