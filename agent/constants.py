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

# Crop watering weights (W2b): ongoing crops need watering every other day (consecutive_unwatered < 2)
CROP_WATERING_WEIGHTS: dict[str, float] = {
    "WHEAT": 1.0,
    "CARROT": 1.0,
    "TOMATO": 0.5,
    "STRAWBERRY": 0.5,
    "MELON": 1.0,
}

# W2b: same-day water-flow cap -- a unit may be assigned to plant only while the
# unwatered backlog (existing + planned this turn) stays within this multiple of
# the crew size. 1.5 was chosen empirically (docs/plans/priority-2-strawberry-
# portfolio.md W2b) as the tightest cap that still let seed 3's S15-stress arm
# clear the backlog same-day; not independently swept above/below this value.
WATER_FLOW_CAP_PER_UNIT = 1.5

# W1 (feed-reserve): shed WHEAT is treated as "critically low" -- and HIRE spend
# at hour 0 is throttled to leave room for the hour-1 wheat top-up -- once it
# drops below this many days of the current herd's consumption (1 WHEAT/animal/
# day). Chosen to match _FEED_DAYS_BUFFER's sibling reserve margin logic rather
# than independently measured; docs/plans/priority-2-strawberry-portfolio.md's
# W1 section records the seed-6 starvation this constant fixes.
FEED_CRITICAL_DAYS_BUFFER = 2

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

# Engine 1.32.7 (migrated 2026-08-22, see
# docs/architecture/engine-version-migration-1.32.6-to-1.32.7.md): CARROT, TOMATO and
# EGG moved to the new "hinge" scarcity curve below, and CARROT's below_target rose
# 0.20 -> 1.00 (5x). The glut (above_func) side of every product is unchanged.
HINGE_GAIN = 8.0

MARKET_PARAMS: dict[str, dict[str, int | str | float]] = {
    "WHEAT":      {"base": 25, "I0": MARKET_I0, "T": 400, "below_func": "sqrt", "below_target": 0.80, "above_func": "log", "above_target": 0.20},
    "CARROT":     {"base": 35, "I0": MARKET_I0, "T": 450, "below_func": "hinge", "below_target": 1.00, "above_func": "sqrt", "above_target": 0.70},
    "TOMATO":     {"base": 60, "I0": MARKET_I0, "T": 200, "below_func": "hinge", "below_target": 0.40, "above_func": "sqrt", "above_target": 0.60},
    "STRAWBERRY": {"base": 120, "I0": MARKET_I0, "T": 100, "below_func": "sqrt", "below_target": 0.70, "above_func": "linear", "above_target": 1.60},
    "MELON":      {"base": 250, "I0": MARKET_I0, "T": 300, "below_func": "log", "below_target": 0.20, "above_func": "sq", "above_target": 3.60},
    "EGG":        {"base": 50, "I0": MARKET_I0, "T": 332, "below_func": "hinge", "below_target": 0.40, "above_func": "log", "above_target": 0.20},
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

# Maximum number of shop instances the town will ever unlock.  Shops are drawn
# with replacement, so this caps total count, not variety.
# -- kaggriculture.py MAX_SHOP_INSTANCES (added in 1.32.6; TOWN_CENTER_DEMAND_SCHEDULE
#    was removed in the same version -- the town centre now drains a flat 1).
MAX_SHOP_INSTANCES: int = 8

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
TOWN_CENTER_SELL_INTERVAL = 24

# ==========================================================================
# Project policy thresholds -- NOT engine mirrors
#
# Everything above this line is transcribed from the engine and is verified
# against it by `tests/test_constants.py`. Everything below is a decision this
# project made, so it cannot be checked against engine source; it is verified
# instead by asserting the shipped value together with the evidence recorded
# here (CLAUDE.md rule 7).
#
# They live here rather than in `portfolio.py` or `routing.py` because both
# modules need them and CLAUDE.md rule 4 wants one source of truth. Before
# Phase 4's housekeeping pass they were duplicated in both, which meant a
# change to Layer A's copy would leave `routing.default_intent`'s copy silently
# behind.
# ==========================================================================

# Section 2.5: unsold inventory scores zero, so both players face a forced
# liquidation and whoever sells second sells into a crash. From this day the
# premium floors drop to `LIQUIDATION_PRICE_FLOOR` so sell sizing takes
# everything it can, ahead of the opponent's dump.
#
# P4-4 swept 25 (shipped) vs 22 vs 27 (docs/plans/priority-4/sell-timing.md) and briefly
# shipped 22 on a measurement that has since been corrected -- kept here, not silently
# reverted, per this project's own "flag rather than overwrite" precedent (CLAUDE.md
# rule 9's track record).
#
# **First measurement (2026-08-19, reverted the same day): 22 was reported a decisive
# GO** -- mirror mean $50,620 (+786 vs the $49,834 baseline), health 0/0 -- via a
# `docs/research/sim_priority4_liquidation_day.py` draft that overrode `intent.sell_floor`
# with `dataclasses.replace` inside a wrapper. **That number does not reproduce.**
# `agent/portfolio.py` caches `_LIQUIDATION_DAY = constants.LIQUIDATION_DAY` at *module
# import time*; a `dataclasses.replace`-based override of the deciding player's own
# `sell_floor` matches turn-by-turn for that player, but in **mirror** self-play the
# opponent runs the identical policy and small residual differences compound over the
# following week -- traced directly (seed 1, opponent's money diverges starting day 23,
# after both players' own money and sell-floor schedules matched exactly through day 22).
#
# **Corrected measurement, verified to reproduce the true 25-baseline to the dollar
# per seed** (`portfolio._LIQUIDATION_DAY` monkeypatched directly, no override
# reconstruction -- this makes `_sell_floor` behave exactly as if the constant had
# shipped that value, because it changes the one thing the function actually reads),
# 8 seeds, mirror decisive:
#
#   25 (baseline): mean $49,834, sd $3,311, worst $43,898, health 0/0
#   22 (was shipped): mean $49,979 (+145), sd $3,489, worst $43,769, health 0/0
#   27 (untested alt): mean $49,945 (+111), sd $3,316, worst $43,990, health 0/0
#   all three, pass: mean $68,221 (identical -- no opponent to race, expected)
#
# **None of this clears the noise floor.** +$145 and +$111 against an 8-seed sd of
# ~$3,300-3,500 (roughly 23-30x the effect size) are not distinguishable from zero at
# this sample size, and 22's own worst seed ($43,769) is *below* the shipped baseline's
# ($43,898) -- W2g's distribution clause would not have passed this on a careful read
# even before the bug was found. **Reverted to 25.** Re-test only with a larger seed
# count or a materially different mechanism; do not re-ship 22 or 27 on this evidence.
LIQUIDATION_DAY = 25
LIQUIDATION_PRICE_FLOOR = 1

# Section 6.5: hand off from the opening to the section 1.6 steady-state portfolio.
STEADY_STATE_DAY = 15

# Per-item price floors below which a unit is not worth selling *yet*; Layer B
# sizes each sell against these via `market.max_units_above_price`. WHEAT and
# EGG are absent on purpose -- their glut curves are near-flat
# (`above_func: log`), so there is nothing to protect by holding them back.
# FERTILIZER is here because section 1.6a's revenue table flattens hard past
# ~300 units.
#
# Reviewed 2026-08-11: the MELON floor is **live, not decorative**. Over four
# mirror self-play seasons it capped the sell below shed holdings on 201 turns
# (tightest: 14 units below what was held). It reads inert against
# `starter`/`random` only because those opponents grow no melon. Do not delete
# it as dead code -- binding depends on the *shared* market filling, not on how
# much we hold.
SELL_PRICE_FLOORS: dict[str, int] = {
    "MELON": 120,
    "WOOL": 100,
    "FERTILIZER": 40,
    "MILK": 80,
}

# Quadrants wanted during the opening, including the one the farm starts with.
#
# 2, not the 3 that section 6.5's opening prose describes, and this is a
# measured choice rather than a transcription -- if you came here asking why the
# code contradicts the design doc, this is the answer. The old day-pinned
# placeholder *intended* 3 (day-0 land, then a second around day 10) but only
# ever *achieved* 2, because the day-10 attempt met $165 against a $2,000 price
# and was never retried. Phase 3.5's retry finally makes the 3rd quadrant
# reachable -- and measuring it shows reaching it is a **loss**. Same effect
# section 2.4a measured at full scale (buying all four loses ~$5,000): the crew
# cannot work the tiles it already has, so more land is more watering
# obligation with no more hands.
#
# Measured configurations (CLAUDE.md rule 7 -- both are required because this
# value ships), 8 seeds each, mean final money for target 2 vs target 3:
#
#   default_intent (Phase 3)   vs pass    23,388 -> 15,868   (-7,520)
#                              vs mirror  21,067 -> 10,862   (-10,205, health gate DIRTY)
#   P2 x M2 (Phase 4 draft)    vs pass    35,552 -> 34,652   (-900)
#                              vs mirror  27,071 -> 26,209   (-862)
#
# The direction is the same under both, so 2 is safe to ship -- but note the
# magnitude is ~10x larger under the intent that actually ships, and target 3 vs
# a mirror opponent breaks the health gate outright. An earlier draft of this
# comment cited only the P2 x M2 figures, which understated the case by an order
# of magnitude; that is precisely the single-configuration trap rule 7 exists to
# prevent. Confirmed still respected in Phase 4's review: 20/20 acceptance
# episodes finish with exactly 2 unlocked quadrants.
#
# Keeping 2 is not a no-op: the old code reached 2 only because day 0 happens to
# be affordable ($3,000 starting money against a $1,000 first quadrant). A
# standing target reaches it on whatever day funds allow instead.
#
# Revisit once crew throughput improves -- land pays for itself only when there
# is capacity to work it. Note the tradeoff: a target of 3 loses the money above
# but also loses *fewer animals* (0.75/episode against 2.38).
#
# `= 1` measured 2026-08-19 (docs/plans/priority-3/opening-sequence.md P3-1) --
# decisive NO-GO, not merely a smaller loss: `animals_lost_unfed = 22` across
# 8 seeds in BOTH arms (every seed lost 2-5 animals), mirror money -$2,833 with
# sd more than tripling (3,311 -> 11,238) and worst seed dropping $18,136, `pass`
# money -$6,660. `docs/research/sim_priority3_land_utilization.py` had already
# shown peak tile usage pinned at 37 (not 50) regardless of seed or arm, which
# reads as "12 of those 37 tiles are load-bearing, not idle margin" once `= 1`
# caps real capacity to 25 and animals with nowhere to stand start starving --
# not as "37 < 50 means land can safely shrink". The axis is now swept in both
# directions: 1 loses decisively, 3 loses, 2 (here) is the confirmed optimum of
# the three values ever measured. Do not re-sweep without a Layer B change to
# crew throughput first (the actual binding constraint, per the same doc).
LAND_TARGET_QUADRANTS = 2

# Day the second quadrant is requested, WHEN this portfolio's own opening seed bill
# needs the deferral -- `portfolio._land_target` gates on `_opening_seed_bill(...) +
# LAND_PRICES[0] > STARTING_MONEY`, not on this day number alone. See that
# function's docstring for why a blanket "defer for every portfolio" rule was
# tried first, measured, and rejected.
#
# Added 2026-08-18 (docs/plans/priority-2-cash-crater-recovery.md W2d) to fix an
# opening cash crater discovered while re-testing a strawberry portfolio: a
# 15-tile strawberry position's seed bill ($2,860) plus day-0 land ($1,000)
# exceeds the $3,000 starting bank by $860, and because every Layer A target is
# a standing, retried quantity (see LAND_TARGET_QUADRANTS's own comment above --
# "a standing target reaches it on whatever day funds allow instead"), the
# shortfall does not resolve: it re-asks every turn and consumes revenue the
# instant it arrives, pinning cash near $0 for days. Traced on one seed: day 9
# opens at literal $0 all day, 0 hands get hired, the crew collapses to the
# farmer alone, and 13 plants die of thirst by day 14.
#
# **The blanket version was measured and rejected the same day it shipped.** A
# first implementation deferred land for *every* portfolio while `day <
# LAND_DEFER_DAY`, regardless of need. 8-seed, both-arm verification against the
# shipped 3-crop baseline (which was never cash-constrained -- $1,640 seed bill +
# $1,000 land = $2,640, $360 of slack against the $3,000 bank) found it introduced
# NEW losses on a portfolio it had no reason to touch: `animals_lost_unfed`
# 0 -> 3 (mirror, 8 seeds) / 0 -> 12 (pass, 8 seeds), against a hard,
# non-negotiable gate. The need-based gate replaced it same-day, correctly
# reproducing the pre-W2d baseline (0/0, both arms) while still deferring for a
# genuinely cash-short portfolio.
#
# 7 matches the top band's observed first-land day (competitor-strategy-
# analysis.md). CLAUDE.md rule 7 -- configuration: a 3-seed probe (seeds 3/6/8,
# the ones that failed the W1/W2 8-seed verification) found deferring to day 7
# recovers mirror money $25,222 -> $47,319 (+$22,097) on an S15-strawberry
# portfolio with the health gate going fully clean (plants_lost 13 -> 0,
# animals_lost 3 -> 0), while costing the `pass` arm -$9,261 -- reported, not
# hidden, per rule 7's sign-disagreement corollary. Confirmed at 8 seeds under
# the need-based gate (docs/research/sim_priority2_w2d_land_deferral.py, D2):
# mirror plost 13->0, alost 5->3 (not yet 0 -- open, see the plan's W2d update),
# pass alost 8->1. **The `alost` figures above are not yet fully clean and the
# plan's G-4' gate is not yet closed** -- do not read this constant's presence
# as proof the strawberry line is safe; see the plan for the current status.
LAND_DEFER_DAY = 7

# Section 1.6, corrected 2026-08-11: cows replace geese as the core revenue engine.
# `docs/research/simulation-results-cow-portfolio.md`.
#
# "Milk floors at 76 units" (the original reason geese were chosen) is a *standing
# oversupply* threshold, not a season cap -- milk's season absorption (~520 units,
# three shops plus the town centre) drains 7.4x faster than melon's, so the floor is
# never approached at any herd size the shipped feed gate lets an agent reach.
#
# Measured configuration (CLAUDE.md rule 7): `portfolio.decide` as the base Layer A
# with only the animal allocation varied, driving shipped `routing.py`, 8 seeds,
# `townCenterSellInterval: 24` (the live value, see `TOWN_CENTER_SELL_INTERVAL` above
# for the package default this is NOT -- every prior simulation used 12 by omission).
# Mean final money, geese-centric baseline (20 geese, 0 cows) vs this value (0 geese,
# 16 cows):
#
#   vs pass                    38,103 -> 60,247   (+22,144, 8/8 seeds)
#   vs mirror (DECISIVE)       26,413 -> 48,172   (+21,759, 8/8 seeds, separated --
#                              per-seed sd $6,522, comfortably outside noise)
#   vs a ladder cow archetype  27,239 -> 48,172   (+20,933, 8/8 seeds)
#
# Mirror is the arm that matters: it is the scenario that should collapse milk through
# its 76-unit floor if the premium were a free-rider effect, and it does not -- milk
# finishes 194 units *below* `I0` even with both players running cows. Break-even
# against eggs needs an opponent fielding ~26 cows, against a ladder maximum ever
# observed of 11 and a herd the shipped feed gate cannot exceed anyway.
#
# **This value only wins paired with `geese_target = 0` in portfolio.py, not alongside
# a nonzero one.** `_animal_orders` buys species in a fixed order and
# `feedable_herd_growth` approves roughly one animal per species per eligible turn, so a
# nonzero goose target consumes the gate's allowance first and crowds cows out --
# measured as -$372 (inside noise, 4/8 seeds) for "20 geese + 5 cows" against this
# value's +$21,759. Adding cows without zeroing geese silently reproduces the null, not
# the win.
COW_TARGET = 16

# Layer B throughput limit (section 6.1): how many hands can fetch animals from the shed.
# Tested via simulation against mirror opps: 2 fetchers drops placement backlog from 29%
# to 21% of turns and improves mirror score by ~$750 compared to 1 fetcher.
ANIMAL_FETCHERS = 2
