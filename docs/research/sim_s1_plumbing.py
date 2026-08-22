"""S-1 substrates: the three plumbing blockers from the local-optimum analysis, each
independently togglable, as module-attribute patches (P4-4's standing rule).

`docs/analyzes/local-optimum-analysis-2026-08-20.md` s6 Step 1 identifies three mechanisms
that are **not strategy choices** but constraints making a whole region of portfolio space
unreachable. Every one of this project's ~20 NO-GOs was measured inside the region they
define.

    B  bootstrap   `_wheat_topup_order`'s `if herd == 0: return None`. The farm may not buy
                   feed until it owns an animal; `feedable_herd_growth` will not approve an
                   animal until feed exists. Grown wheat is the only bootstrap, which makes
                   `portfolio._WHEAT_TILES` load-bearing for the entire animal engine.
                   Measured at wheat=0: zero feed orders all season, herd exactly 0.0.

    C  caps        `_FEED_TOPUP_MONEY_FRACTION = 0.25` and `_FEED_TOPUP_LAST_DAY = 21`.
                   The meta line buys **967** wheat units and keeps buying to day 27; we
                   cannot buy at that scale even holding the cash. Both are relaxed
                   together because they gate the same pipeline -- separating them would be
                   the one-factor error this whole analysis is about.

    Q  queue       `MAX_MARKET_ORDERS_PER_TURN = 10`, truncated from the END of
                   `HIRE -> topup -> land -> animals -> seeds -> sells`, so the drop victim
                   is **sells**. Cannot be raised (it is an engine constant), so the only
                   available lever is to stop *generating* orders that push sells out. This
                   substrate does not change the cap; it reorders sells ahead of seeds once
                   the queue would overflow, which is a policy change, not an engine one.

**NOT SHIPPED.** These exist so the portfolio can be measured on a substrate where it is
free to move. `revert_all()` restores every one.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from agent import actions, constants, market, routing  # noqa: E402

# --------------------------------------------------------------------------
# B -- bootstrap the feed pipeline from a zero herd
# --------------------------------------------------------------------------
_ORIG_TOPUP = routing._wheat_topup_order


def _topup_bootstrapping(metrics, farm, private, market_state, intent, day):
    """`_wheat_topup_order` with the `herd == 0` early return replaced by a bootstrap size.

    Everything else -- sizing formula, money fraction, shed-room clamp, last day -- is
    read live from `routing`, so this composes with substrate C rather than freezing
    C's constants at import time.
    """
    if day > routing._FEED_TOPUP_LAST_DAY:
        return None
    shed = private["shed"]
    herd = sum(1 for row in farm["tiles"] for tile in row if routing._is_animal(tile))
    herd += sum(shed.get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
    total_target = intent.geese_target + intent.sheep_target + intent.cow_target
    if total_target <= 0:
        return None
    effective = herd if herd > 0 else 0
    want = (
        routing._FEED_DAYS_BUFFER
        * min(effective + routing._FEED_TOPUP_LOOKAHEAD, total_target)
        + routing._FEED_TOPUP_MARGIN
    )
    need = want - shed.get("WHEAT", 0)
    if need <= 0:
        return None
    unit_price = market.price("WHEAT", market_state["inventory"]["WHEAT"] - 1)
    room = constants.SHED_CAPACITY - sum(shed.values())
    budget_units = int(farm["money"] * routing._FEED_TOPUP_MONEY_FRACTION) // max(1, unit_price)
    quantity = min(need, room, budget_units)
    if quantity <= 0:
        return None
    guarded = actions.guarded_buy_shed_item(
        metrics, "BUY_PRODUCT", "WHEAT", quantity, shed, constants.SHED_CAPACITY,
        farm["money"], unit_price,
    )
    return guarded if guarded != ["PASS"] else None


# --------------------------------------------------------------------------
# C -- relax the two feed-purchase caps
# --------------------------------------------------------------------------
_ORIG_FRACTION = routing._FEED_TOPUP_MONEY_FRACTION
_ORIG_LAST_DAY = routing._FEED_TOPUP_LAST_DAY
CAPS_FRACTION = 0.60
CAPS_LAST_DAY = 27


# --------------------------------------------------------------------------
# Q -- stop seed orders from truncating sells out of the 10-slot queue
# --------------------------------------------------------------------------
_ORIG_TRUNCATE = actions.truncate_market_orders


def _truncate_sells_first(metrics, orders, max_orders):
    """Same cap, different victim.

    The shipped call drops from the end, and sells are built last, so an overflowing turn
    silently stops selling. This keeps every non-SELL order (they are the ones with
    ordering semantics the docstring in `_market_orders` documents) and fills the remaining
    slots with the highest-value sells, rather than dropping sells wholesale.
    """
    if len(orders) <= max_orders:
        return orders
    non_sell = [o for o in orders if not (o and o[0] == "SELL")]
    sells = [o for o in orders if o and o[0] == "SELL"]
    kept_non_sell = non_sell[:max_orders]
    room = max_orders - len(kept_non_sell)
    kept = kept_non_sell + sells[:room]
    for _ in range(len(orders) - len(kept)):
        metrics.record_guard_trip("MARKET_ORDER")
    return kept


# --------------------------------------------------------------------------
# apply / revert
# --------------------------------------------------------------------------

def apply(bootstrap: bool = False, caps: bool = False, queue: bool = False) -> None:
    """Install exactly the requested subset; every unrequested one is restored."""
    routing._wheat_topup_order = _topup_bootstrapping if bootstrap else _ORIG_TOPUP
    routing._FEED_TOPUP_MONEY_FRACTION = CAPS_FRACTION if caps else _ORIG_FRACTION
    routing._FEED_TOPUP_LAST_DAY = CAPS_LAST_DAY if caps else _ORIG_LAST_DAY
    # `routing` calls this as `actions.truncate_market_orders(...)`, i.e. by attribute
    # lookup on the module object, so patching the attribute is enough.
    actions.truncate_market_orders = _truncate_sells_first if queue else _ORIG_TRUNCATE


def revert_all() -> None:
    apply(False, False, False)
