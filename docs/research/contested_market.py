#!/usr/bin/env python3
"""Exogenous supply shim: make the local shared market as contested as the live one.

!! WITHDRAWN 2026-08-31 -- DO NOT USE FOR DECISIONS. The premise below is wrong.
==============================================================================
The gap this module was built to close was measured under a bare `python` that resolves
to kaggle-environments **1.32.4**, not the pinned live **1.32.7**. Re-measured on 1.32.7,
the shipped build against a mirror reads final **$78,594 against a live $85,345** -- the
local bench *understates* our bank by 7.9% rather than overstating it by 24% -- and the
baseline prices read STRAWBERRY **11/51**, MILK **1/1**, MELON **1/31** against live
1/52, 1/1, 1/28. The market is already contested on the correct engine; only WOOL is not
(81 against a live 1). Applying the fitted schedule on 1.32.7 makes the fit *worse*
(curve MAE 6,551 -> 11,647), which is exactly what should happen once the gap turns out
to be an artefact.

What actually differs from live on 1.32.7 is **opponent strength, not market mechanics**:
the `field_*` opponents bank $72k-$77k where live opponents bank ~$91,800, and against
them our bank reads $100k-$110k. The mirror reproduces the live *opponent* bank to within
$600 and `agent_v48` reproduces the live *price vector* almost exactly. The fix is an
opponent panel, not a supply shim.

The machinery here is sound and both of its controls passed -- an empty schedule
reproduces the unpatched engine byte-for-byte, and never-injected goods show zero drift --
so it is kept rather than deleted, in case a genuine contention question ever needs it.
The engine gate below now makes the original mistake impossible.
See `docs/analyzes/bench-invalidation-and-the-realization-gap-2026-08-31.md` section 0.

Why this exists (the withdrawn rationale, kept for the record)
--------------------------------------------------------------
`docs/analyzes/bench-invalidation-and-the-realization-gap-2026-08-31.md` measured that our
shipped build sells the *same units of the same goods* live and local -- 3,943 vs 3,969,
0.7% apart, product by product -- and banks **$85,345 live against $105,824 local**. The
entire difference is realized price: live, STRAWBERRY / WOOL / MILK / MELON all reach the
$1 floor, and in every local configuration we own they bottom out at $120 / $96 / $6 / $1.
WHEAT and CARROT -- the two goods whose curves cannot crash -- read identically in both,
which is the control that says the instrument works and the *contention* is missing.

The cause is known: a recorded opponent stream replayed into a different world
under-produces, so it under-floods the market. No opponent we own fixes that, and the
`field_*` opponents built from verbatim live replays are the worst offenders (they
overstate our bank 1.67x).

What this module does
---------------------
It adds supply to the shared market on a schedule, representing *the difference between
our local sparring partner and a real live opponent*. It deliberately does NOT touch
either player's money, shed, tiles or actions: it is a market calibration, not an
opponent, and it leaves both agents' own behaviour identical so a paired comparison stays
paired.

The single injection point is `_town_consume`, which the interpreter calls once per step
after `_process_market` and which ends by refreshing prices from inventory. Wrapping it
means supply lands exactly where the town's own consumption lands, and prices are
re-derived from the engine's own `market_price` -- this module never computes a price.

What must gate its use
----------------------
`bench_contested.py` holds the acceptance gate, and it is not a win rate: the shim is
only trusted once it **reproduces our own known live figure ($85,345) from our own shipped
build**, together with the live per-product price floors. An instrument that cannot
reproduce a known answer must not be used on an unknown one.
"""
from __future__ import annotations

import contextlib
from dataclasses import dataclass

from kaggle_environments.envs.kaggriculture import kaggriculture as kg

# --- engine version gate -------------------------------------------------------------
# This module calibrates against LIVE market prices, so it is only meaningful on the live
# engine. `bench_field.py` carries the same check; this one exists because the first
# calibration pass was run under a bare `python` that resolves to kaggle-environments
# **1.32.4**, not the pinned 1.32.7 in `.venv`. The premium products' price parameters
# happen to be identical across those versions, but 1.32.4 defaults
# `townCenterSellInterval` to 12 rather than 24 -- doubling MELON's only sink -- and
# predates the shop-unlock-with-replacement change that drives YARN_STORE, and therefore
# WOOL. A calibration fitted there does not transfer. Failing at import is the only place
# that reliably stops it, since every consumer of this module inherits the check.
if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit(
        "contested_market: engine is NOT 1.32.7 (no HINGE_GAIN). "
        "Run with .venv/Scripts/python.exe -- a bare `python` may resolve to 1.32.4."
    )

# Products the engine prices. Imported rather than re-listed so a package upgrade that
# adds a product cannot silently leave this module validating against a stale set.
PRODUCTS = tuple(kg.PRODUCTS)

TURNS_PER_DAY = 24
SEASON_DAYS = 30

#: Live medians from `docs/replay-analyze-55803849/episode_market.csv` (60 episodes of
#: submission 55803849). These are the calibration targets, not tuning knobs.
LIVE_PRICE_MIN = {"STRAWBERRY": 1, "WOOL": 1, "MILK": 1, "MELON": 1,
                  "WHEAT": 25, "CARROT": 35}
LIVE_PRICE_END = {"STRAWBERRY": 52, "WOOL": 82, "MILK": 1, "MELON": 28,
                  "WHEAT": 42, "CARROT": 56}
#: Live median final bank of the shipped build over the same 60 episodes.
LIVE_FINAL_MONEY = 85_345

#: Live median bank at the last turn of each 0-indexed day, same 60 episodes. Local and
#: live agree to within $150 through day 20 and separate only afterwards, so this curve
#: constrains *when* the shim is allowed to bite -- an injection that moves d10 or d15
#: contradicts a measurement we already have.
LIVE_BANK_CURVE = {10: 15_809, 15: 24_052, 20: 47_336, 25: 70_431}


@dataclass(frozen=True)
class SupplyBurst:
    """`units_per_day` extra units of `product` reach the market each day in a window.

    The window is inclusive of `start_day` and exclusive of `end_day`, both 0-indexed to
    match the engine's `step // turnsPerDay`. Fractional rates are permitted and are
    accumulated exactly across the day's turns, so a rate of 2.5 delivers 5 units every
    two days rather than silently truncating to 2.
    """

    product: str
    start_day: int
    end_day: int
    units_per_day: float

    def __post_init__(self) -> None:
        if self.product not in PRODUCTS:
            raise ValueError(f"unknown product {self.product!r}; engine has {PRODUCTS}")
        if not 0 <= self.start_day < self.end_day <= SEASON_DAYS:
            raise ValueError(
                f"bad window {self.start_day}..{self.end_day} for {self.product}"
            )
        if self.units_per_day < 0:
            raise ValueError(f"negative supply rate for {self.product}")

    def units_at_step(self, step: int) -> float:
        """Units this burst contributes at `step`, spread evenly across the day."""
        day = step // TURNS_PER_DAY
        if not self.start_day <= day < self.end_day:
            return 0.0
        return self.units_per_day / TURNS_PER_DAY


class SupplySchedule:
    """A set of bursts plus the fractional-unit carry that makes their totals exact."""

    def __init__(self, bursts):
        self._bursts = tuple(bursts)
        self._carry = {p: 0.0 for p in PRODUCTS}

    def reset(self) -> None:
        """Clear accumulated fractional units. Call once per episode."""
        self._carry = {p: 0.0 for p in PRODUCTS}

    def units_at_step(self, step: int):
        """Whole units to add per product at `step`, carrying the remainder forward."""
        for burst in self._bursts:
            self._carry[burst.product] += burst.units_at_step(step)
        out = {}
        for product, amount in self._carry.items():
            whole = int(amount)
            if whole:
                out[product] = whole
                self._carry[product] = amount - whole
        return out

    def season_total(self):
        """Units each product receives across a whole season, for reporting."""
        totals = {}
        for burst in self._bursts:
            days = burst.end_day - burst.start_day
            totals[burst.product] = totals.get(burst.product, 0.0) + days * burst.units_per_day
        return totals

    def describe(self) -> str:
        parts = [f"{b.product.lower()}+{b.units_per_day:g}/d d{b.start_day}-{b.end_day}"
                 for b in self._bursts]
        return ", ".join(parts) if parts else "(no injection)"


@contextlib.contextmanager
def supply_shim(schedule: SupplySchedule):
    """Install `schedule` for the duration of the block, then restore the engine.

    Restores unconditionally, including on exception, so a failed episode cannot leave a
    patched engine behind for the next measurement -- the class of silent contamination
    that `bench_rng_matched.py` was written to avoid for weed spawning.
    """
    if not isinstance(schedule, SupplySchedule):
        raise TypeError("schedule must be a SupplySchedule")

    original = kg._town_consume
    schedule.reset()

    def _town_consume_with_supply(env, state, step):
        original(env, state, step)
        market = state[0].observation.market
        additions = schedule.units_at_step(step)
        if additions:
            for product, units in additions.items():
                market["inventory"][product] += units
            # Re-derive prices with the engine's own function; this module never prices.
            kg._refresh_prices(market)

    kg._town_consume = _town_consume_with_supply
    try:
        yield schedule
    finally:
        kg._town_consume = original


def uniform_schedule(products, units_per_day, start_day=0, end_day=SEASON_DAYS):
    """One burst per product at the same rate -- the coarse knob used for sweeps."""
    return SupplySchedule(
        SupplyBurst(p, start_day, end_day, units_per_day) for p in products
    )


def observe_market(steps, seat=0):
    """Per-product min / max / end price and end inventory from a finished episode.

    Mirrors `docs/replay-analyze-*/extract_features.py` so local and live numbers are
    directly comparable; `seat` is accepted and ignored because the market is shared.
    """
    low = {p: float("inf") for p in PRODUCTS}
    high = {p: 0.0 for p in PRODUCTS}
    end_price, end_inv = {}, {}
    for step in steps:
        market = step[0]["observation"].get("market") or {}
        prices = market.get("prices") or {}
        inventory = market.get("inventory") or {}
        for product, price in prices.items():
            low[product] = min(low[product], price)
            high[product] = max(high[product], price)
            end_price[product] = price
        for product, units in inventory.items():
            end_inv[product] = units
    return {"min": low, "max": high, "end": end_price, "inventory_end": end_inv}
