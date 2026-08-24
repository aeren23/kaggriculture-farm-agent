#!/usr/bin/env python3
"""W-5: measure the four user-proposed strategy claims against live replay data.

Reads the 83 live replays from submission 55680246 (engine 1.32.7) and answers,
per claim:

  A. Turn-0 shop saturation detection -- when does shop composition actually
     become observable, and how much does it vary across episodes?
  B. Movement waste -- what is the SHIPPED agent_route's action mix, ours vs
     the live opponents'?  (The 41.1% figure in the repo is our OLD agent/.)
  C. Front-running -- do we already sell ahead of the opponent, and what is the
     SHED-FEASIBLE acceleration ceiling (sell 1/2/3 days earlier)?
  D. Opening book -- first land day, hire ramp, and day-15 bank: ours vs the
     opponents who out-bank us.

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
MOVES = {"NORTH", "SOUTH", "EAST", "WEST"}

SHOPS = {
    "BAKERY":         ["EGG", "WHEAT"],
    "PIZZA_SHOP":     ["MILK", "TOMATO", "WHEAT"],
    "BRUNCH_SPOT":    ["EGG", "WHEAT", "STRAWBERRY"],
    "YARN_STORE":     ["WOOL"],
    "ICE_CREAM_SHOP": ["STRAWBERRY", "MILK", "WHEAT"],
    "PET_CAFE":       ["CARROT"],
    "SMOOTHIE_SHOP":  ["STRAWBERRY", "MILK"],
    "FARMERS_MARKET": ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY"],
}
# townShopSellInterval = 4 -> 6 shop ticks/day; single-product shops take 2/tick.
SHOP_TICKS_PER_DAY = TPD // 4
TRACKED = ("STRAWBERRY", "MILK", "WOOL", "CARROT", "TOMATO", "WHEAT", "EGG")


def shop_demand_per_day(shops):
    """Units/day each product is drained by the given unlocked-shop list."""
    d = collections.Counter()
    for name in shops:
        prods = SHOPS[name]
        mult = 2 if len(prods) == 1 else 1
        for p in prods:
            d[p] += mult * SHOP_TICKS_PER_DAY
    return d


def load():
    for path in sorted(glob.glob(os.path.join(RAW, "*.json"))):
        with open(path, encoding="utf-8") as fh:
            r = json.load(fh)
        teams = r.get("info", {}).get("TeamNames") or []
        hits = [i for i, n in enumerate(teams) if OUR in str(n).lower()]
        if not hits:
            continue
        eid = os.path.basename(path).split("-")[1]
        yield eid, r, hits[0], len(hits) == 2


def obs(steps, t, seat=0):
    return steps[t][seat]["observation"]


def shops_at_turn(steps, t):
    return list((obs(steps, t).get("town") or {}).get("unlocked_shops") or [])


def pearson(xs, ys):
    if len(xs) < 3 or statistics.pstdev(xs) == 0 or statistics.pstdev(ys) == 0:
        return None
    mx, my = statistics.mean(xs), statistics.mean(ys)
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    den = (sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys)) ** 0.5
    return num / den


def section_a(episodes):
    print("=" * 78)
    print("A. CLAIM 4 -- 'read shop capacity at turn 0 and pick an uncontested crop'")
    print("=" * 78)
    turn0 = set()
    day_counts = collections.Counter()
    final_demand = collections.defaultdict(list)
    known_frac = collections.defaultdict(list)
    banks, feats = [], collections.defaultdict(list)

    for eid, r, seat, mirror in episodes:
        steps = r["steps"]
        n = len(steps)
        turn0.add(len(shops_at_turn(steps, 0)))
        final = shops_at_turn(steps, n - 1)
        day_counts[len(final)] += 1
        fd = shop_demand_per_day(final)
        for p in TRACKED:
            final_demand[p].append(fd[p])
        for d in (1, 3, 6, 9, 12, 15, 18, 21, 24):
            t = min(d * TPD, n - 1)
            known_frac[d].append(len(shops_at_turn(steps, t)) / max(1, len(final)))
        rew = r.get("rewards") or []
        if seat < len(rew) and rew[seat] is not None:
            banks.append(float(rew[seat]))
            for p in ("STRAWBERRY", "MILK", "WOOL"):
                feats[p].append(fd[p])

    print("  shop instances present at turn 0, across all episodes: %s" % sorted(turn0))
    print("  final shop-instance count distribution: %s" % dict(day_counts))
    print("\n  fraction of the final shop set observable, by day:")
    for d in sorted(known_frac):
        print("    day %2d: %5.1f%%" % (d, statistics.mean(known_frac[d]) * 100))
    print("\n  per-product shop drain (units/day) at end of season -- the variance")
    print("  an adaptive portfolio would react to:")
    print("    %-12s%6s%8s%6s%7s" % ("product", "min", "mean", "max", "sd"))
    for p in TRACKED:
        v = final_demand[p]
        print("    %-12s%6d%8.1f%6d%7.1f"
              % (p, min(v), statistics.mean(v), max(v), statistics.pstdev(v)))
    print("\n  corr(end-of-season shop drain, our bank):")
    for p, v in feats.items():
        r = pearson(banks, v)
        print("    %-12s  r = %s" % (p, "n/a" if r is None else "%+.3f" % r))


def section_b(episodes):
    print("\n" + "=" * 78)
    print("B. CLAIM 2 -- action mix of the SHIPPED agent_route, ours vs live opponents")
    print("=" * 78)
    tally = {"us": collections.Counter(), "opp": collections.Counter()}
    verbs = {"us": collections.Counter(), "opp": collections.Counter()}
    for eid, r, seat, mirror in episodes:
        steps = r["steps"]
        for t in range(len(steps)):
            for s in (0, 1):
                who = "us" if (s == seat or mirror) else "opp"
                act = steps[t][s].get("action") or {}
                if not isinstance(act, dict):
                    continue
                units = []
                if act.get("farmer"):
                    units.append(act["farmer"])
                units.extend(act.get("hands") or [])
                for u in units:
                    op = u[0] if isinstance(u, list) and u else "PASS"
                    verbs[who][op] += 1
                    if op in MOVES:
                        tally[who]["move"] += 1
                    elif op == "PASS":
                        tally[who]["pass"] += 1
                    else:
                        tally[who]["prod"] += 1
                    tally[who]["all"] += 1
    for who in ("us", "opp"):
        c = tally[who]
        n = c["all"] or 1
        print("  %-4s unit-actions %8d | PASS %5.1f%% | MOVE %5.1f%% | PRODUCTIVE %5.1f%%"
              " (%d)" % (who, c["all"], c["pass"] / n * 100, c["move"] / n * 100,
                         c["prod"] / n * 100, c["prod"]))
    print("\n  top productive verbs (share of that side's total unit-actions):")
    for who in ("us", "opp"):
        n = tally[who]["all"] or 1
        top = [(v, k) for k, v in verbs[who].items()
               if k not in MOVES and k != "PASS"]
        top.sort(reverse=True)
        print("    %-4s %s" % (who, "  ".join("%s %.1f%%" % (k, v / n * 100)
                                              for v, k in top[:8])))


def section_c(episodes):
    print("\n" + "=" * 78)
    print("C. CLAIM 1 -- front-running: do we already sell first, and what is the")
    print("   SHED-FEASIBLE gain from selling 1/2/3 days earlier?")
    print("=" * 78)
    lead = collections.defaultdict(list)
    ourpx = collections.defaultdict(list)
    opppx = collections.defaultdict(list)
    accel = {24: [], 48: [], 72: []}
    by_prod = {p: {24: 0.0, 48: 0.0, 72: 0.0} for p in PREMIUM}
    infeasible = collections.Counter()

    for eid, r, seat, mirror in episodes:
        steps = r["steps"]
        n = len(steps)
        ep = {24: 0.0, 48: 0.0, 72: 0.0}
        agg = {0: collections.defaultdict(lambda: [0.0, 0.0, 0.0]),
               1: collections.defaultdict(lambda: [0.0, 0.0, 0.0])}
        for t in range(n):
            for s in (0, 1):
                act = steps[t][s].get("action") or {}
                if not isinstance(act, dict):
                    continue
                for o in (act.get("market") or []):
                    if not isinstance(o, list) or len(o) < 3 or o[0] != "SELL":
                        continue
                    p = str(o[1])
                    if p not in PREMIUM:
                        continue
                    try:
                        u = int(o[2])
                    except (TypeError, ValueError):
                        continue
                    if u <= 0:
                        continue
                    prices = (obs(steps, max(0, t - 1)).get("market") or {}).get("prices") or {}
                    px = float(prices.get(p) or 0)
                    a = agg[s][p]
                    a[0] += u * (t / TPD)
                    a[1] += u
                    a[2] += u * px
                    if s != seat:
                        continue
                    for d in (24, 48, 72):
                        et = t - d
                        if et < 1:
                            infeasible["before_game_start"] += 1
                            continue
                        priv = obs(steps, et, seat).get("private") or {}
                        have = int((priv.get("shed") or {}).get(p, 0) or 0)
                        if have <= 0:
                            infeasible["not_yet_produced_%d" % d] += 1
                            continue
                        take = min(u, have)
                        minv = (obs(steps, et).get("market") or {}).get("inventory") or {}
                        px_then = market_price(p, int(minv.get(p, 0) or 0))
                        g = (px_then - px) * take
                        if g > 0:
                            ep[d] += g
                            by_prod[p][d] += g
        for d in (24, 48, 72):
            accel[d].append(ep[d])
        if mirror:
            continue
        for p in PREMIUM:
            a, b = agg[seat][p], agg[1 - seat][p]
            if a[1] > 0 and b[1] > 0:
                lead[p].append(b[0] / b[1] - a[0] / a[1])
                ourpx[p].append(a[2] / a[1])
                opppx[p].append(b[2] / b[1])

    print("  volume-weighted sell timing, ours vs opponent (competitive games only)")
    print("  positive lead = WE SELL EARLIER than the opponent")
    print("    %-12s%5s%16s%11s%11s" % ("product", "n", "our lead (d)", "our $/u", "opp $/u"))
    for p in PREMIUM:
        if not lead[p]:
            print("    %-12s%5d%16s" % (p, 0, "--"))
            continue
        print("    %-12s%5d%16.2f%11.1f%11.1f"
              % (p, len(lead[p]), statistics.mean(lead[p]),
                 statistics.mean(ourpx[p]), statistics.mean(opppx[p])))
    print("\n  SHED-FEASIBLE acceleration ceiling per episode (theoretical max):")
    print("    %-10s%12s%12s%12s" % ("window", "mean", "median", "max"))
    for d in (24, 48, 72):
        v = accel[d]
        print(f"    -{d:<9d}${statistics.mean(v):>11,.0f}"
              f"${statistics.median(v):>11,.0f}${max(v):>11,.0f}")
    print("\n  by product, per episode:")
    n = len(episodes)
    for p in PREMIUM:
        print(f"    {p:<12}" + "  ".join(
            f"-{d}t ${by_prod[p][d] / n:>7,.0f}" for d in (24, 48, 72)))
    print("\n  infeasibility reasons (sell-order count): %s" % dict(infeasible))


def section_d(episodes):
    print("\n" + "=" * 78)
    print("D. CLAIM 3 -- opening book: first land day / hire ramp / day-15 bank")
    print("=" * 78)
    rows = []
    for eid, r, seat, mirror in episodes:
        if mirror:
            continue
        steps = r["steps"]
        n = len(steps)
        rew = r.get("rewards") or [0, 0]
        rec = {}
        for s in (0, 1):
            land_day = None
            hires = collections.Counter()
            for t in range(min(n, 15 * TPD)):
                act = steps[t][s].get("action") or {}
                if not isinstance(act, dict):
                    continue
                for o in (act.get("market") or []):
                    if not isinstance(o, list) or not o:
                        continue
                    if o[0] == "BUY_LAND" and land_day is None:
                        land_day = t // TPD
                    elif o[0] == "HIRE":
                        hires[t // TPD] += 1
            t15 = min(15 * TPD, n - 1)
            farms = (obs(steps, t15).get("farms") or [])
            bank15 = float(farms[s]["money"]) if s < len(farms) else 0.0
            rec[s] = [land_day,
                      statistics.mean([hires[d] for d in range(15)]),
                      max(hires.values()) if hires else 0,
                      bank15,
                      float(rew[s] or 0)]
        rows.append((rec[seat], rec[1 - seat]))

    def col(idx, which):
        return [row[which][idx] for row in rows if row[which][idx] is not None]

    print("  competitive games: %d" % len(rows))
    print("    %-24s%12s%9s%12s%9s" % ("metric", "us mean", "us sd", "opp mean", "opp sd"))
    for name, idx in (("first BUY_LAND day", 0), ("mean hires/day d0-14", 1),
                      ("peak hires in one day", 2), ("bank at day 15", 3),
                      ("final bank", 4)):
        u, o = col(idx, 0), col(idx, 1)
        print("    %-24s%12.2f%9.2f%12.2f%9.2f"
              % (name, statistics.mean(u), statistics.pstdev(u),
                 statistics.mean(o), statistics.pstdev(o)))

    win = [r for r in rows if r[0][4] > r[1][4]]
    los = [r for r in rows if r[0][4] < r[1][4]]
    print("\n  our record in this set: %dW-%dL" % (len(win), len(los)))
    for label, sub in (("opponents we BEAT", win), ("opponents that BEAT us", los)):
        if not sub:
            continue
        ld = [r[1][0] for r in sub if r[1][0] is not None]
        print(f"    {label:<24} first-land {statistics.mean(ld):5.2f}  "
              f"hires/day {statistics.mean([r[1][1] for r in sub]):5.2f}  "
              f"d15 bank ${statistics.mean([r[1][3] for r in sub]):>9,.0f}  "
              f"final ${statistics.mean([r[1][4] for r in sub]):>9,.0f}")
    if los:
        ld = [r[0][0] for r in los if r[0][0] is not None]
        print(f"    {'us (in those losses)':<24} first-land {statistics.mean(ld):5.2f}  "
              f"hires/day {statistics.mean([r[0][1] for r in los]):5.2f}  "
              f"d15 bank ${statistics.mean([r[0][3] for r in los]):>9,.0f}  "
              f"final ${statistics.mean([r[0][4] for r in los]):>9,.0f}")

    xs = [r[w][3] for r in rows for w in (0, 1)]
    ys = [r[w][4] for r in rows for w in (0, 1)]
    rr = pearson(xs, ys)
    print("\n  corr(day-15 bank, final bank) over %d agent-episodes: r = %s"
          % (len(xs), "n/a" if rr is None else "%+.3f" % rr))
    # how much of the final spread is already fixed by day 15, for the opponents
    opp15 = [r[1][3] for r in rows]
    oppf = [r[1][4] for r in rows]
    rr2 = pearson(opp15, oppf)
    print("  same, opponents only (%d): r = %s"
          % (len(opp15), "n/a" if rr2 is None else "%+.3f" % rr2))


def main():
    episodes = list(load())
    print("Loaded %d replays (%d self-mirror)\n"
          % (len(episodes), sum(1 for e in episodes if e[3])))
    section_a(episodes)
    section_b(episodes)
    section_c(episodes)
    section_d(episodes)


if __name__ == "__main__":
    main()
