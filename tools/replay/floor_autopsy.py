#!/usr/bin/env python3
"""P1 — autopsy our own worst live games. Does the price floor actually happen to US?

`decile_split.py` established, across 169,652 episodes, that the worst bank decile bottoms
strawberry and milk at $1 while the best never goes below $120/$160, on boards that differ by
7%. That is a **field-wide correlation**, and our own row in `band_profiles.py` is n = 10 — not
enough to assume it is our mechanism.

This is the cheap test that can kill the step-13 thesis before anything is built on it. For
each of our real live episodes it reconstructs, turn by turn, the shared market's price for
every good, finds each floor event, and attributes the standing oversupply behind it to the two
players by their own recorded SELL orders.

Three outcomes, all decisive:

* floors happen in our bad games and **we** put the units there   -> Phase 3 candidate 1 (our batching)
* floors happen and the **opponent** put the units there          -> Phase 4 (sell before they land)
* no floors in our bad games                                      -> the thesis is wrong for us, stop

Replays come from `https://www.kaggleusercontent.com/episodes/{id}.json`, cached under
`data/external/our_replays/`. Seat is resolved by team name from `info.TeamNames`, never
assumed -- defaulting to seat 0 once already produced a profile of each team's *opponent*.
"""
import json
import os
import sys
from collections import defaultdict

# this file sits at tools/replay/, so the repo root is three levels up
REPO = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
REPLAYS = os.path.join(REPO, "data", "external", "our_replays")

OUR_NAME = "Ali Eren"          # substring match; TeamNames carries the full display name
FLOOR = 2.0                    # a price at or below this is a floor event ($1 is the hard floor)
STEEP = ("STRAWBERRY", "MILK", "WOOL", "MELON", "TOMATO", "CARROT")
TURNS_PER_DAY = 24


def our_seat(replay):
    """Our seat index, or None when this replay is not one of ours.

    The cache now also holds third-party replays pulled for scouting, and this used to
    raise SystemExit on the first one -- which `except Exception` in main() does not
    catch, so a single foreign replay aborted the whole autopsy silently enough to look
    like the tool had run.
    """
    names = (replay.get("info") or {}).get("TeamNames") or []
    for i, n in enumerate(names):
        if OUR_NAME.lower() in (n or "").lower():
            return i
    return None


def walk(replay):
    """Yield (turn, pre_prices, inventory, sells_by_seat, post_prices) for every step.

    `pre_prices` is the price **before** this turn's orders executed.

    Measured 2026-09-12: `steps[t]["observation"]` is the state AFTER `steps[t]["action"]`
    was applied -- across three replays, every step with an empty market queue shows exactly
    zero money change under that reading (0 violations in 757/726/1065 steps) and 16-40%
    under the other. Pairing this turn's SELL orders with this turn's posted price therefore
    reads back the price the sale had already crashed, not the price it got, which is why
    this file used to report wool realizing $2/unit. The floor-event scan keeps using the
    post-trade price, which is the right one for "is the market sitting at the floor".
    """
    for turn, step in enumerate(replay["steps"]):
        obs = step[0]["observation"]
        prior = replay["steps"][turn - 1][0]["observation"] if turn else obs
        market = obs.get("market") or {}
        pre = (prior.get("market") or {}).get("prices") or {}
        sells = {0: defaultdict(int), 1: defaultdict(int)}
        for seat in (0, 1):
            act = step[seat].get("action")
            if not isinstance(act, dict):
                continue
            for order in (act.get("market") or []):
                if isinstance(order, list) and order and order[0] == "SELL" and len(order) > 2:
                    try:
                        sells[seat][order[1]] += int(order[2])
                    except (TypeError, ValueError):
                        pass
        yield turn, pre, (market.get("inventory") or {}), sells, (market.get("prices") or {})


def autopsy(path):
    replay = json.load(open(path, encoding="utf-8"))
    seat = our_seat(replay)
    if seat is None:
        return None
    # `replay["id"]` is a UUID, not the episode number -- take that from the filename
    episode = os.path.splitext(os.path.basename(path))[0]
    banks = [r if r is not None else 0 for r in (replay.get("rewards") or [0, 0])]

    cum = {0: defaultdict(int), 1: defaultdict(int)}
    first_floor = {}
    floor_turns = defaultdict(int)
    cum_at_floor = {}
    revenue = {0: 0.0, 1: 0.0}
    rev_by_good = defaultdict(float)
    units_by_good = defaultdict(int)
    order_sizes = defaultdict(list)          # our per-order unit counts, by good
    sold_at_floor = defaultdict(int)         # our units sold while the price was already <= FLOOR

    for turn, prices, inv, sells, post in walk(replay):
        for s in (0, 1):
            for good, n in sells[s].items():
                cum[s][good] += n
                px = float(prices.get(good, 0) or 0)
                revenue[s] += px * n            # approximate: the pre-order posted price
                if s == seat:
                    rev_by_good[good] += px * n
                    units_by_good[good] += n
                    order_sizes[good].append(n)
                    if px <= FLOOR:
                        sold_at_floor[good] += n
        for good, px in post.items():
            if float(px or 0) <= FLOOR:
                floor_turns[good] += 1
                if good not in first_floor:
                    first_floor[good] = turn
                    cum_at_floor[good] = (cum[seat][good], cum[1 - seat][good])

    return {
        "id": episode, "seat": seat,
        "ours": banks[seat], "theirs": banks[1 - seat],
        "first_floor": first_floor, "floor_turns": floor_turns,
        "cum_at_floor": cum_at_floor,
        "sold": dict(cum[seat]), "opp_sold": dict(cum[1 - seat]),
        "rev_by_good": dict(rev_by_good), "units_by_good": dict(units_by_good),
        "order_sizes": dict(order_sizes), "sold_at_floor": dict(sold_at_floor),
    }


def main():
    files = sorted(f for f in os.listdir(REPLAYS) if f.endswith(".json"))
    if not files:
        raise SystemExit("no replays cached in %s" % REPLAYS)

    rows = []
    skipped = 0
    for f in files:
        try:
            row = autopsy(os.path.join(REPLAYS, f))
        except Exception as exc:
            print("%-12s FAILED %s: %s" % (f, type(exc).__name__, exc))
            continue
        if row is None:
            skipped += 1
            continue
        rows.append(row)
    if skipped:
        print("(skipped %d cached replays that are not ours -- scouting pulls)" % skipped)
    if not rows:
        raise SystemExit("none of the cached replays are ours")
    rows.sort(key=lambda r: r["ours"])

    head = "%-12s%10s%10s%7s%8s%s" % ("episode", "our bank", "opp bank", "seat", "W/L", "  goods that hit $1 (first day)")
    print(head)
    print("-" * 96)
    for r in rows:
        floors = ", ".join(
            "%s d%d" % (g, r["first_floor"][g] // TURNS_PER_DAY)
            for g in sorted(r["first_floor"], key=lambda g: r["first_floor"][g]))
        print("%-12s%10s%10s%7d%8s  %s"
              % (r["id"], format(r["ours"], ",.0f"), format(r["theirs"], ",.0f"),
                 r["seat"], "WIN" if r["ours"] > r["theirs"] else "loss",
                 floors or "-- none --"))

    print("\n\nAttribution at the first floor touch: who had sold the units?\n")
    head2 = "%-12s%-13s%7s%10s%10s%9s" % ("episode", "good", "day", "we sold", "they sold", "turns@$1")
    print(head2)
    print("-" * len(head2))
    for r in rows:
        for g in sorted(r["first_floor"], key=lambda g: r["first_floor"][g]):
            ours, theirs = r["cum_at_floor"][g]
            print("%-12s%-13s%7d%10d%10d%9d"
                  % (r["id"], g, r["first_floor"][g] // TURNS_PER_DAY,
                     ours, theirs, r["floor_turns"][g]))

    print("\n\nOur realized average price per unit sold, by good\n")
    goods = sorted({g for r in rows for g in r["units_by_good"]})
    head3 = "%-12s" % "episode" + "".join("%12s" % g[:11] for g in goods)
    print(head3)
    print("-" * len(head3))
    for r in rows:
        line = "%-12s" % r["id"]
        for g in goods:
            n = r["units_by_good"].get(g, 0)
            line += "%12s" % (("%.0f" % (r["rev_by_good"][g] / n)) if n else "-")
        print(line)

    print("\n\nUnits we sold while the price was ALREADY at the floor\n")
    head4 = "%-12s" % "episode" + "".join("%12s" % g[:11] for g in goods) + "%13s" % "value lost"
    print(head4)
    print("-" * len(head4))
    best = {}
    for g in goods:
        seen = [x["rev_by_good"][g] / x["units_by_good"][g]
                for x in rows if x["units_by_good"].get(g)]
        best[g] = max(seen) if seen else 0.0
    for r in rows:
        line = "%-12s" % r["id"]
        lost = 0.0
        for g in goods:
            n = r["sold_at_floor"].get(g, 0)
            line += "%12s" % (n or "-")
            lost += n * max(0.0, best[g] - 1)
        print(line + "%13s" % format(lost, ",.0f"))
    print("\n'value lost' prices those units at OUR OWN best realized price for that good across")
    print("these seven episodes -- a within-agent bound, with no cross-agent assumption.")

    print("\n\nOur SELL order sizes -- do we crash the price in one go, or arrive into a crash?\n")
    head5 = "%-12s%-13s%8s%8s%8s%8s" % ("episode", "good", "orders", "median", "max", "units")
    print(head5)
    print("-" * len(head5))
    for r in rows[:3]:
        for g in ("STRAWBERRY", "MILK", "WOOL"):
            v = sorted(r["order_sizes"].get(g) or [])
            if not v:
                continue
            print("%-12s%-13s%8d%8d%8d%8d"
                  % (r["id"], g, len(v), v[len(v) // 2], v[-1], sum(v)))

    print("\nPrices are the posted price BEFORE the order executed, so a single large order's")
    print("own impact is not divided out -- the average is an UPPER bound on what we got.")
    print("The unit counts are ORDER quantities, and this lineage issues blanket orders (6,146")
    print("WOOL and 10,069 FERTILIZER in one live episode), so for it the per-unit and the")
    print("'value lost' columns are unusable. Read tools/replay/money_ledger.py instead: it")
    print("reconciles money, which cannot be overstated, and checks that its partition closes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
