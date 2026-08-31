#!/usr/bin/env python3
"""Fit one supply rate per contested product so local prices reproduce the live vector.

`bench_contested.py`'s uniform sweep only finds the *scale*; it cannot fit the *shape*,
and the shape is wrong in a specific, informative way: at a uniform 8 units/day WOOL
barely moves (floor 88 against a live 1) while MELON overshoots to the floor and stays
there (end 1 against a live 28). Each good has its own curve steepness and its own live
oversupply, so each needs its own rate.

Method: coordinate descent on one rate per product, scoring only that product's own price
error. The products are almost separable -- a unit of WOOL does not move the STRAWBERRY
price, since `market_price` reads one inventory slot -- so descending them one at a time
is close to exact rather than a heuristic. Coupling enters only through the agent's own
behaviour (less money from wool changes what it can buy), which is why the fitted vector
is re-scored jointly at the end and graded on the bank curve, not on prices alone.

The result is a calibration, not a tuning knob: it is accepted only if the jointly-scored
run also reproduces the live bank curve it was never fitted against.
"""
from __future__ import annotations

import argparse
import os
import statistics as st
import sys

from kaggle_environments import make

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from contested_market import (  # noqa: E402
    LIVE_BANK_CURVE,
    LIVE_FINAL_MONEY,
    LIVE_PRICE_END,
    LIVE_PRICE_MIN,
    SupplyBurst,
    SupplySchedule,
    observe_market,
    supply_shim,
)

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHIPPED = os.path.join(REPO, "agent_route", "main.py")

CONTESTED_PRODUCTS = ("STRAWBERRY", "WOOL", "MILK", "MELON")
CONTROL_PRODUCTS = ("WHEAT", "CARROT")
CURVE_DAYS = (10, 15, 20, 25)

#: Injection starts here because live and local banks agree to within $150 through day 20;
#: an earlier start would contradict a measurement we already hold.
DEFAULT_START_DAY = 18
SEASON_END_DAY = 30

#: Rates tried per product, units/day. Wide enough to bracket both the under-shoot seen on
#: WOOL and the over-shoot seen on MELON at a uniform rate.
RATE_GRID = (0.0, 1.0, 2.0, 4.0, 6.0, 9.0, 13.0, 18.0, 25.0)


def build_schedule(rates, start_day):
    """A schedule from a {product: units_per_day} mapping, skipping zero rates."""
    return SupplySchedule(
        SupplyBurst(product, start_day, SEASON_END_DAY, rate)
        for product, rate in rates.items() if rate > 0
    )


def run(seeds, rates, start_day):
    """Median bank, bank curve and market summary over `seeds` under `rates`."""
    banks, markets, curves = [], [], []
    schedule = build_schedule(rates, start_day)
    for seed in seeds:
        with supply_shim(schedule):
            env = make("kaggriculture", configuration={"seed": seed}, debug=False)
            env.run([SHIPPED, SHIPPED])
            banks.append(env.steps[-1][0]["reward"] or 0.0)
            markets.append(observe_market(env.steps))
            by_day = {}
            for turn, step in enumerate(env.steps):
                by_day[turn // 24] = step[0]["observation"]["farms"][0]["money"]
            curves.append(by_day)
    return {
        "bank": st.median(banks),
        "min": {p: st.median([m["min"][p] for m in markets])
                for p in CONTESTED_PRODUCTS + CONTROL_PRODUCTS},
        "end": {p: st.median([m["end"][p] for m in markets])
                for p in CONTESTED_PRODUCTS + CONTROL_PRODUCTS},
        "curve": {d: st.median([c[d] for c in curves]) for d in CURVE_DAYS},
    }


def product_error(summary, product):
    """Price error for one product: its floor and its closing price weigh equally."""
    return (abs(summary["min"][product] - LIVE_PRICE_MIN[product])
            + abs(summary["end"][product] - LIVE_PRICE_END[product])) / 2


def curve_error(summary):
    errs = [abs(summary["curve"][d] - LIVE_BANK_CURVE[d]) for d in CURVE_DAYS]
    errs.append(abs(summary["bank"] - LIVE_FINAL_MONEY))
    return sum(errs) / len(errs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=[7000, 7003])
    parser.add_argument("--start-day", type=int, default=DEFAULT_START_DAY)
    parser.add_argument("--passes", type=int, default=2)
    args = parser.parse_args()

    rates = {p: 0.0 for p in CONTESTED_PRODUCTS}
    print(f"seeds {args.seeds} · injection days {args.start_day}-{SEASON_END_DAY}")
    print(f"targets  min {LIVE_PRICE_MIN}\n         end {LIVE_PRICE_END}\n")

    for sweep in range(1, args.passes + 1):
        print(f"--- pass {sweep} ---")
        for product in CONTESTED_PRODUCTS:
            scored = []
            for rate in RATE_GRID:
                trial = dict(rates, **{product: rate})
                summary = run(args.seeds, trial, args.start_day)
                scored.append((product_error(summary, product), rate, summary))
            err, rate, summary = min(scored, key=lambda x: (x[0], x[1]))
            rates[product] = rate
            print(f"  {product:<11} rate {rate:>5g}/day  ->  "
                  f"min {summary['min'][product]:>4.0f} (live {LIVE_PRICE_MIN[product]})  "
                  f"end {summary['end'][product]:>4.0f} (live {LIVE_PRICE_END[product]})  "
                  f"err {err:.1f}")
        print()

    final = run(args.seeds, rates, args.start_day)
    print("=== FITTED SCHEDULE ===")
    for product in CONTESTED_PRODUCTS:
        total = rates[product] * (SEASON_END_DAY - args.start_day)
        print(f"  {product:<11} {rates[product]:>5g} units/day  ({total:>5.0f} units/season)")

    print("\n=== JOINT SCORE (the bank curve was never fitted) ===")
    print(f"{'':<8}" + "".join(f"{'d'+str(d):>10}" for d in CURVE_DAYS) + f"{'final':>11}")
    print(f"{'local':<8}" + "".join(f"{final['curve'][d]:>10,.0f}" for d in CURVE_DAYS)
          + f"{final['bank']:>11,.0f}")
    print(f"{'LIVE':<8}" + "".join(f"{LIVE_BANK_CURVE[d]:>10,}" for d in CURVE_DAYS)
          + f"{LIVE_FINAL_MONEY:>11,}")
    print(f"{'delta':<8}"
          + "".join(f"{final['curve'][d]-LIVE_BANK_CURVE[d]:>+10,.0f}" for d in CURVE_DAYS)
          + f"{final['bank']-LIVE_FINAL_MONEY:>+11,.0f}")
    print(f"\ncurve MAE ${curve_error(final):,.0f}")

    print("\ncontrol -- never injected, must still match live:")
    for product in CONTROL_PRODUCTS:
        print(f"  {product:<8} min {final['min'][product]:>4.0f} (live "
              f"{LIVE_PRICE_MIN[product]})   end {final['end'][product]:>4.0f} (live "
              f"{LIVE_PRICE_END[product]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
