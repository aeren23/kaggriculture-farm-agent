"""Phase 4 diagnostic probe: is the herd ceiling set by Layer A, or by Layer B?

**Research tooling, and a *probe*, not a candidate.** The main grid
(`sim_phase4_portfolio.py`) found that steady-state herd sits at 4.6-5.1 under
*every* pacing candidate -- asking for 20 geese, 12 geese, or committing 18 vs 26
wheat tiles all land in the same place. That says the binding constraint is not
`DayIntent`.

Hypothesis: it is `routing.py`'s wheat sell-reserve.
`feedable_herd_growth` approves a purchase only at
`_FEED_DAYS_BUFFER x (herd + 1)` shed wheat, and `_sell_orders` reserves exactly
`(herd + 1) x _FEED_DAYS_BUFFER + _PICKUP_BATCH` -- one animal of headroom. So the
herd can only ratchet upward one animal at a time, each step waiting for the shed to
refill, and everything above that reserve is sold. Layer A cannot influence it: the
wheat branch of `_sell_orders` never reads `intent`.

This probe monkeypatches that reserve **in the research process only** -- nothing under
`agent/` is modified -- to measure what a wider reserve would buy. It exists to tell
Phase 4 whether extending `DayIntent` with a feed-reserve field is worth doing, or
whether the ~5-goose ceiling is real and the section 1.6 target should move instead.

Run:
    uv run python docs/research/sim_phase4_wheat_reserve_probe.py
"""

from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent import constants, routing  # noqa: E402
import sim_phase4_portfolio as grid  # noqa: E402

SEEDS = grid.SEEDS
_ORIGINAL_SELL_ORDERS = routing._sell_orders


def _patched_sell_orders_factory(headroom_animals: int):
    """Reserve wheat for `headroom_animals` beyond the current herd, not just 1."""

    def _patched(metrics, market_state, shed, intent, day, herd_size, wants_more_animals):
        original_batch = routing._PICKUP_BATCH
        if wants_more_animals:
            # Re-express the reserve by temporarily widening the constant the real
            # function already adds, so the patch touches one number and cannot
            # accidentally change any other branch (melon/wool/fertilizer sizing).
            routing._PICKUP_BATCH = original_batch + headroom_animals * routing._FEED_DAYS_BUFFER
        try:
            return _ORIGINAL_SELL_ORDERS(
                metrics, market_state, shed, intent, day, herd_size, wants_more_animals
            )
        finally:
            routing._PICKUP_BATCH = original_batch

    return _patched


def run_arm(label: str, headroom_animals: int, pacing, melon, opponent: str) -> dict:
    if headroom_animals > 0:
        routing._sell_orders = _patched_sell_orders_factory(headroom_animals)
    else:
        routing._sell_orders = _ORIGINAL_SELL_ORDERS
    try:
        results = [grid.run_episode(pacing, melon, seed, opponent) for seed in SEEDS]
    finally:
        routing._sell_orders = _ORIGINAL_SELL_ORDERS
    return {
        "label": label,
        "money": grid._mean([r.money for r in results]),
        "sd": grid._spread([r.money for r in results]),
        "herd_ss": grid._mean([r.steady_herd for r in results]),
        "peak": grid._mean([float(r.peak_herd) for r in results]),
        "lost_early": grid._mean([float(r.animals_lost_early) for r in results]),
        "lost_late": grid._mean([float(r.animals_lost_late) for r in results]),
        "egg": grid._mean([float(r.egg_sold) for r in results]),
        "fert": grid._mean([float(r.fert_sold) for r in results]),
        "healthy": all(r.healthy for r in results),
    }


def main() -> None:
    # Hold the winning melon policy and the best pacing fixed; vary only the reserve.
    pacing = next(p for p in grid.PACINGS if p.label == "P2_gated_ramp")
    melon = next(m for m in grid.MELONS if m.label == "M2_always")

    print("=" * 96)
    print("Phase 4 probe -- does widening routing.py's wheat sell-reserve lift the herd ceiling?")
    print(f"  pacing held at {pacing.label}, melon held at {melon.label}, {len(SEEDS)} seeds")
    print("  headroom=1 is the shipped behaviour (reserve = (herd+1)*buffer + 1)")
    print("=" * 96)

    started = time.perf_counter()
    for opponent in ("pass", "mirror"):
        print(f"\n### Opponent: {opponent}")
        print(f"{'reserve headroom':<20}{'money':>9}{'sd':>8}{'herd_ss':>9}{'peak':>7}"
              f"{'lost<25':>9}{'lost>=25':>10}{'egg_u':>8}{'fert_u':>8}{'healthy':>9}")
        for headroom in (0, 1, 2, 4, 8):
            label = f"{headroom} extra animal(s)" if headroom else "shipped (1)"
            row = run_arm(label, headroom, pacing, melon, opponent)
            print(f"{label:<20}{row['money']:>9,.0f}{row['sd']:>8,.0f}{row['herd_ss']:>9.1f}"
                  f"{row['peak']:>7.1f}{row['lost_early']:>9.2f}{row['lost_late']:>10.2f}"
                  f"{row['egg']:>8.1f}{row['fert']:>8.1f}{str(row['healthy']):>9}")

    print(f"\nTotal wall-clock: {time.perf_counter() - started:.0f}s")
    print("\nNOTE: nothing under agent/ was modified. The patch is applied to the research")
    print("process only and is reverted after every arm.")


if __name__ == "__main__":
    main()
