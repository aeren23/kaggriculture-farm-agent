#!/usr/bin/env python3
"""Where, if anywhere, is our projected supply share high enough for withholding to pay?

The strawberry hold policy was a NO-GO for a reason that generalises: withholding lifts a
price **both** players sell at, so it is a common-value gain, not margin
([`hold-policy-nogo.md`](hold-policy-nogo.md)). The only version that could produce margin is
withholding a good the opponent is **not** producing, so the price rise accrues to us.

That has a precondition, and this script measures it before any policy is built: over the
hold window, what share of the projected market supply is ours?

    share = ours / (ours + theirs)

Against a mirror the answer must be ~0.5 by construction, and if it is ~0.5 everywhere then
the whole line is dead against mirror-like fields and only worth pursuing where portfolios
genuinely differ. Against `agent_v48` -- melon 11 against our melon 20, and a different
animal mix -- the shares should separate if the hypothesis has any room at all.

Also reported: what actually happened to the price, split by share. A high share is only
useful if the price rose *more* when we held the position.
"""
import os
import statistics as st
import sys

from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "docs", "research", "idea1"))
from supply_forecast import TRACKED, project_by_day  # noqa: E402

TPD, SEASON = 24, 30
HORIZON = 3
DAYS = range(10, 27)
SEEDS = (7000, 7003, 11, 16, 42, 3)
OPPONENTS = (("mirror", os.path.join(REPO, "agent_route", "main.py")),
             ("v48", os.path.join(REPO, "agent_v48", "main.py")))
SHIPPED = os.path.join(REPO, "agent_route", "main.py")


def main():
    rows = {(label, p): [] for label, _ in OPPONENTS for p in TRACKED}
    for label, opponent in OPPONENTS:
        for seed in SEEDS:
            env = make("kaggriculture", configuration={"seed": seed}, debug=False)
            env.run([SHIPPED, opponent])
            steps = env.steps
            for day in DAYS:
                turn = day * TPD
                if turn >= len(steps):
                    continue
                obs = steps[turn][0]["observation"]
                market = obs.get("market") or {}
                prices = market.get("prices") or {}
                ours_all = project_by_day(obs["farms"][0], day)
                theirs_all = project_by_day(obs["farms"][1], day)
                window = range(day + 1, day + 1 + HORIZON)
                later = min((day + HORIZON) * TPD, len(steps) - 1)
                later_prices = ((steps[later][0]["observation"].get("market") or {})
                                .get("prices") or {})
                for product in TRACKED:
                    ours = sum(ours_all.get(product, {}).get(d, 0) for d in window)
                    theirs = sum(theirs_all.get(product, {}).get(d, 0) for d in window)
                    total = ours + theirs
                    if total == 0:
                        continue
                    today = float(prices.get(product, 0) or 0)
                    truth = float(later_prices.get(product, 0) or 0)
                    if today <= 0:
                        continue
                    rows[(label, product)].append((ours / total, truth / today))

    print(f"Our share of projected supply over a {HORIZON}-day window, days 10-26.")
    print(f"{len(SEEDS)} seeds. share = ours / (ours + theirs).\n")
    print(f"{'opponent':<9}{'product':<12}{'n':>5}{'share p25':>11}{'p50':>8}{'p75':>8}"
          f"{'share>0.7':>11}")
    for label, _ in OPPONENTS:
        for product in TRACKED:
            data = rows[(label, product)]
            if not data:
                print(f"{label:<9}{product:<12}{0:>5}{'-':>11}")
                continue
            shares = sorted(s for s, _ in data)
            hi = sum(1 for s in shares if s > 0.7) / len(shares)
            print(f"{label:<9}{product:<12}{len(shares):>5}"
                  f"{shares[len(shares)//4]:>11.2f}{shares[len(shares)//2]:>8.2f}"
                  f"{shares[len(shares)*3//4]:>8.2f}{hi*100:>10.0f}%")

    print("\nDid a high share actually come with a bigger price rise?")
    print(f"{'opponent':<9}{'product':<12}{'share<=0.5 -> ratio':>22}{'share>0.7 -> ratio':>22}")
    for label, _ in OPPONENTS:
        for product in TRACKED:
            data = rows[(label, product)]
            low = [r for s, r in data if s <= 0.5]
            high = [r for s, r in data if s > 0.7]
            lo_s = f"{st.mean(low):.3f} (n={len(low)})" if low else "-"
            hi_s = f"{st.mean(high):.3f} (n={len(high)})" if high else "-"
            print(f"{label:<9}{product:<12}{lo_s:>22}{hi_s:>22}")
    print("\nThe hypothesis needs share>0.7 to exist AND to carry a higher realised ratio.")
    print("If the two columns match, the asymmetry is not worth gating on.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
