#!/usr/bin/env python3
"""What engine 1.32.7's market change is worth, validated against the live replays.

1.32.7 rewrote the *scarcity* (below-I0) side of CARROT, TOMATO and EGG to a new "hinge"
shape (`HINGE_GAIN = 8.0`), and raised carrot's `below_target` from 0.20 to 1.00. Every
local measurement this project holds was taken on 1.32.6, where those three products
priced on `log`/`linear` curves instead.

This script does two things:
  1. prices both models side by side over the inventory range the live games actually
     reach, so the delta is a number rather than an impression;
  2. **validates the 1.32.7 model against observed live prices** -- the replays carry
     both market inventory and market price every turn, so the model can be checked
     rather than trusted (rule 6).

Emits `engine_1327_impact.csv` and prints the validation residuals.
"""
import csv
import glob
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
RAW = os.path.join(REPO, "replays", "submission-55680246", "replays_raw")
OUT = os.path.join(HERE, "engine_1327_impact.csv")

MARKET_I0 = 10000
PRICE_FLOOR = 1
HINGE_GAIN = 8.0

# Only the three rows that differ; `_1326` is what every local benchmark ran under.
PARAMS_1326 = {
    "CARROT": {"base": 35, "T": 450, "below_func": "log", "below_target": 0.20},
    "TOMATO": {"base": 60, "T": 200, "below_func": "linear", "below_target": 0.40},
    "EGG": {"base": 50, "T": 332, "below_func": "linear", "below_target": 0.40},
}
PARAMS_1327 = {
    "CARROT": {"base": 35, "T": 450, "below_func": "hinge", "below_target": 1.00},
    "TOMATO": {"base": 60, "T": 200, "below_func": "hinge", "below_target": 0.40},
    "EGG": {"base": 50, "T": 332, "below_func": "hinge", "below_target": 0.40},
}


def shape(func, x, T=None):
    """Engine `_shape`, both versions -- 1.32.7 added `hinge` and the `T` argument."""
    x = max(0.0, x)
    if func == "linear":
        return x
    if func == "sq":
        return x * x
    if func == "sqrt":
        return math.sqrt(x)
    if func == "log":
        return math.log(1.0 + x)
    if func == "log10":
        return math.log10(1.0 + x)
    if func == "hinge":
        if not T or T <= 0:
            return x
        u = x / T
        return u + HINGE_GAIN * max(0.0, u - 1.0) ** 2
    raise ValueError(func)


def price_below(params, item, inventory):
    """Scarcity-side price for `item` at `inventory` (< I0), per the given param set."""
    p = params[item]
    base, T, f = p["base"], p["T"], p["below_func"]
    amp = p["below_target"] * base / shape(f, T, T)
    return max(PRICE_FLOOR, base + amp * shape(f, MARKET_I0 - inventory, T))


def sweep():
    """Both models across the scarcity depths live games actually reach."""
    rows = []
    for item in ("CARROT", "TOMATO", "EGG"):
        for deficit in (0, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000):
            inv = MARKET_I0 - deficit
            old = price_below(PARAMS_1326, item, inv)
            new = price_below(PARAMS_1327, item, inv)
            rows.append({
                "item": item, "units_below_I0": deficit,
                "price_1326": round(old, 1), "price_1327": round(new, 1),
                "delta": round(new - old, 1),
                "ratio": round(new / old, 2) if old else None,
            })
    return rows


def validate():
    """Check the 1.32.7 model against observed (inventory, price) pairs in the replays.

    Samples a handful of turns per episode rather than all 720 -- the model is
    deterministic, so a mismatch shows up immediately and a match over a few hundred
    samples spanning the whole inventory range is conclusive.
    """
    residuals = {item: [] for item in PARAMS_1327}
    files = sorted(glob.glob(os.path.join(RAW, "*.json")))[:12]
    for path in files:
        with open(path, encoding="utf-8") as fh:
            replay = json.load(fh)
        steps = replay["steps"]
        for turn in range(0, len(steps), 60):
            market = steps[turn][0]["observation"]["market"]
            for item in PARAMS_1327:
                inv = market["inventory"].get(item)
                obs_price = market["prices"].get(item)
                if inv is None or obs_price is None or inv >= MARKET_I0:
                    continue
                pred_new = price_below(PARAMS_1327, item, inv)
                pred_old = price_below(PARAMS_1326, item, inv)
                residuals[item].append((inv, obs_price, pred_new, pred_old))
        del replay
    return residuals


def main():
    rows = sweep()
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print("=== price under each engine, by units of scarcity below I0 ===")
    print(f"{'item':<8}{'deficit':>9}{'1.32.6':>10}{'1.32.7':>10}{'ratio':>8}")
    for r in rows:
        if r["units_below_I0"] % 200 == 0:
            print(f"{r['item']:<8}{r['units_below_I0']:>9}"
                  f"{r['price_1326']:>10}{r['price_1327']:>10}{r['ratio']:>8}")

    print("\n=== validation against observed live prices (12 episodes) ===")
    for item, samples in validate().items():
        if not samples:
            print(f"  {item}: no below-I0 samples")
            continue
        err_new = [abs(o - pn) for _, o, pn, _ in samples]
        err_old = [abs(o - po) for _, o, _, po in samples]
        print(f"  {item:<11} n={len(samples):>4}  "
              f"mean|obs-1.32.7|={sum(err_new)/len(err_new):>7.2f}   "
              f"mean|obs-1.32.6|={sum(err_old)/len(err_old):>7.2f}")


if __name__ == "__main__":
    main()
