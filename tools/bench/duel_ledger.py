#!/usr/bin/env python3
"""Play one closed-loop duel and print both seats' exact ledgers side by side (resim_ledger).

    python duel_ledger.py <agent A .py> <agent B .py> --seed 4001
"""
import argparse
import copy
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tools", "replay"))
sys.path.insert(0, os.path.join(REPO, "tools", "bench"))
PASS = {"farmer": ["PASS"], "hands": [], "market": []}


def record(pa, pb, seed):
    import agent2_kpi as K
    from kaggle_environments import make
    from kaggle_environments.envs.kaggriculture import kaggriculture as kg
    env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": int(seed)})
    env.reset(2)
    st = env.state
    ags = [K._load(pa), K._load(pb)]
    acts, money = [[None, None]], [[3000.0, 3000.0]]
    for step in range(719):
        for s in st:
            s.observation.step = step
        a = []
        for i in (0, 1):
            try:
                x = ags[i](copy.deepcopy(st[i].observation), env.configuration)
            except Exception:
                x = PASS
            a.append(copy.deepcopy(x) if isinstance(x, dict) else copy.deepcopy(PASS))
        for i in (0, 1):
            st[i].action = a[i]
        kg.interpreter(st, env)
        acts.append(a)
        money.append([float(st[0].observation.farms[i]["money"]) for i in (0, 1)])
    return {"episode": seed, "teams": [os.path.basename(pa), os.path.basename(pb)], "seed": seed,
            "configuration": {"episodeSteps": 720},
            "rewards": [float(st[i].reward or 0) for i in (0, 1)], "actions": acts, "money": money}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--seed", type=int, default=4001)
    args = ap.parse_args()
    import resim_ledger as rl
    rec = record(args.a, args.b, args.seed)
    ctx, ver = rl.resimulate(rec)
    s = rl.summarize(ctx)
    print("rewards", rec["rewards"], "verified", ver["verified"])
    print("%-11s %9s %9s %7s %7s %7s %7s %8s %8s" % ("item", "rev A", "rev B", "sold A", "sold B", "harv A", "harv B", "$/u A", "$/u B"))
    for item in rl.PRODUCTS:
        ra, rb = s[0]["sell_rev"].get(item, 0), s[1]["sell_rev"].get(item, 0)
        ua, ub = s[0]["sell_units"].get(item, 0), s[1]["sell_units"].get(item, 0)
        ha, hb = s[0]["harvest"].get(item, 0), s[1]["harvest"].get(item, 0)
        if ra or rb or ha or hb:
            print("%-11s %9.0f %9.0f %7d %7d %7d %7d %8.1f %8.1f" % (item, ra, rb, ua, ub, ha, hb,
                                                                    ra / ua if ua else 0, rb / ub if ub else 0))
    for i in (0, 1):
        x = s[i]
        print("seat %d: revenue %.0f  buys %.0f %s  hires %.0f (%d)  land %.0f" % (
            i, sum(x["sell_rev"].values()), sum(x["buy_cost"].values()),
            {k: round(v) for k, v in sorted(x["buy_cost"].items(), key=lambda kv: -kv[1])[:5]},
            x["hire_cost"], x["hires"], x["land_cost"]))
    plantings = [{}, {}]
    for step, seat, crop in ctx.plantings:
        plantings[seat][crop] = plantings[seat].get(crop, 0) + 1
    print("plantings A", plantings[0], " B", plantings[1])
    for d, c in ctx.census:
        if d in (2, 5, 8, 11, 14, 17, 20, 23, 26, 29):
            print("day %2d  A: money %7.0f plants %-3d animals %-2d empty %-2d quads %d | B: money %7.0f plants %-3d animals %-2d empty %-2d quads %d" % (
                d, c[0]["money"], sum(c[0]["plants"].values()), sum(c[0]["animals"].values()), c[0]["empty"], c[0]["quadrants"],
                c[1]["money"], sum(c[1]["plants"].values()), sum(c[1]["animals"].values()), c[1]["empty"], c[1]["quadrants"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
