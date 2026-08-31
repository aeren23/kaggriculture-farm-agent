#!/usr/bin/env python3
"""The smallest opponent-aware liquidation policy, and the bench that grades it.

This is the first piece of the approved Graft: production stays with the adopted route,
untouched, and the only thing added is **which turn a SELL order is issued on**. No crew, no
tile, no route change -- market orders only, which is the RNG-safe class this project has
established.

The rule, deliberately as small as it can be:

    defer a STRAWBERRY sell when, and only when
      * day is in [FIRST_DAY, LAST_DAY]                    -- never near liquidation
      * projected price in +3 days > today x RISE_FACTOR   -- the forecast says wait
      * the shed has headroom                              -- overflow is silently discarded

The opponent's supply needs no gate of its own: it is already a term in the price
projection. Gating on it separately, as the first version did, double-counts it.

Why strawberry alone: it is the best-forecast product (78% skill at +3d from day 10,
`findings.md`) and our largest premium line at 254 units/season.

The threshold is measured, not chosen: over 4 seeds x 2 opponents on days 10-26, whenever
the forecast predicted a rise at +3d the price actually rose **93% of the time by a mean of
6.7%**. T = 1.00 already scores 93%, so the signal lives in the sign.

Why this is not a re-run of P-3, which lost $10-14k: P-3 held on a **fixed price threshold**
and could not tell "cheap because their flood is still coming" (sell now) from "cheap
because their board is spent" (hold, the town drain will lift it). Both are computable now.
The control that isolated P-3's damage -- a threshold placed below the floor, so the
machinery runs but can never fire -- is reproduced here as `hold_never`.

Honest status: this file measures whether acting on the forecast beats not acting. Nothing
about the forecast's quality implies it will.
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "docs", "research"))

#: Policy constants. Named here rather than inlined in the override text.
FIRST_DAY = 10          # before this the board carries no forecastable signal (idea 1)
LAST_DAY = 26           # unsold stock scores zero; leave room to liquidate
#: Chosen from the measured distribution, not guessed. The first version set RISE_FACTOR
#: to 1.25 when the largest 3-day predicted rise in a whole episode is 1.088, and INFLOW_MAX
#: to 6 when the opponent's median 3-day strawberry inflow is 42 -- both thresholds sat
#: outside the signal's range, so the policy could never fire. Measured over 4 seeds x 2
#: opponents, days 10-26: when the forecast predicts a rise at +3d, the price actually rose
#: **93% of the time by a mean of 6.7%**. The signal is in the SIGN, not the magnitude --
#: T = 1.00 already scores 93%.
RISE_FACTOR = 1.05      # a modest margin over "no move"; 1.00-1.08 all score alike
SHED_HEADROOM = 20      # of shedCapacity 100, kept free so nothing is discarded
HORIZON = 3             # +3d wins 93% of the time; +5d pays more (11.5%) but wins 81%


def override_text(rise_factor=RISE_FACTOR, first_day=FIRST_DAY):
    """Python appended to a copy of `agent_route/main.py` by `bench_field.build`.

    Self-contained apart from the engine import, which is safe because the agent only ever
    runs inside `kaggle_environments`. A shipped version would inline the three small
    tables instead, and that is noted rather than done here.
    """
    return f'''
# --- idea 2: opponent-aware strawberry hold (market orders only) ---
from kaggle_environments.envs.kaggriculture import kaggriculture as _kg

_HOLD_FIRST_DAY = {first_day}
_HOLD_LAST_DAY = {LAST_DAY}
_HOLD_RISE = {rise_factor}
_HOLD_SHED_HEADROOM = {SHED_HEADROOM}
_HOLD_HORIZON = {HORIZON}
_HOLD_PRODUCT = "STRAWBERRY"
_HOLD_SEASON_DAYS = 30
_HOLD_TPD = 24


def _hold_get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _hold_supply_by_day(farm, day):
    """Units of STRAWBERRY the standing board still yields, by the day they land."""
    out = {{}}
    spec = _kg.CROPS["STRAWBERRY"]
    for row in (_hold_get(farm, "tiles") or []):
        for cell in row:
            if not isinstance(cell, dict) or cell.get("kind") != "PLANT":
                continue
            if cell.get("crop") != "STRAWBERRY":
                continue
            held = int(cell.get("yield_units", 0) or 0)
            if held:
                out[day + 1] = out.get(day + 1, 0) + held
            raw_life = int(cell.get("max_lifespan_step", -1) or -1)
            life_day = _HOLD_SEASON_DAYS if raw_life < 0 else raw_life // _HOLD_TPD
            planted = cell.get("planted_day", 0) or 0
            first = planted + spec["first_yield_day"]
            step = max(1, spec["interval"])
            used = 0 if day < first else (day - first) // step + 1
            budget = max(0, spec["max_yield"] - used)
            made = 0
            d = max(first, day + 1)
            while d <= min(life_day, _HOLD_SEASON_DAYS) and made < budget:
                out[d] = out.get(d, 0) + 1
                made += 1
                d += step
    return out


def _hold_drain_per_day(town):
    per_day = 0
    ticks = _HOLD_TPD // 4
    for shop in (_hold_get(town, "unlocked_shops") or []):
        products = _kg.SHOPS.get(shop)
        if products and _HOLD_PRODUCT in products:
            per_day += (2 if len(products) == 1 else 1) * ticks
    if _HOLD_PRODUCT in _kg.TOWN_CENTER_PRODUCTS:
        per_day += 1
    return per_day


def _hold_should_defer(obs):
    """True when the forecast says wait: a large rise, and their flood already spent."""
    day = int(_hold_get(obs, "day", 0) or 0)
    if not (_HOLD_FIRST_DAY <= day <= _HOLD_LAST_DAY):
        return False
    seat = int(_hold_get(obs, "player", 0) or 0)
    farms = list(_hold_get(obs, "farms", []) or [])
    if len(farms) < 2:
        return False
    private = _hold_get(obs, "private", {{}}) or {{}}
    shed = _hold_get(private, "shed", {{}}) or {{}}
    if sum(shed.values()) >= 100 - _HOLD_SHED_HEADROOM:
        return False            # no room to hold; selling now is strictly better

    market = _hold_get(obs, "market", {{}}) or {{}}
    inventory = float((_hold_get(market, "inventory", {{}}) or {{}}).get(_HOLD_PRODUCT, 0))
    prices = _hold_get(market, "prices", {{}}) or {{}}
    today = float(prices.get(_HOLD_PRODUCT, 0) or 0)
    if today <= 0:
        return False

    ours = _hold_supply_by_day(farms[seat], day)
    theirs = _hold_supply_by_day(farms[1 - seat], day)
    window = range(day + 1, day + 1 + _HOLD_HORIZON)
    # No separate gate on their inflow: it is already a term in the projection below.
    # The first version gated on it twice and, with a threshold 7x under the observed
    # median, that standalone gate alone blocked 310 of 700 turns.

    drain = _hold_drain_per_day(_hold_get(obs, "town", {{}}) or {{}})
    projected = inventory
    for d in window:
        projected += ours.get(d, 0) + theirs.get(d, 0) - drain
    future = _kg.market_price(_HOLD_PRODUCT, int(round(projected)))
    return future > today * _HOLD_RISE


_HOLD_BASE_AGENT = kaggriculture_e283_agent


def kaggriculture_e283_agent(obs, config=None):
    action = _HOLD_BASE_AGENT(obs)   # the route entry takes obs only
    try:
        if not _hold_should_defer(obs):
            return action
        orders = action.get("market") or []
        kept = [o for o in orders
                if not (isinstance(o, list) and len(o) > 1
                        and o[0] == "SELL" and o[1] == _HOLD_PRODUCT)]
        if len(kept) != len(orders):
            action = dict(action)
            action["market"] = kept
    except Exception:
        return action           # a guard that can fail closed must fail closed
    return action


# `get_last_callable` returns the last callable by INSERTION ORDER in the module namespace,
# and rebinding an existing name does not move it. Redefining `kaggriculture_e283_agent`
# therefore leaves it at its original position, while `_HOLD_BASE_AGENT` -- a new key -- sits
# after it, so the harness would run the UNWRAPPED agent. `verify_entry_point` cannot catch
# that: it compares `__name__`, and the wrapper and its base share one. This alias is a new
# key bound last, so the wrapper is unambiguously the entry point.
_HOLD_ENTRY = kaggriculture_e283_agent
'''


#: The control, in P-3's shape: identical machinery, a rise factor no price can reach, so
#: it can never fire. If this does not reproduce the baseline, the machinery is the effect.
def control_text():
    return override_text(rise_factor=1e9, first_day=FIRST_DAY)
