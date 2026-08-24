#!/usr/bin/env python3
"""W-5 follow-up: price the two halves of a deliberate front-run, plus the CARE gap.

E. FRONT-RUN DAMAGE CEILING.  A front-run has two payoffs: what we gain (measured
   in `w5_four_claims_analysis.py` section C) and what the OPPONENT loses.  On an
   Elo ladder the second is worth exactly as much as the first, and nothing in
   this repo has ever measured it.

   For every opponent premium SELL at turn t, we count the units WE sold in the
   window (t, t+W].  Had those units been sold before turn t instead, market
   inventory at their sale would have been that much higher.  The delta in their
   realised price x their units is the damage we forgo by selling late.

   The mirror quantity is also computed: units the OPPONENT sold in [t-W, t)
   before each of OUR sells -- i.e. the damage we are already taking.

F. CARE GAP.  Section B found opponents spend 9.3% of unit-actions on CARE
   against our 4.7%.  Normalise it: animals held, CARE actions per animal-day.

Measurement only.  No source file is modified.
"""
from __future__ import annotations

import collections
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)

from agent.market import price as market_price  # noqa: E402

RAW = os.path.join(REPO, "replays", "submission-55680246", "replays_raw")
OUR = "ali eren"
TPD = 24
PREMIUM = ("MELON", "MILK", "WOOL", "STRAWBERRY")
WINDOWS = (24, 48)


def load():
    for path in sorted(glob.glob(os.path.join(RAW, "*.json"))):
        with open(path, encoding="utf-8") as fh:
            r = json.load(fh)
        teams = r.get("info", {}).get("TeamNames") or []
        hits = [i for i, n in enumerate(teams) if OUR in str(n).lower()]
        if not hits or len(hits) == 2:
            continue          # competitive games only
        yield os.path.basename(path).split("-")[1], r, hits[0]


def money(v):
    return f"${v:,.0f}"


def obs(steps, t, seat=0):
    return steps[t][seat]["observation"]


def sells(steps, seat):
    """[(turn, product, units)] for one seat, premium products only."""
    out = []
    for t in range(len(steps)):
        act = steps[t][seat].get("action") or {}
        if not isinstance(act, dict):
            continue
        for o in (act.get("market") or []):
            if not isinstance(o, list) or len(o) < 3 or o[0] != "SELL":
                continue
            if o[1] not in PREMIUM:
                continue
            try:
                u = int(o[2])
            except (TypeError, ValueError):
                continue
            if u > 0:
                out.append((t, o[1], u))
    return out


def inv_at(steps, t, product):
    minv = (obs(steps, max(0, t)).get("market") or {}).get("inventory") or {}
    return int(minv.get(product, 0) or 0)


def damage(steps, victim_sells, attacker_sells, window):
    """$ the victim loses if every attacker sale inside (t, t+window] moved earlier."""
    by_prod = collections.defaultdict(list)
    for t, p, u in attacker_sells:
        by_prod[p].append((t, u))
    for p in by_prod:
        by_prod[p].sort()
    total = collections.Counter()
    for t, p, u in victim_sells:
        ahead = sum(uu for tt, uu in by_prod.get(p, []) if t < tt <= t + window)
        if ahead <= 0:
            continue
        inv = inv_at(steps, t - 1, p)
        px_now = market_price(p, inv)
        px_if = market_price(p, inv + ahead)
        loss = (px_now - px_if) * u
        if loss > 0:
            total[p] += loss
    return total


def main():
    eps = list(load())
    print("Loaded %d competitive replays\n" % len(eps))

    print("=" * 78)
    print("E. FRONT-RUN DAMAGE CEILING (theoretical max, both directions)")
    print("=" * 78)
    dmg = {w: collections.defaultdict(list) for w in WINDOWS}
    taken = {w: collections.defaultdict(list) for w in WINDOWS}
    dmg_tot = {w: [] for w in WINDOWS}
    taken_tot = {w: [] for w in WINDOWS}
    margins = []
    for eid, r, seat in eps:
        steps = r["steps"]
        ours = sells(steps, seat)
        theirs = sells(steps, 1 - seat)
        rew = r.get("rewards") or [0, 0]
        margins.append(float(rew[seat] or 0) - float(rew[1 - seat] or 0))
        for w in WINDOWS:
            d = damage(steps, theirs, ours, w)       # we front-run them
            k = damage(steps, ours, theirs, w)       # they front-run us
            for p in PREMIUM:
                dmg[w][p].append(d[p])
                taken[w][p].append(k[p])
            dmg_tot[w].append(sum(d.values()))
            taken_tot[w].append(sum(k.values()))

    for w in WINDOWS:
        print("\n  window = %d turns (%d day%s)" % (w, w // TPD, "" if w == TPD else "s"))
        print("    %-12s%20s%20s" % ("product", "damage we COULD do",
                                     "damage we ALREADY take"))
        for p in PREMIUM:
            print("    %-12s%20s%20s"
                  % (p, money(statistics.mean(dmg[w][p])),
                     money(statistics.mean(taken[w][p]))))
        print("    %-12s%20s%20s"
              % ("TOTAL/ep", money(statistics.mean(dmg_tot[w])),
                 money(statistics.mean(taken_tot[w]))))
        print("    median/ep  %s   %s"
              % (money(statistics.median(dmg_tot[w])),
                 money(statistics.median(taken_tot[w]))))

    absm = sorted(abs(m) for m in margins)
    print(f"\n  our margin distribution (|margin|): median "
          f"{money(statistics.median(absm))}, 25th {money(absm[len(absm)//4])}, "
          f"75th {money(absm[3*len(absm)//4])}")
    for w in WINDOWS:
        flips = sum(1 for m, d in zip(margins, dmg_tot[w]) if m < 0 <= m + d)
        print("  losses that a PERFECT %d-turn front-run would flip (damage counted "
              "against their bank only): %d of %d"
              % (w, flips, sum(1 for m in margins if m < 0)))

    print("\n" + "=" * 78)
    print("F. CARE GAP -- normalised per animal held")
    print("=" * 78)
    stats = {"us": collections.Counter(), "opp": collections.Counter()}
    animals = {"us": [], "opp": []}
    for eid, r, seat in eps:
        steps = r["steps"]
        n = len(steps)
        for s in (0, 1):
            who = "us" if s == seat else "opp"
            for t in range(n):
                act = steps[t][s].get("action") or {}
                if not isinstance(act, dict):
                    continue
                units = ([act["farmer"]] if act.get("farmer") else []) + list(
                    act.get("hands") or [])
                for u in units:
                    op = u[0] if isinstance(u, list) and u else "PASS"
                    stats[who][op] += 1
                    stats[who]["_all"] += 1
            # animals held, sampled at day 20
            t20 = min(20 * TPD, n - 1)
            farms = obs(steps, t20).get("farms") or []
            cnt = 0
            if s < len(farms):
                for row in farms[s].get("tiles") or []:
                    for tile in row:
                        if isinstance(tile, dict) and tile.get("animal"):
                            cnt += 1
            animals[who].append(cnt)
    for who in ("us", "opp"):
        a = statistics.mean(animals[who]) or 1
        per_ep_care = stats[who]["CARE"] / len(eps)
        per_ep_feed = stats[who]["FEED"] / len(eps)
        print("  %-4s animals@d20 %5.1f | CARE/ep %6.0f | FEED/ep %6.0f | "
              "CARE per animal-day %5.2f | FEED per animal-day %5.2f"
              % (who, statistics.mean(animals[who]), per_ep_care, per_ep_feed,
                 per_ep_care / a / 30, per_ep_feed / a / 30))
    print("\n  (CARE is once/animal/day max in the engine; a ratio well under 1.00"
          "\n   means animals are going un-CAREd on many days.)")


if __name__ == "__main__":
    main()
