#!/usr/bin/env python3
"""W-4 Phase A: quantify the sell-deferral opportunity from live replays.

Phase A of `docs/plans/step6-w4-opponent-reactive-layer.md`. Reads the 83 live
replays from submission 55680246 and answers three questions:

1. **Price-improvement ceiling.** For each of our premium-product SELL orders,
   what would the price have been if we'd deferred it by 1/2/3 days (24/48/72
   turns)?  The "theoretical maximum" deferral gain is the sum of max(0, delta)
   across all sells, per episode, averaged across the dataset.

2. **Shed-capacity headroom.** At the turn of each sell order, how full is our
   shed?  If we defer the sell, the units stay in the shed longer -- are we
   structurally at risk of overflow?

3. **Drain-rate characterisation.** How fast does market inventory actually
   fall between sells?  Is it consistent with town-consumption constants, or
   is there an opponent-driven unpredictable component?

GO bar (§4.4 of the plan, tightened per user review): the mean-per-episode
theoretical maximum gain must exceed **$5,000** for Phase B to be warranted.
Below that, the expected realised value after implementation friction is not
worth the 64+144 game measurement budget, and we stop.

Uses `agent.market.price()` for price calculations (bit-for-bit engine replica,
verified by `tests/test_market.py`).  Does NOT modify any source file.

Output: `docs/research/w4_deferral_opportunity_results.txt` (human-readable
report) and `docs/research/w4_deferral_opportunity.csv` (per-sell detail).
"""
from __future__ import annotations

import csv
import glob
import json
import math
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)

from agent.market import price as market_price  # noqa: E402

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
RAW = os.path.join(REPO, "replays", "submission-55680246", "replays_raw")
OUT_CSV = os.path.join(HERE, "w4_deferral_opportunity.csv")
OUT_TXT = os.path.join(HERE, "w4_deferral_opportunity_results.txt")

OUR_NAME_FRAGMENT = "ali eren"
TURNS_PER_DAY = 24
SHED_CAPACITY = 100

# Focus on the four premium products with steep glut curves -- these are where
# sell timing matters most.  WHEAT/CARROT/EGG have near-flat above_func (log,
# sqrt) so deferral gain is structurally negligible.
PREMIUM = ("MELON", "MILK", "WOOL", "STRAWBERRY")

# Deferral windows to test (in turns)
DEFER_TURNS = [24, 48, 72]  # 1 day, 2 days, 3 days

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _inv_at(steps, turn, product):
    """Market inventory for `product` at `turn` (post-action state)."""
    if turn < 0 or turn >= len(steps):
        return None
    market = steps[turn][0]["observation"].get("market") or {}
    inv = market.get("inventory") or {}
    v = inv.get(product)
    return int(v) if v is not None else None


def _price_at(steps, turn, product):
    """Market price for `product` at `turn` (from the observation)."""
    if turn < 0 or turn >= len(steps):
        return None
    market = steps[turn][0]["observation"].get("market") or {}
    prices = market.get("prices") or {}
    v = prices.get(product)
    return int(v) if v is not None else None


def _shed_occupancy(obs):
    """Total units in the farm's shed (stored in private state)."""
    private = obs.get("private") or {}
    shed = private.get("shed") or {}
    total = 0
    for v in shed.values():
        try:
            total += int(v)
        except (TypeError, ValueError):
            pass
    return total


def _compute_price_at_inventory(product, inventory):
    """Price from our market model at a specific inventory level."""
    if inventory is None:
        return None
    return market_price(product, inventory)


# ---------------------------------------------------------------------------
# Main analysis
# ---------------------------------------------------------------------------

def analyse_episode(episode_id, replay):
    """Analyse one replay.  Returns (per-sell rows, episode summary)."""
    steps = replay["steps"]
    teams = replay.get("info", {}).get("TeamNames") or []
    rewards = replay.get("rewards") or []
    n_turns = len(steps)

    # Identify our seat
    hits = [i for i, n in enumerate(teams) if OUR_NAME_FRAGMENT in str(n).lower()]
    if not hits:
        return [], None
    our_seat = hits[0]
    mirror = len(hits) == 2

    # Get result
    our_money = rewards[our_seat] if our_seat < len(rewards) else 0
    opp_money = rewards[1 - our_seat] if len(rewards) == 2 and not mirror else 0
    result = "win" if our_money > opp_money else ("loss" if our_money < opp_money else "tie")

    rows = []
    episode_gain = {d: 0.0 for d in DEFER_TURNS}
    episode_gain_by_product = {p: {d: 0.0 for d in DEFER_TURNS} for p in PREMIUM}
    sell_count = 0
    shed_at_sell = []
    inventory_deltas = {p: [] for p in PREMIUM}  # per-day inventory change

    for turn in range(n_turns):
        action = steps[turn][our_seat].get("action") or {}

        for order in (action.get("market") or []):
            if not isinstance(order, list) or len(order) < 3:
                continue
            if order[0] != "SELL":
                continue
            product = str(order[1])
            if product not in PREMIUM:
                continue
            try:
                units = int(order[2])
            except (TypeError, ValueError):
                continue
            if units <= 0:
                continue

            sell_count += 1
            day = turn // TURNS_PER_DAY

            # Current state (pre-sale: use turn-1 inventory, post-sale: use turn inventory)
            # Per trace_w3_economics.py: observation at index t reflects AFTER t's action,
            # so we use t-1 for pre-sale price.
            pre_inv = _inv_at(steps, turn - 1, product) if turn > 0 else _inv_at(steps, 0, product)
            pre_price = _compute_price_at_inventory(product, pre_inv) if pre_inv is not None else _price_at(steps, turn - 1, product)
            post_inv = _inv_at(steps, turn, product)
            post_price = _price_at(steps, turn, product)

            # Shed occupancy at the sell turn
            obs = steps[turn][our_seat]["observation"]
            shed_occ = _shed_occupancy(obs)
            shed_at_sell.append(shed_occ)

            # For each deferral window, compute the price we would have gotten
            row = {
                "episode_id": episode_id,
                "turn": turn,
                "day": day,
                "product": product,
                "units": units,
                "pre_inv": pre_inv,
                "pre_price": pre_price,
                "post_price": post_price,
                "shed_occ": shed_occ,
                "result": result,
                "our_money": our_money,
                "opp_money": opp_money,
            }

            for d in DEFER_TURNS:
                deferred_turn = turn + d
                if deferred_turn >= n_turns:
                    # Can't defer past end of game -- this is a loss
                    row[f"defer_{d}_inv"] = None
                    row[f"defer_{d}_price"] = None
                    row[f"defer_{d}_gain_per_unit"] = None
                    row[f"defer_{d}_gain_total"] = None
                    continue

                # Inventory at the deferred turn (pre-action = turn-1 of deferred)
                defer_inv = _inv_at(steps, deferred_turn - 1, product)
                defer_price = _compute_price_at_inventory(product, defer_inv) if defer_inv is not None else None

                gain_per_unit = None
                gain_total = None
                if pre_price is not None and defer_price is not None:
                    gain_per_unit = defer_price - pre_price
                    gain_total = gain_per_unit * units
                    # Only count positive gains for the "theoretical max" ceiling
                    if gain_total > 0:
                        episode_gain[d] += gain_total
                        episode_gain_by_product[product][d] += gain_total

                row[f"defer_{d}_inv"] = defer_inv
                row[f"defer_{d}_price"] = defer_price
                row[f"defer_{d}_gain_per_unit"] = gain_per_unit
                row[f"defer_{d}_gain_total"] = gain_total

            rows.append(row)

    # Track per-product inventory deltas (drain rate characterisation)
    for product in PREMIUM:
        prev_inv = None
        for turn in range(n_turns):
            inv = _inv_at(steps, turn, product)
            if inv is not None and prev_inv is not None:
                inventory_deltas[product].append(inv - prev_inv)
            prev_inv = inv

    summary = {
        "episode_id": episode_id,
        "result": result,
        "our_money": our_money,
        "opp_money": opp_money,
        "mirror": mirror,
        "sell_count": sell_count,
        "shed_mean": statistics.mean(shed_at_sell) if shed_at_sell else None,
        "shed_max": max(shed_at_sell) if shed_at_sell else None,
        "shed_gt80_pct": sum(1 for s in shed_at_sell if s > 80) / len(shed_at_sell) * 100 if shed_at_sell else 0,
        "inventory_deltas": inventory_deltas,
    }
    for d in DEFER_TURNS:
        summary[f"gain_{d}"] = episode_gain[d]
        for p in PREMIUM:
            summary[f"gain_{d}_{p}"] = episode_gain_by_product[p][d]

    return rows, summary


def main():
    files = sorted(glob.glob(os.path.join(RAW, "*.json")))
    print(f"Found {len(files)} replay files in {RAW}")

    all_rows = []
    summaries = []
    t0 = time.time()

    for n, path in enumerate(files, 1):
        episode_id = os.path.basename(path).split("-")[1]
        print(f"  [{n}/{len(files)}] {episode_id} ...", end="", flush=True)
        with open(path, encoding="utf-8") as fh:
            replay = json.load(fh)
        rows, summary = analyse_episode(episode_id, replay)
        if summary is not None:
            all_rows.extend(rows)
            summaries.append(summary)
        print(f" {len(rows)} sells, gain_24={summary[f'gain_24']:.0f}" if summary else " (skipped)")

    elapsed = time.time() - t0
    print(f"\nProcessed {len(summaries)} episodes in {elapsed:.1f}s")

    # --- Write CSV ---
    if all_rows:
        keys = list(all_rows[0].keys())
        with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            w.writerows(all_rows)
        print(f"Wrote {len(all_rows)} rows to {OUT_CSV}")

    # --- Aggregate results ---
    n_eps = len(summaries)
    if n_eps == 0:
        print("No episodes found!")
        return

    # 1. Price-improvement ceiling
    report = []
    report.append("=" * 78)
    report.append("W-4 Phase A: Sell-Deferral Opportunity Analysis")
    report.append(f"Data: {n_eps} live replays from submission 55680246")
    report.append(f"Engine: 1.32.7, townCenterSellInterval = 24")
    report.append(f"GO bar: mean theoretical max gain >= $5,000 per episode")
    report.append("=" * 78)
    report.append("")

    report.append("1. PRICE-IMPROVEMENT CEILING (theoretical max, positive gains only)")
    report.append("-" * 70)
    report.append("")
    report.append(f"{'deferral':>10} | {'mean/ep':>10} | {'median/ep':>10} | {'min/ep':>10} | {'max/ep':>10} | {'total':>12}")
    report.append(f"{'-'*10}-+-{'-'*10}-+-{'-'*10}-+-{'-'*10}-+-{'-'*10}-+-{'-'*12}")

    go_decision = "UNDECIDED"
    best_mean = 0
    for d in DEFER_TURNS:
        gains = [s[f"gain_{d}"] for s in summaries]
        mean_g = statistics.mean(gains)
        med_g = statistics.median(gains)
        min_g = min(gains)
        max_g = max(gains)
        total_g = sum(gains)
        report.append(f"{d:>7} t  | ${mean_g:>9,.0f} | ${med_g:>9,.0f} | ${min_g:>9,.0f} | ${max_g:>9,.0f} | ${total_g:>11,.0f}")
        if mean_g > best_mean:
            best_mean = mean_g

    report.append("")
    report.append("  By product (best deferral window):")
    report.append(f"  {'product':>12} | {'1-day mean':>10} | {'2-day mean':>10} | {'3-day mean':>10}")
    report.append(f"  {'-'*12}-+-{'-'*10}-+-{'-'*10}-+-{'-'*10}")
    for p in PREMIUM:
        vals = []
        for d in DEFER_TURNS:
            v = statistics.mean([s[f"gain_{d}_{p}"] for s in summaries])
            vals.append(v)
        report.append(f"  {p:>12} | ${vals[0]:>9,.0f} | ${vals[1]:>9,.0f} | ${vals[2]:>9,.0f}")

    report.append("")
    report.append("  By result (wins vs losses), best deferral window:")
    for result_filter in ("win", "loss"):
        filtered = [s for s in summaries if s["result"] == result_filter]
        if not filtered:
            continue
        report.append(f"    {result_filter.upper()} ({len(filtered)} episodes):")
        for d in DEFER_TURNS:
            gains = [s[f"gain_{d}"] for s in filtered]
            report.append(f"      defer {d}t: mean ${statistics.mean(gains):,.0f}, median ${statistics.median(gains):,.0f}")

    # 2. Shed capacity
    report.append("")
    report.append("2. SHED-CAPACITY HEADROOM AT SELL POINTS")
    report.append("-" * 70)
    report.append("")

    all_shed = [s["shed_mean"] for s in summaries if s["shed_mean"] is not None]
    all_shed_max = [s["shed_max"] for s in summaries if s["shed_max"] is not None]
    all_shed_gt80 = [s["shed_gt80_pct"] for s in summaries if s["shed_gt80_pct"] is not None]

    if all_shed:
        report.append(f"  Mean shed occupancy at sell points: {statistics.mean(all_shed):.1f} / {SHED_CAPACITY}")
        report.append(f"  Max shed occupancy across all sell points: {max(all_shed_max):.0f}")
        report.append(f"  Episodes where >20% of sells happen at shed >80: {sum(1 for p in all_shed_gt80 if p > 20)}/{n_eps}")
        report.append(f"  Mean % of sells at shed >80: {statistics.mean(all_shed_gt80):.1f}%")

    report.append("")
    shed_risk = statistics.mean(all_shed_gt80) if all_shed_gt80 else 0
    if shed_risk > 20:
        report.append(f"  WARNING: SHED RISK: {shed_risk:.1f}% of deferrals would trigger at shed >80")
    else:
        report.append(f"  OK: Shed headroom appears adequate ({shed_risk:.1f}% > 80)")

    # 3. Drain rate
    report.append("")
    report.append("3. DRAIN-RATE CHARACTERISATION (market inventory delta per turn)")
    report.append("-" * 70)
    report.append("")

    for p in PREMIUM:
        all_deltas = []
        for s in summaries:
            all_deltas.extend(s["inventory_deltas"].get(p, []))
        if all_deltas:
            # Only consider turns where inventory decreased (drain)
            drains = [d for d in all_deltas if d < 0]
            increases = [d for d in all_deltas if d > 0]
            report.append(f"  {p}:")
            report.append(f"    Total observations: {len(all_deltas)}")
            report.append(f"    Turns with drain: {len(drains)} ({len(drains)/len(all_deltas)*100:.1f}%)")
            report.append(f"    Turns with increase: {len(increases)} ({len(increases)/len(all_deltas)*100:.1f}%)")
            if drains:
                report.append(f"    Mean drain (when draining): {statistics.mean(drains):.2f} units/turn")
                report.append(f"    Drain per day (24 turns): {statistics.mean(drains) * 24 * len(drains) / len(all_deltas):.1f} units/day")
            report.append("")

    # 4. GO / NO-GO decision
    report.append("")
    report.append("=" * 78)
    report.append("GO / NO-GO DECISION")
    report.append("=" * 78)
    report.append("")
    report.append(f"  Best theoretical max mean gain per episode: ${best_mean:,.0f}")
    report.append(f"  GO bar: $5,000")
    report.append("")

    if best_mean >= 5000:
        go_decision = "GO — proceed to Phase B"
        report.append(f"  >>> {go_decision}")
        report.append(f"  The theoretical ceiling of ${best_mean:,.0f}/episode exceeds the $5,000 bar.")
        report.append(f"  Phase B implementation is warranted. See the plan for parameters.")
    else:
        go_decision = "NO-GO — stop here"
        report.append(f"  >>> {go_decision}")
        report.append(f"  The theoretical ceiling of ${best_mean:,.0f}/episode is below the $5,000 bar.")
        report.append(f"  Even as an upper bound, this does not justify Phase B's engineering +")
        report.append(f"  measurement cost (64 + 144 games). The \"we are a constant\" finding")
        report.append(f"  remains, but sell-timing deferral is not the mechanism to address it.")

    report.append("")
    report.append("  NOTE: these are theoretical maxima. The realised value would be lower due to:")
    report.append("    - Shed-capacity constraints preventing some deferrals")
    report.append("    - End-of-season cutoff preventing late-game deferrals")
    report.append("    - Implementation friction (imperfect trigger thresholds)")
    report.append("    - Oracle bias: this analysis knows the future inventory trajectory;")
    report.append("      the live agent would need to predict/estimate it")

    report_text = "\n".join(report)
    print("\n" + report_text)

    with open(OUT_TXT, "w", encoding="utf-8") as fh:
        fh.write(report_text + "\n")
    print(f"\nWrote report to {OUT_TXT}")
    print(f"Wrote detail to {OUT_CSV}")


if __name__ == "__main__":
    main()
