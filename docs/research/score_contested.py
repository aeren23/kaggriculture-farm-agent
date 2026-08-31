#!/usr/bin/env python3
"""Score a supply schedule against live, with the baseline run on the SAME seeds.

This script exists because of a specific mistake worth not repeating. The first joint
score read the shim's 2-seed median against a baseline median recorded earlier on **four**
seeds, and the mismatch produced an impossible-looking result: the bank at day 20 appeared
to *rise* under an injection that can only lower prices. Per-seed tracing showed the shim
is exactly inert before its window (delta $0 through day 17) and monotonically negative
after it, on every seed. There was no anomaly in the instrument, only in the comparison.

So: baseline and shim are always run here on the same seed list, in the same process, and
reported per seed as well as pooled. The pooled figure is a median across seeds; the live
figure is a median across 60 episodes of a mixed opponent field, so the two are compared as
distributions, never as single numbers.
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
DEFAULT_SEEDS = (7000, 7003, 11, 16, 42, 3, 101, 555)

#: The accepted calibration: `(start_day, end_day, units_per_day)`.
#:
#: Start day 18 is not fitted -- it is forced by a measurement we already hold: live and
#: local banks agree to within $150 through day 20, so an injection that bites earlier
#: would contradict it.
#:
#: The rates come from per-product coordinate descent (`calibrate_contested.py`) followed
#: by a joint intensity sweep, because the two halves of the gate pull in opposite
#: directions: prices want more supply, the bank curve wants less. This vector is where
#: they meet -- price MAE 1.8 and curve MAE $919 over 8 seeds.
#:
#: Products are separable at the pricing layer (`market_price` reads one inventory slot),
#: which is why per-product descent is close to exact rather than a heuristic, and why the
#: three corrections that produced this vector were each in an independently readable
#: direction: strawberry up, wool down, melon up.
FITTED = {
    "STRAWBERRY": (18, 30, 13.0),
    "WOOL": (18, 30, 7.8),
    "MILK": (18, 30, 10.4),
    "MELON": (18, 30, 6.5),
}

#: Two shapes were fitted and rejected, recorded so they are not re-tried:
#:
#: * **A WOOL burst that stops early.** WOOL live is a crash to $1 followed by recovery to
#:   $82, which a constant rate cannot produce -- recovery needs the supply to stop so the
#:   town drains the glut. Fitting the stop day on 4 seeds gave a clean 1/93 and then read
#:   **1/1 on 8 seeds**. That is not noise: WOOL's only shop sink is YARN_STORE, so its
#:   closing price is bimodal in the shop draw, and a median flips with the seed mix. The
#:   simple constant rate above reaches 1/77 without depending on which world it lands in.
#: * **Chasing the last $3,371 of final bank.** The accepted vector is 3.9% pessimistic at
#:   the final step while matching through day 25 to within $63. The likely cause is
#:   structural: the live median pools 60 episodes against a *mixed* field, so it averages
#:   over opponents of different strengths, while the shim applies one contention level to
#:   every seed. Matching the median exactly under uniform contention would be fitting a
#:   distribution with a constant. The residual leaves the instrument slightly pessimistic,
#:   which is the safe direction -- it will not flatter a premium-heavy portfolio.


def to_schedule(spec):
    return SupplySchedule(
        SupplyBurst(product, start, end, rate)
        for product, (start, end, rate) in spec.items() if rate > 0
    )


def one(seed, schedule):
    def go():
        env = make("kaggriculture", configuration={"seed": seed}, debug=False)
        env.run([SHIPPED, SHIPPED])
        by_day = {}
        for turn, step in enumerate(env.steps):
            by_day[turn // 24] = step[0]["observation"]["farms"][0]["money"]
        return (env.steps[-1][0]["reward"] or 0.0, by_day, observe_market(env.steps))

    if schedule is None:
        return go()
    with supply_shim(schedule):
        return go()


def pool(results):
    return {
        "bank": st.median([b for b, _, _ in results]),
        "curve": {d: st.median([c[d] for _, c, _ in results]) for d in CURVE_DAYS},
        "min": {p: st.median([m["min"][p] for _, _, m in results])
                for p in CONTESTED_PRODUCTS + CONTROL_PRODUCTS},
        "end": {p: st.median([m["end"][p] for _, _, m in results])
                for p in CONTESTED_PRODUCTS + CONTROL_PRODUCTS},
    }


def curve_mae(summary):
    errs = [abs(summary["curve"][d] - LIVE_BANK_CURVE[d]) for d in CURVE_DAYS]
    errs.append(abs(summary["bank"] - LIVE_FINAL_MONEY))
    return sum(errs) / len(errs)


def price_mae(summary, products):
    errs = []
    for product in products:
        errs.append(abs(summary["min"][product] - LIVE_PRICE_MIN[product]))
        errs.append(abs(summary["end"][product] - LIVE_PRICE_END[product]))
    return sum(errs) / len(errs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    args = parser.parse_args()

    schedule = to_schedule(FITTED)
    print("schedule:", ", ".join(f"{p} {r:g}/d d{a}-{b}"
                                for p, (a, b, r) in FITTED.items()))
    print(f"seeds: {args.seeds}\n")

    base_results, shim_results = [], []
    print(f"{'seed':>6}{'baseline':>12}{'shim':>12}{'delta':>12}")
    for seed in args.seeds:
        b = one(seed, None)
        s = one(seed, schedule)
        base_results.append(b)
        shim_results.append(s)
        print(f"{seed:>6}{b[0]:>12,.0f}{s[0]:>12,.0f}{s[0] - b[0]:>+12,.0f}")

    base, shim = pool(base_results), pool(shim_results)

    print("\n=== BANK CURVE vs LIVE (same seeds both rows) ===")
    print(f"{'':<12}" + "".join(f"{'d'+str(d):>10}" for d in CURVE_DAYS)
          + f"{'final':>11}{'MAE':>10}")
    for label, s in (("baseline", base), ("with shim", shim)):
        print(f"{label:<12}" + "".join(f"{s['curve'][d]:>10,.0f}" for d in CURVE_DAYS)
              + f"{s['bank']:>11,.0f}{curve_mae(s):>10,.0f}")
    print(f"{'LIVE':<12}" + "".join(f"{LIVE_BANK_CURVE[d]:>10,}" for d in CURVE_DAYS)
          + f"{LIVE_FINAL_MONEY:>11,}{0:>10}")

    print("\n=== PRICES vs LIVE (min / end) ===")
    print(f"{'product':<12}{'baseline':>14}{'with shim':>14}{'LIVE':>14}")
    for product in CONTESTED_PRODUCTS:
        print(f"{product:<12}"
              f"{f'{base['min'][product]:.0f}/{base['end'][product]:.0f}':>14}"
              f"{f'{shim['min'][product]:.0f}/{shim['end'][product]:.0f}':>14}"
              f"{f'{LIVE_PRICE_MIN[product]}/{LIVE_PRICE_END[product]}':>14}")
    print(f"{'-- control, never injected --':<40}")
    for product in CONTROL_PRODUCTS:
        print(f"{product:<12}"
              f"{f'{base['min'][product]:.0f}/{base['end'][product]:.0f}':>14}"
              f"{f'{shim['min'][product]:.0f}/{shim['end'][product]:.0f}':>14}"
              f"{f'{LIVE_PRICE_MIN[product]}/{LIVE_PRICE_END[product]}':>14}")

    print(f"\ncurve MAE  {curve_mae(base):>9,.0f}  ->  {curve_mae(shim):>9,.0f}")
    print(f"price MAE  {price_mae(base, CONTESTED_PRODUCTS):>9.1f}  ->  "
          f"{price_mae(shim, CONTESTED_PRODUCTS):>9.1f}   (contested goods)")
    drift = max(abs(shim["min"][p] - base["min"][p]) for p in CONTROL_PRODUCTS)
    print(f"control floor drift (must be 0): {drift:.0f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
