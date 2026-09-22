#!/usr/bin/env python3
"""Run `resim_ledger` over many compact replays and write one JSON line per episode.

Each line holds, for both seats, the exact ledger (revenue and units per product, split at
turn 400; purchases per order type; hire and land spend; harvested units) plus two things a
money-only ledger cannot give:

* `diverge` -- the first step at which the two seats' **market** orders differ, and the first at
  which their **unit** actions differ. In a near-mirror game (most of our recent live games are
  decided by under $1,500 on ~$97k banks) this is where the two agents stop being the same agent.
* `money_at` -- both seats' money at turns 100/200/300/400/500/600/719, so a margin can be located
  in time as well as in product.

Only verified re-simulations are written with `verified: true`; a row that failed to reproduce the
recorded money trace is still written, flagged, so a silent drop cannot bias a sample.

    python ledger_batch.py <compact dir> <out.jsonl> [--workers N]
"""
import json
import os
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MONEY_MARKS = (100, 200, 300, 400, 500, 600, 719)


def _first_divergence(actions):
    """First step whose market orders differ, and first whose unit actions differ."""
    first_market = first_unit = None
    for t in range(1, len(actions)):
        a0, a1 = actions[t][0] or {}, actions[t][1] or {}
        if first_market is None and (a0.get("market") or []) != (a1.get("market") or []):
            first_market = t
        if first_unit is None and ((a0.get("farmer"), a0.get("hands"))
                                   != (a1.get("farmer"), a1.get("hands"))):
            first_unit = t
        if first_market is not None and first_unit is not None:
            break
    return first_market, first_unit


def _count_diff_steps(actions, key, lo=1, hi=None):
    hi = hi or len(actions)
    n = 0
    for t in range(lo, min(hi, len(actions))):
        a0, a1 = actions[t][0] or {}, actions[t][1] or {}
        if key == "market":
            if (a0.get("market") or []) != (a1.get("market") or []):
                n += 1
        elif (a0.get("farmer"), a0.get("hands")) != (a1.get("farmer"), a1.get("hands")):
            n += 1
    return n


def analyse(path):
    import resim_ledger as rl
    try:
        rec = rl.load_compact(path)
        ctx, ver = rl.resimulate(rec)
        summ = rl.summarize(ctx)
        money = rec.get("money") or []
        seats = []
        for s in summ:
            seats.append({
                "sell_rev": dict(s["sell_rev"]), "sell_units": dict(s["sell_units"]),
                "sell_rev_late": dict(s["sell_rev_late"]), "sell_units_late": dict(s["sell_units_late"]),
                "buy_cost": dict(s["buy_cost"]), "buy_units": dict(s["buy_units"]),
                "harvest": dict(s["harvest"]), "harvest_late": dict(s["harvest_late"]),
                "hire_cost": s["hire_cost"], "hires": s["hires"], "land_cost": s["land_cost"],
            })
        fm, fu = _first_divergence(rec["actions"])
        # What each seat is left holding when the buzzer goes: unsold stock and unplanted seed
        # score zero, so at this level they are waste the margin decomposition cannot see.
        leftovers = []
        for s in ver["state"]:
            priv = s.observation.private
            carried = defaultdict(int)
            for inv in priv.get("inventories") or []:
                for k, v in inv.items():
                    carried[k] += int(v)
            leftovers.append({"shed": {k: int(v) for k, v in priv["shed"].items() if v},
                              "seeds": {k: int(v) for k, v in priv["seeds"].items() if v},
                              "carried": dict(carried)})
        final_prices = dict(ver["state"][0].observation.market["prices"])
        # Strategy profile: what each seat planted and when, when it bought land, how big a
        # crew it ran, and what its board looked like at a few day boundaries.
        profile = []
        for seat in (0, 1):
            plant_by_crop = defaultdict(int)
            plant_by_day = defaultdict(lambda: defaultdict(int))
            for step, s, crop in ctx.plantings:
                if s == seat:
                    plant_by_crop[crop] += 1
                    plant_by_day[step // 24][crop] += 1
            land_days = [step // 24 for step, s, op, _ in ctx.atomic if s == seat and op == "BUY_LAND"]
            hires_by_day = defaultdict(int)
            for step, s, op, _ in ctx.atomic:
                if s == seat and op == "HIRE":
                    hires_by_day[step // 24] += 1
            animals_bought = defaultdict(int)
            for step, s, slot, op, item, price in ctx.units:
                if s == seat and op == "BUY_ANIMAL":
                    animals_bought[item] += 1
            census = {str(day): c[seat] for day, c in ctx.census if day in (2, 5, 8, 11, 14, 17, 20, 23, 26, 29)}
            profile.append({"plantings": dict(plant_by_crop),
                            "plantings_by_day": {str(d): dict(v) for d, v in sorted(plant_by_day.items())},
                            "land_days": land_days,
                            "hires_by_day": {str(d): n for d, n in sorted(hires_by_day.items())},
                            "animals_bought": dict(animals_bought),
                            "census": census})
        return {
            "episode": rec.get("episode"), "teams": rec.get("teams"), "rewards": rec.get("rewards"),
            "verified": ver["verified"], "first_mismatch": ver["first_mismatch"],
            "seats": seats,
            "leftovers": leftovers, "final_prices": final_prices, "profile": profile,
            "contested": rl.contested_sales(ctx),
            "diverge": {"market": fm, "unit": fu,
                        "market_steps": _count_diff_steps(rec["actions"], "market"),
                        "unit_steps": _count_diff_steps(rec["actions"], "unit")},
            "money_at": {str(t): (money[t] if t < len(money) else None) for t in MONEY_MARKS},
            "shops": (rec.get("shops") or [])[-1] if rec.get("shops") else [],
            "shops_by_day": rec.get("shops"),
        }
    except Exception as exc:
        return {"path": path, "error": repr(exc)}


def main():
    argv = sys.argv[1:]
    workers = 3
    if "--workers" in argv:
        k = argv.index("--workers")
        workers = int(argv[k + 1])
        del argv[k:k + 2]
    src, out = argv[0], argv[1]
    done_eps = set()
    if os.path.exists(out):
        with open(out, encoding="utf-8") as fh:
            for line in fh:
                try:
                    done_eps.add(json.loads(line).get("episode"))
                except ValueError:
                    pass
    paths = [os.path.join(src, f) for f in sorted(os.listdir(src)) if f.endswith(".json.gz")
             and not f.startswith("_") and int(f.split(".")[0]) not in done_eps]
    t0 = time.time()
    n_ok = n_bad = 0
    with ProcessPoolExecutor(max_workers=workers) as pool, open(out, "a", encoding="utf-8") as fh:
        futures = [pool.submit(analyse, p) for p in paths]
        for i, fut in enumerate(as_completed(futures), 1):
            row = fut.result()
            fh.write(json.dumps(row) + "\n")
            fh.flush()
            if row.get("verified"):
                n_ok += 1
            else:
                n_bad += 1
            if i % 25 == 0 or i == len(paths):
                print("  %d/%d  %.0fs  verified %d  not %d" % (i, len(paths), time.time() - t0,
                                                               n_ok, n_bad), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
