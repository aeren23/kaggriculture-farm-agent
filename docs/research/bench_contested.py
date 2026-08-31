#!/usr/bin/env python3
"""Calibrate and gate the contested-market shim against known live numbers.

The acceptance gate is deliberately not a win rate. The shim is trusted only when it
**reproduces our own live median final bank of $85,345 from our own shipped build**, while
also reproducing the live per-product price floors. That figure is already known from 60
live episodes of submission 55803849, so it is the one measurement in this project that
can grade an instrument rather than a candidate.

Two controls run alongside every sweep, because both failure modes have bitten this
project before:

* **zero-injection control** -- a shim installed with an empty schedule must reproduce the
  unpatched baseline exactly. If it does not, the machinery itself is changing the game
  and every row below is uninterpretable (this is the shape of the P-3 floor-guard
  control, which is what isolated that lever's damage to the decision rather than the code).
* **uncrashable-goods control** -- WHEAT and CARROT are never injected and must keep
  reading their baseline prices. They already match live, so any movement in them means
  the shim is leaking into goods it was not aimed at.

Usage:
    python docs/research/bench_contested.py --seeds 7000 7003 11 16
    python docs/research/bench_contested.py --rates 0 20 40 60 80 --seeds 7000 7003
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
    SupplySchedule,
    observe_market,
    supply_shim,
    uniform_schedule,
)

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHIPPED = os.path.join(REPO, "agent_route", "main.py")

#: The four goods that reach the $1 floor live and never do locally. WHEAT and CARROT are
#: excluded on purpose -- they already match live, and they are the control.
CONTESTED_PRODUCTS = ("STRAWBERRY", "WOOL", "MILK", "MELON")
CONTROL_PRODUCTS = ("WHEAT", "CARROT")

DEFAULT_SEEDS = (7000, 7003, 11, 16)
DEFAULT_RATES = (0, 1, 2, 3, 5, 8)

#: Days at which the live bank curve is known, from the same 60 episodes.
CURVE_DAYS = (10, 15, 20, 25)


def bank_curve(steps, seat=0):
    """Bank at the last turn of each 0-indexed day -- the extractor's own convention."""
    by_day = {}
    for turn, step in enumerate(steps):
        by_day[turn // 24] = step[0]["observation"]["farms"][seat]["money"]
    return by_day


def _finish(env):
    return (env.steps[-1][0]["reward"] or 0.0,
            observe_market(env.steps),
            bank_curve(env.steps))


def run_episode(seed, schedule):
    """One shipped-vs-mirror episode under `schedule`; returns bank, market, curve."""
    with supply_shim(schedule):
        env = make("kaggriculture", configuration={"seed": seed}, debug=False)
        env.run([SHIPPED, SHIPPED])
        return _finish(env)


def run_unpatched(seed):
    """Baseline with the engine untouched -- the reference for the zero-injection control."""
    env = make("kaggriculture", configuration={"seed": seed}, debug=False)
    env.run([SHIPPED, SHIPPED])
    return _finish(env)


def summarise(results):
    out = {"bank": st.median([b for b, _, _ in results])}
    for field in ("min", "end"):
        out[field] = {
            p: st.median([m[field][p] for _, m, _ in results])
            for p in CONTESTED_PRODUCTS + CONTROL_PRODUCTS
        }
    out["curve"] = {d: st.median([c[d] for _, _, c in results]) for d in CURVE_DAYS}
    return out


def curve_error(summary):
    """Mean absolute error against the live bank curve, including the final bank."""
    errs = [abs(summary["curve"][d] - LIVE_BANK_CURVE[d]) for d in CURVE_DAYS]
    errs.append(abs(summary["bank"] - LIVE_FINAL_MONEY))
    return sum(errs) / len(errs)


def price_error(summary):
    """Mean absolute error against the live price vector, floors and ends together."""
    errs = []
    for product in CONTESTED_PRODUCTS + CONTROL_PRODUCTS:
        errs.append(abs(summary["min"][product] - LIVE_PRICE_MIN[product]))
        errs.append(abs(summary["end"][product] - LIVE_PRICE_END[product]))
    return sum(errs) / len(errs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--rates", type=float, nargs="+", default=list(DEFAULT_RATES),
                        help="units/day added to each contested product, days 0-30")
    parser.add_argument("--start-day", type=int, default=18,
                        help="first day of injection; live matches local before day 20, "
                             "so an earlier start contradicts a known measurement")
    args = parser.parse_args()

    print(f"shipped build : {os.path.relpath(SHIPPED, REPO)}")
    print(f"seeds         : {args.seeds}")
    print(f"live targets  : bank ${LIVE_FINAL_MONEY:,}  "
          f"min {LIVE_PRICE_MIN}  end {LIVE_PRICE_END}\n")

    baseline = summarise([run_unpatched(s) for s in args.seeds])
    control = summarise([run_episode(s, SupplySchedule([])) for s in args.seeds])

    print("=== CONTROLS ===")
    print(f"unpatched engine        bank ${baseline['bank']:>10,.0f}")
    print(f"shim, empty schedule    bank ${control['bank']:>10,.0f}")
    if abs(control["bank"] - baseline["bank"]) > 1e-6:
        print("  !! ZERO-INJECTION CONTROL FAILED -- the machinery itself moves the game.")
        print("     Everything below is uninterpretable; fix this before reading it.")
        return 1
    print("  zero-injection control PASSES (byte-equal bank)\n")

    header = (f"{'u/day':>7}" + "".join(f"{'d'+str(d):>9}" for d in CURVE_DAYS)
              + f"{'final':>10}{'curveMAE':>10}"
              + "".join(f"{p[:5]+' m/e':>13}" for p in CONTESTED_PRODUCTS)
              + f"{'priceMAE':>10}")
    print(f"=== SWEEP  (injection starts day {args.start_day}) ===")
    print(header)
    print("-" * len(header))

    rows = []
    for rate in args.rates:
        schedule = uniform_schedule(CONTESTED_PRODUCTS, rate, start_day=args.start_day)
        summary = summarise([run_episode(s, schedule) for s in args.seeds])
        mae = price_error(summary)
        cmae = curve_error(summary)
        rows.append((rate, summary, mae, cmae))
        line = f"{rate:>7g}" + "".join(f"{summary['curve'][d]:>9,.0f}" for d in CURVE_DAYS)
        line += f"{summary['bank']:>10,.0f}{cmae:>10,.0f}"
        for product in CONTESTED_PRODUCTS:
            line += f"{summary['min'][product]:>6.0f}/{summary['end'][product]:<6.0f}"
        line += f"{mae:>10.1f}"
        print(line)

    print(f"{'LIVE':>7}" + "".join(f"{LIVE_BANK_CURVE[d]:>9,}" for d in CURVE_DAYS)
          + f"{LIVE_FINAL_MONEY:>10,}{0:>10}", end="")
    for product in CONTESTED_PRODUCTS:
        print(f"{LIVE_PRICE_MIN[product]:>6}/{LIVE_PRICE_END[product]:<6}", end="")
    print(f"{0.0:>10.1f}")

    drift = max(abs(rows[-1][1]["min"][p] - baseline["min"][p]) for p in CONTROL_PRODUCTS)
    print(f"\nuncrashable-goods control: max floor drift in {CONTROL_PRODUCTS} = {drift:.0f}")
    print("  (should be ~0: they are never injected and already match live)")

    best = min(rows, key=lambda r: r[3])
    print(f"\nclosest whole-curve match: {best[0]:g} units/day -> "
          f"final ${best[1]['bank']:,.0f} vs live ${LIVE_FINAL_MONEY:,}; "
          f"curve MAE ${best[3]:,.0f}, price MAE {best[2]:.1f}")
    print("A uniform rate is only a scale-finder. Per-product rates are what the live "
          "price vector actually needs -- run calibrate_contested.py next.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
