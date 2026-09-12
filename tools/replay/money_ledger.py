#!/usr/bin/env python3
"""Exact money ledger for both seats of a replay: where does a loss actually come from?

Every other profile in this directory reads SELL *orders*, and orders are an upper bound --
the engine silently clamps a sell to what is in the shed, and our current lineage issues
blanket orders (6,146 WOOL, 10,069 FERTILIZER in one live episode) that make an
order-derived $/unit meaningless. This reads money instead, which cannot be overstated.

**Step alignment, measured rather than assumed (2026-09-12).** `steps[t][*]["observation"]`
is the state **after** `steps[t][*]["action"]` was applied, so the money effect of an action
is `money[t] - money[t-1]`. Verified both ways on three replays: under this reading, every
step whose market queue is empty shows exactly zero money change (0 violations in 757/726/1065
steps); under the other reading 16-40% of those steps "change money", which is impossible --
the engine mutates money only inside market processing (engine lines 634-696).

That off-by-one is not cosmetic: a tool that pairs `action[t]` with `prices[t]` is reading the
price **after** the sale crashed it. It is why `floor_autopsy.py` reports wool realizing $2/unit.

What is exact here, and what is not:

* **exact** -- land spend (quadrant unlocks x LAND_PRICES), hire spend (`hires_today` x fib x
  `farmHandCostMult`), and the money delta of any step whose orders are all sells (revenue) or
  all purchases (cost). Nothing is inferred from order quantities.
* **apportioned** -- a multi-product sell step splits its revenue across that step's products by
  quantity share. The `exact%` column reports how much of each product's revenue came from steps
  selling that product alone, so the apportionment can be discounted on sight.
* **not attempted** -- filled unit counts. Orders overstate them and the market's per-unit
  lockstep makes them unrecoverable from the log. Revenue is the decision-relevant number.

    python money_ledger.py <replay.json> [more replays...] [--days]
"""
import json
import os
import sys
from collections import defaultdict

LAND_PRICES = [1000, 2000, 4000]
TURNS_PER_DAY = 24
SELL_OPS = ("SELL",)
BUY_OPS = ("BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "HIRE", "BUY_LAND")


def _fib(n):
    a, b = 1, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def ledger(replay, seat):
    """Per-seat exact money decomposition for one replay."""
    steps = replay["steps"]
    cfg = replay.get("configuration") or {}
    mult = int(cfg.get("farmHandCostMult", 1) or 1)

    def money(t):
        return float(steps[t][0]["observation"]["farms"][seat]["money"])

    def farm(t):
        return steps[t][0]["observation"]["farms"][seat]

    revenue = defaultdict(float)        # apportioned per product
    exact_revenue = defaultdict(float)  # only from single-product sell steps
    spend = defaultdict(float)
    gross_sell = 0.0
    gross_in = 0.0
    gross_out = 0.0
    mixed_net = 0.0
    buy_net = 0.0
    mixed_steps = 0
    by_day = []

    start = money(0) if steps else 0.0
    prev_quads = len(farm(0).get("unlocked_quadrants") or [])

    for t in range(1, len(steps)):
        act = steps[t][seat].get("action")
        orders = (act or {}).get("market") or []
        orders = [o for o in orders if isinstance(o, list) and o]
        delta = money(t) - money(t - 1)

        quads = len(farm(t).get("unlocked_quadrants") or [])
        if quads > prev_quads:
            for k in range(prev_quads, quads):
                spend["LAND"] += LAND_PRICES[min(k - 1, len(LAND_PRICES) - 1)]
            prev_quads = quads

        hires_before = int(farm(t - 1).get("hires_today", 0) or 0)
        hires_after = int(farm(t).get("hires_today", 0) or 0)
        if hires_after > hires_before:
            for k in range(hires_before, hires_after):
                spend["HIRE"] += mult * _fib(k)

        # Step-granular gross flow. Within a mixed step the two directions net out, so this
        # is a floor on money earned and on money spent -- but it is exact at step level and
        # needs no attribution, which makes it the honest way to ask "revenue or cost?".
        if delta > 0:
            gross_in += delta
        elif delta < 0:
            gross_out -= delta

        ops = {o[0] for o in orders}
        if orders and ops <= set(SELL_OPS):
            gross_sell += delta
            goods = defaultdict(float)
            for o in orders:
                try:
                    goods[o[1]] += float(o[2]) if len(o) > 2 else 1.0
                except (TypeError, ValueError):
                    goods[o[1]] += 1.0
            total_q = sum(goods.values()) or 1.0
            if len(goods) == 1:
                good = next(iter(goods))
                revenue[good] += delta
                exact_revenue[good] += delta
            else:
                for good, q in goods.items():
                    revenue[good] += delta * (q / total_q)
        elif orders and ops <= set(BUY_OPS):
            # HIRE/LAND are costed from state above; this delta is the whole purchase
            # side of the step and is tracked only so the residual below can close.
            buy_net += delta
        elif orders:
            mixed_net += delta
            mixed_steps += 1

        if t % TURNS_PER_DAY == 0:
            by_day.append(money(t))

    return {
        "seat": seat,
        "final": money(len(steps) - 1) if steps else 0.0,
        "start": start,
        "revenue": dict(revenue), "exact": dict(exact_revenue),
        "gross_sell": gross_sell, "spend": dict(spend),
        "gross_in": gross_in, "gross_out": gross_out,
        "mixed_net": mixed_net, "buy_net": buy_net, "mixed_steps": mixed_steps,
        "by_day": by_day,
        # Every step falls in exactly one bucket (no orders -> zero delta, all-sell,
        # all-buy, or mixed), so this residual is zero by construction. It is printed
        # anyway: if it is ever non-zero the partition is wrong and no row below can be
        # trusted -- the rule 6 both-sided check this file's own numbers depend on.
        "residual": (money(len(steps) - 1) - start
                     - gross_sell - mixed_net - buy_net) if steps else 0.0,
    }


def main():
    argv = [a for a in sys.argv[1:] if a != "--days"]
    show_days = "--days" in sys.argv[1:]
    if not argv:
        raise SystemExit(__doc__.strip().splitlines()[-1])

    for path in argv:
        replay = json.load(open(path, encoding="utf-8"))
        names = [str(n) for n in ((replay.get("info") or {}).get("TeamNames") or ["seat0", "seat1"])]
        rewards = replay.get("rewards") or []
        a, b = ledger(replay, 0), ledger(replay, 1)

        print("\n=== %s ===" % os.path.basename(path))
        print("    %-28s %14s   %-28s %14s"
              % (names[0][:26], format(rewards[0] if rewards else a["final"], ",.0f"),
                 names[1][:26], format(rewards[1] if len(rewards) > 1 else b["final"], ",.0f")))

        goods = sorted(set(a["revenue"]) | set(b["revenue"]),
                       key=lambda g: -(a["revenue"].get(g, 0) + b["revenue"].get(g, 0)))
        head = "    %-13s%14s%14s%14s%9s" % ("product", "seat0 rev", "seat1 rev", "difference", "exact%")
        print("\n" + head)
        print("    " + "-" * (len(head) - 4))
        for g in goods:
            ra, rb = a["revenue"].get(g, 0.0), b["revenue"].get(g, 0.0)
            tot = ra + rb
            ex = (a["exact"].get(g, 0.0) + b["exact"].get(g, 0.0))
            pct = (100.0 * ex / tot) if tot else 0.0
            print("    %-13s%14s%14s%14s%8.0f%%"
                  % (g, format(ra, ",.0f"), format(rb, ",.0f"),
                     format(rb - ra, "+,.0f"), pct))
        print("    %-13s%14s%14s%14s"
              % ("TOTAL SELLS", format(a["gross_sell"], ",.0f"),
                 format(b["gross_sell"], ",.0f"),
                 format(b["gross_sell"] - a["gross_sell"], "+,.0f")))
        for k in ("HIRE", "LAND"):
            print("    %-13s%14s%14s%14s"
                  % ("spend " + k.lower(), format(-a["spend"].get(k, 0.0), ",.0f"),
                     format(-b["spend"].get(k, 0.0), ",.0f"),
                     format(a["spend"].get(k, 0.0) - b["spend"].get(k, 0.0), "+,.0f")))
        print("    %-13s%14s%14s   (%d / %d steps mixed buy+sell -- net, not split)"
              % ("mixed net", format(a["mixed_net"], ",.0f"), format(b["mixed_net"], ",.0f"),
                 a["mixed_steps"], b["mixed_steps"]))
        print("    %-13s%14s%14s" % ("buy-only net", format(a["buy_net"], ",.0f"),
                                     format(b["buy_net"], ",.0f")))
        print("    %-13s%14s%14s%14s"
              % ("gross earned", format(a["gross_in"], ",.0f"), format(b["gross_in"], ",.0f"),
                 format(b["gross_in"] - a["gross_in"], "+,.0f")))
        print("    %-13s%14s%14s%14s"
              % ("gross spent", format(-a["gross_out"], ",.0f"), format(-b["gross_out"], ",.0f"),
                 format(a["gross_out"] - b["gross_out"], "+,.0f")))
        ok = max(abs(a["residual"]), abs(b["residual"])) < 0.5
        print("    %-13s%14s%14s   %s"
              % ("residual", format(a["residual"], ",.0f"), format(b["residual"], ",.0f"),
                 "partition closes" if ok
                 else "*** PARTITION BROKEN -- do not read the rows above ***"))

        if show_days:
            print("\n    bank by day (seat0 / seat1 / gap)")
            for d, (x, y) in enumerate(zip(a["by_day"], b["by_day"]), start=1):
                print("      d%-3d%12s%12s%12s"
                      % (d, format(x, ",.0f"), format(y, ",.0f"), format(y - x, "+,.0f")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
