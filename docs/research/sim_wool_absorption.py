"""Open Question 8, part 1: what is wool's actual season *absorption*?

Section 1.6's sheep row sizes the allocation against wool's **59 units to the $1 floor**
-- "2 sheep produce ~76 wool against 59 units of headroom, a third sells into the floor".
That is a *standing oversupply* threshold, not a season cap. The same conflation produced
the `townCenterSellInterval` error (section 6.8) and then the milk/cow error (section
1.6's superseded animal row) -- twice already. This script computes the flow quantity the
59 does not describe, by replaying the engine's own `_town_consume` arithmetic.

Two structural facts, both read from engine source rather than assumed:

  * **WOOL HAS SHOP DEMAND.** `SHOPS["YARN_STORE"] = ["WOOL"]`. Wool is therefore *not*
    town-centre-only and is *not* exposed to `townCenterSellInterval` the way melon is
    (melon appears in no shop's list). Any claim that wool patterns with melon on this
    axis is wrong at the source level.
  * **YARN_STORE is a single-product shop**, and `_town_consume` applies
    `multiplier = 2 if len(products) == 1 else 1`. Wool is consumed at **2 units per shop
    tick**, double the rate of a product sharing a shop's list.

The catch, and why wool's absorption is seed-dependent in a way milk's is not: shops
unlock **one at a time, in random order**, one every `townShopUnlockInterval` (3) days
(`_end_of_day`). YARN_STORE's unlock day is therefore a draw from {3,6,...,24}, and wool
absorbs nothing before it. This script reports the full distribution, not a point
estimate.

    uv run python docs/research/sim_wool_absorption.py
"""

from __future__ import annotations

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments.envs.kaggriculture.kaggriculture import (  # noqa: E402
    SHOPS, TOWN_CENTER_DEMAND_SCHEDULE, TOWN_CENTER_PRODUCTS,
)

TOTAL_STEPS = 720
TURNS_PER_DAY = 24
SHOP_SELL_INTERVAL = 4          # `townShopSellInterval` default, unchanged live (section 6.8)
SHOP_UNLOCK_INTERVAL = 3        # `townShopUnlockInterval` default
LIVE_CENTER_INTERVAL = 24       # section 6.8 -- the LIVE value, not the package default 12
PACKAGE_CENTER_INTERVAL = 12


def _yarn_store_unlock_day(seed: int) -> int | None:
    """Replay `_end_of_day`'s unlock draw exactly: `random.Random((seed*1_000_003) ^ day)`
    picking from the sorted remaining shops every `SHOP_UNLOCK_INTERVAL` days."""
    unlocked: list[str] = []
    for day in range(0, 31):
        next_day = day + 1
        if next_day > 0 and next_day % SHOP_UNLOCK_INTERVAL == 0:
            rng = random.Random((seed * 1_000_003) ^ day)
            remaining = [s for s in SHOPS if s not in unlocked]
            if remaining:
                choice = rng.choice(sorted(remaining))
                unlocked.append(choice)
                if choice == "YARN_STORE":
                    return next_day
    return None


def season_absorption(item: str, unlock_day: int | None, center_interval: int) -> dict[str, int]:
    """Units of `item` the town removes from market inventory across a full season.

    Mirrors `_town_consume` step for step: the shop block gated on `step %
    townShopSellInterval`, the centre block gated on `step % townCenterSellInterval` with
    the `TOWN_CENTER_DEMAND_SCHEDULE` multiplier.
    """
    shop_units = 0
    centre_units = 0
    for step in range(TOTAL_STEPS):
        day = step // TURNS_PER_DAY
        if step % SHOP_SELL_INTERVAL == 0 and unlock_day is not None and day >= unlock_day:
            for shop_name, products in SHOPS.items():
                if shop_name != "YARN_STORE":
                    continue
                if item in products:
                    shop_units += 2 if len(products) == 1 else 1
        if step % center_interval == 0 and item in TOWN_CENTER_PRODUCTS:
            centre_units += next(m for t, m in TOWN_CENTER_DEMAND_SCHEDULE if day >= t)
    return {"shop": shop_units, "centre": centre_units, "total": shop_units + centre_units}


def main() -> None:
    print("=" * 84)
    print("Wool season absorption -- engine arithmetic replayed, not assumed")
    print("CLAUDE.md rule 7: townShopSellInterval 4, townShopUnlockInterval 3,")
    print(f"townCenterSellInterval {LIVE_CENTER_INTERVAL} (LIVE, section 6.8), {TOTAL_STEPS} steps.")
    print("=" * 84)

    print("\nSource facts:")
    print(f"  SHOPS['YARN_STORE']          = {SHOPS['YARN_STORE']}   <- wool HAS shop demand")
    print(f"  single-product shop?          {len(SHOPS['YARN_STORE']) == 1}  -> multiplier 2 per tick")
    print(f"  WOOL in TOWN_CENTER_PRODUCTS? {'WOOL' in TOWN_CENTER_PRODUCTS}")
    print(f"  MELON in any shop's list?     "
          f"{any('MELON' in p for p in SHOPS.values())}   <- the melon contrast")

    unlocks = {}
    for seed in range(1, 21):
        unlocks[seed] = _yarn_store_unlock_day(seed)
    print(f"\nYARN_STORE unlock day by seed (1-20): "
          f"{sorted(d for d in unlocks.values() if d is not None)}")

    print(f"\n{'seed':<6}{'unlock day':<12}{'shop units':<12}{'centre units':<14}{'TOTAL':<8}")
    print("-" * 84)
    totals = []
    for seed in range(1, 21):
        a = season_absorption("WOOL", unlocks[seed], LIVE_CENTER_INTERVAL)
        totals.append(a["total"])
        print(f"{seed:<6}{str(unlocks[seed]):<12}{a['shop']:<12}{a['centre']:<14}{a['total']:<8}")

    print("-" * 84)
    print(f"  wool season absorption: min {min(totals)}  mean {sum(totals)/len(totals):.0f}  "
          f"max {max(totals)}   (against 59 units of *standing* headroom)")

    print("\nComparison at the same live configuration (single sink vs two sinks):")
    for item in ("WOOL", "MILK", "MELON", "EGG"):
        in_shops = [s for s, p in SHOPS.items() if item in p]
        # For non-wool items, count every shop that lists them, assuming all unlocked
        # from their expected unlock day -- a ceiling, stated as such.
        shop_units = 0
        for step in range(TOTAL_STEPS):
            day = step // TURNS_PER_DAY
            if step % SHOP_SELL_INTERVAL == 0:
                for shop_name in in_shops:
                    products = SHOPS[shop_name]
                    if day >= 12:  # rough mid-season unlock, ceiling estimate
                        shop_units += 2 if len(products) == 1 else 1
        centre = season_absorption(item, None, LIVE_CENTER_INTERVAL)["centre"]
        print(f"  {item:<7} shops={len(in_shops)}  shop~{shop_units:<6} centre={centre:<5} "
              f"total~{shop_units + centre}")


if __name__ == "__main__":
    main()
