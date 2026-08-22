"""S-3 substrate: a strawberry-specific daily planting reservation, NOT a global rule change.

S-2 (`docs/plans/step1-unpin-plumbing.md` s8) measured the docstring's own claimed
"proportional deficit" rule and found it regresses the shipped WHEAT/CARROT/MELON
interleaving on its own -- at 8 seeds, `straw=0` (strawberry untouched) already blows up
mirror sd $3,311 -> $7,807 and drops the worst seed below the baseline's own worst. That
proves the damage comes from reordering wheat/carrot/melon against EACH OTHER, not from
strawberry's presence. So the fix this substrate tries is narrower and targeted: leave
`_plant_crop`'s absolute-deficit competition among every other crop **completely
untouched**, and carve out a small, bounded number of planting decisions per day that go
to STRAWBERRY specifically, if and only if it still has unmet deficit and reserved seed.

Design:
  * A per-farm, per-day counter (`_STATE`, keyed by `id(private)` -- private dicts are
    stable per farm across an episode) tracks how many reserved strawberry plantings have
    already been spent today. Resets to 0 the instant `day` changes for that farm.
  * On each `_plant_crop` call: if STRAWBERRY has unmet deficit, its own seed is
    available, and today's reservation is not yet spent -- plant STRAWBERRY directly,
    spend one reservation slot, and return. **Otherwise fall through to the ORIGINAL,
    unmodified `_plant_crop`** -- so wheat/carrot/melon's relative ordering is byte-for-byte
    what ships whenever the reservation is not in play.
  * The reservation is a ceiling, not a floor: it never asks for more plantings than
    `_can_plant`/`_LAST_PLANTING_HOUR` already allow this turn (those gates run upstream,
    unchanged), and it stops the instant strawberry's deficit reaches 0. A reservation of 0
    is therefore an exact no-op, verifiable directly.

**NOT SHIPPED.** Composes with `sim_j1_topup_bootstrap.py`/`sim_s1_plumbing.py` if needed,
but this substrate alone is the object of S-3 -- Step 1 already showed the feed plumbing is
not what pins strawberry (`docs/plans/step1-unpin-plumbing.md` s3.4).

    import sim_s3_strawberry_reserve as reserve
    reserve.apply(daily_reserve=2)   /   reserve.revert()
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from agent import actions, routing  # noqa: E402

_ORIG_PLANT_CROP = routing._plant_crop
_STATE: dict[int, dict[str, int]] = {}
_DAILY_RESERVE = [0]

WATCH_CROP = "STRAWBERRY"


def _reservation_for(private: dict) -> dict[str, int]:
    key = id(private)
    slot = _STATE.get(key)
    if slot is None:
        slot = {"day": -1, "spent": 0}
        _STATE[key] = slot
    return slot


def _plant_crop_with_reserve(metrics, farm, private, position, target, tile, day, intent, plant_reserved):
    reserve = _DAILY_RESERVE[0]
    if reserve <= 0:
        return _ORIG_PLANT_CROP(
            metrics, farm, private, position, target, tile, day, intent, plant_reserved
        )

    slot = _reservation_for(private)
    if slot["day"] != day:
        slot["day"] = day
        slot["spent"] = 0

    target_count = intent.crop_targets.get(WATCH_CROP)
    if (
        target_count is not None
        and not routing.planting_cutoff_passed(WATCH_CROP, day)
        and slot["spent"] < reserve
    ):
        seeds = private["seeds"]
        remaining = seeds.get(WATCH_CROP, 0) - plant_reserved.get(WATCH_CROP, 0)
        deficit = target_count - routing._planted_tile_count(farm, WATCH_CROP)
        if remaining > 0 and deficit > 0:
            slot["spent"] += 1
            plant_reserved[WATCH_CROP] = plant_reserved.get(WATCH_CROP, 0) + 1
            return actions.guarded_plant(metrics, position, target, tile, seeds, WATCH_CROP)

    return _ORIG_PLANT_CROP(
        metrics, farm, private, position, target, tile, day, intent, plant_reserved
    )


def apply(daily_reserve: int) -> None:
    _DAILY_RESERVE[0] = daily_reserve
    _STATE.clear()
    routing._plant_crop = _plant_crop_with_reserve


def revert() -> None:
    _DAILY_RESERVE[0] = 0
    _STATE.clear()
    routing._plant_crop = _ORIG_PLANT_CROP
