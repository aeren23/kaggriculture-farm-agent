#!/usr/bin/env python3
"""Exact per-unit money ledger for both seats, by re-simulating a replay through the engine.

`money_ledger.py` reads money deltas and has to *apportion* any step that sells more than one
product (it says so in its `exact%` column). That apportionment is by ordered quantity, and the
current lineage issues blanket orders, so on a multi-product step the split is a guess. This tool
removes the guess: a replay records the episode seed (`info.seed`) and both seats' full action
streams, so the episode can be replayed through the real `interpreter()` and every committed
market unit observed directly -- item, price, queue slot, seat.

**The whole tool is worthless unless the re-simulation is the same episode**, so every step's
money for both seats is compared against the replay and the first mismatch is reported. A ledger
from a run that did not match is flagged `verified: False` and must not be used.

Two entry points:

    python resim_ledger.py compact <replay.json> <out.json.gz>   # 30 MB replay -> ~0.3 MB
    python resim_ledger.py ledger  <compact.json.gz> [...]        # print both seats' ledgers

`compact` keeps exactly what re-simulation needs (configuration, seed, both action streams) plus
the per-step money trace used to verify it. Everything else in a replay -- the full observation at
every step -- is reconstructed by the engine, which is why a 30 MB file compacts ~100x.

Instrumentation is by wrapping engine functions, not copying them, so it cannot drift from the
installed engine: `_process_market` (to know we are inside the market phase), `_refresh_prices`
(called once at the end of each queue slot -> slot index), `_commit_unit` (every unit bought or
sold), `_do_hire`/`_do_buy_land` (atomic orders), and `_apply_unit_action` (harvest yield).
"""
import copy
import gzip
import json
import os
import sys
from collections import defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from kaggle_environments import make                                     # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg   # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

PRODUCTS = list(kg.PRODUCTS)
EPISODE_STEPS = 720
LATE_SPLIT = 400          # step16 §9/§10's split point: 90% of the top band's margin is made after it
PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


# --------------------------------------------------------------------------------------------
# compaction
# --------------------------------------------------------------------------------------------

def compact(replay):
    """Keep what re-simulation needs, plus the money trace that verifies it."""
    steps = replay["steps"]
    info = replay.get("info") or {}
    cfg = dict(replay.get("configuration") or {})
    return {
        "episode": info.get("EpisodeId"),
        "teams": info.get("TeamNames"),
        "seed": info.get("seed"),
        "configuration": cfg,
        "module_version": replay.get("module_version"),
        "rewards": replay.get("rewards"),
        "actions": [[(s[i].get("action") if isinstance(s[i].get("action"), dict) else None)
                     for i in (0, 1)] for s in steps],
        "money": [[float(s[0]["observation"]["farms"][i]["money"]) for i in (0, 1)]
                  if s[0]["observation"].get("farms") else None for s in steps],
        "shops": [list((s[0]["observation"].get("town") or {}).get("unlocked_shops") or [])
                  for s in steps[::24]],
    }


def load_compact(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def save_compact(record, path):
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump(record, fh, separators=(",", ":"))


# --------------------------------------------------------------------------------------------
# instrumented re-simulation
# --------------------------------------------------------------------------------------------

class _Ctx:
    """Mutable recording context shared by the wrappers for one re-simulation."""

    def __init__(self):
        self.step = -1
        self.in_market = False
        self.slot = 0
        self.farms = None
        self.privates = None
        self.units = []        # (step, seat, slot, op, item, price)
        self.atomic = []       # (step, seat, op, cost)
        self.harvest = []      # (step, seat, item, units)
        self.plantings = []    # (step, seat, crop)
        self.census = []       # end of each day: (day, seat, {plants by crop, animals, weeds, ...})

    def seat_of_farm(self, farm):
        for i, f in enumerate(self.farms):
            if f is farm:
                return i
        return -1

    def seat_of_private(self, private):
        for i, p in enumerate(self.privates):
            if p is private:
                return i
        return -1


_CTX = None
_ORIG = {}


def _install():
    """Wrap the engine functions once; each wrapper records into the current _CTX."""
    if _ORIG:
        return
    for name in ("_process_market", "_refresh_prices", "_commit_unit", "_do_hire",
                 "_do_buy_land", "_apply_unit_action"):
        _ORIG[name] = getattr(kg, name)

    # Every wrapper is transparent when no re-simulation is recording (_CTX is None): the
    # wrappers stay installed in the engine module for the life of the process, and the same
    # process may later run an ordinary episode (the seat-replay bench does exactly that).
    def process_market(state, env):
        ctx = _CTX
        if ctx is None:
            return _ORIG["_process_market"](state, env)
        ctx.in_market, ctx.slot = True, 0
        try:
            return _ORIG["_process_market"](state, env)
        finally:
            ctx.in_market = False

    def refresh_prices(market):
        out = _ORIG["_refresh_prices"](market)
        if _CTX is not None and _CTX.in_market:
            _CTX.slot += 1          # the engine refreshes once at the end of every queue slot
        return out

    def commit_unit(op, item, price, farm, private, market, shed_capacity=100):
        ok = _ORIG["_commit_unit"](op, item, price, farm, private, market, shed_capacity)
        if ok and _CTX is not None:
            _CTX.units.append((_CTX.step, _CTX.seat_of_farm(farm), _CTX.slot, op, item, price))
        return ok

    def do_hire(farm, private, board_size, mult=kg.FARM_HAND_COST_MULT):
        before = farm["money"]
        out = _ORIG["_do_hire"](farm, private, board_size, mult)
        if _CTX is not None and farm["money"] != before:
            _CTX.atomic.append((_CTX.step, _CTX.seat_of_farm(farm), "HIRE", before - farm["money"]))
        return out

    def do_buy_land(farm, board_size):
        before = farm["money"]
        out = _ORIG["_do_buy_land"](farm, board_size)
        if _CTX is not None and farm["money"] != before:
            _CTX.atomic.append((_CTX.step, _CTX.seat_of_farm(farm), "BUY_LAND", before - farm["money"]))
        return out

    def apply_unit_action(farm, private, idx, action, *args, **kwargs):
        op = action[0] if isinstance(action, list) and action else None
        if op == "PLANT" and _CTX is not None:
            pos = kg._farmer_position(farm, idx)
            before = farm["tiles"][pos[1]][pos[0]] if pos is not None else "?"
            out = _ORIG["_apply_unit_action"](farm, private, idx, action, *args, **kwargs)
            if pos is not None and before is None:
                after = farm["tiles"][pos[1]][pos[0]]
                if isinstance(after, dict) and after.get("kind") == "PLANT":
                    _CTX.plantings.append((_CTX.step, _CTX.seat_of_farm(farm), after["crop"]))
            return out
        if op in ("HARVEST", "COLLECT_FERTILIZER") and _CTX is not None:
            inv = private["inventories"][idx] if idx < len(private["inventories"]) else {}
            before = dict(inv)
            out = _ORIG["_apply_unit_action"](farm, private, idx, action, *args, **kwargs)
            inv = private["inventories"][idx] if idx < len(private["inventories"]) else {}
            seat = _CTX.seat_of_private(private)
            for item, n in inv.items():
                gained = n - before.get(item, 0)
                if gained > 0:
                    _CTX.harvest.append((_CTX.step, seat, item, gained))
            return out
        return _ORIG["_apply_unit_action"](farm, private, idx, action, *args, **kwargs)

    kg._process_market = process_market
    kg._refresh_prices = refresh_prices
    kg._commit_unit = commit_unit
    kg._do_hire = do_hire
    kg._do_buy_land = do_buy_land
    kg._apply_unit_action = apply_unit_action


def _census(state):
    """Both seats' board at a day boundary: what is standing, alive and unlocked."""
    out = []
    for i, farm in enumerate(state[0].observation.farms):
        plants, animals = defaultdict(int), defaultdict(int)
        weeds = empty = structures = 0
        for row in farm["tiles"]:
            for tile in row:
                if tile is None:
                    empty += 1
                elif isinstance(tile, dict):
                    kind = tile.get("kind")
                    if kind == "PLANT":
                        plants[tile["crop"]] += 1
                    elif kind == "WEED":
                        weeds += 1
                    elif "animal" in tile:
                        animals[tile["animal"]] += 1
                    else:
                        structures += 1
        shed = state[i].observation.private["shed"]
        out.append({"plants": dict(plants), "animals": dict(animals), "weeds": weeds,
                    "empty": empty, "empty_structures": structures,
                    "quadrants": len(farm["unlocked_quadrants"]),
                    "money": float(farm["money"]), "shed_total": int(sum(shed.values()))})
    return out


def resimulate(rec, override_actions=None, pin_shops=False):
    """Replay `rec` through the engine; return (ctx, verification dict).

    `override_actions`, if given, is a callable (step, seat, action) -> action used to run a
    counterfactual. A counterfactual is open-loop: the other seat's recorded actions do not react.

    `pin_shops` resets the town to the recorded shop list after every day-end, as the seat-replay
    bench does; it is needed to re-simulate a seat-replay episode, whose town was pinned.
    """
    global _CTX
    _install()
    orig_eod = kg._end_of_day
    if pin_shops and rec.get("shops"):
        shops = rec["shops"]

        def pinned_eod(state, env, day):
            orig_eod(state, env, day)
            if day + 1 < len(shops):
                state[0].observation.town["unlocked_shops"] = list(shops[day + 1])
        kg._end_of_day = pinned_eod
    try:
        return _resimulate(rec, override_actions)
    finally:
        kg._end_of_day = orig_eod


def _resimulate(rec, override_actions):
    global _CTX
    cfg = {k: v for k, v in rec["configuration"].items() if k != "seed"}
    cfg["seed"] = int(rec["seed"])
    env = make("kaggriculture", configuration=cfg)
    env.reset(2)
    state = env.state
    ctx = _Ctx()
    _CTX = ctx
    actions = rec["actions"]
    money = rec.get("money") or []
    first_mismatch = None
    n = len(actions)
    try:
        for step in range(EPISODE_STEPS - 1):
            if step + 1 >= n:
                break
            ctx.step = step
            ctx.farms = state[0].observation.farms
            ctx.privates = [s.observation.private for s in state]
            state[0].observation.step = step
            for i in (0, 1):
                a = actions[step + 1][i]
                a = copy.deepcopy(a) if isinstance(a, dict) else copy.deepcopy(PASS_ACTION)
                if override_actions is not None:
                    a = override_actions(step, i, a)
                state[i].action = a
            kg.interpreter(state, env)
            if (step + 1) % 24 == 0 or step == EPISODE_STEPS - 2:
                ctx.census.append((step // 24, _census(state)))
            if override_actions is None and step + 1 < len(money) and money[step + 1]:
                got = [float(state[0].observation.farms[i]["money"]) for i in (0, 1)]
                want = money[step + 1]
                if first_mismatch is None and any(abs(g - w) > 0.5 for g, w in zip(got, want)):
                    first_mismatch = {"step": step, "got": got, "want": want}
            if env.done:
                break
    finally:
        _CTX = None
    final = [float(state[0].observation.farms[i]["money"]) for i in (0, 1)]
    rewards = rec.get("rewards") or [None, None]
    verified = (first_mismatch is None and rewards[0] is not None
                and all(abs(f - float(r)) < 0.5 for f, r in zip(final, rewards)))
    return ctx, {"verified": verified, "final": final, "rewards": rewards,
                 "first_mismatch": first_mismatch, "state": state}


# --------------------------------------------------------------------------------------------
# aggregation
# --------------------------------------------------------------------------------------------

def summarize(ctx, split=LATE_SPLIT):
    """Per-seat totals: sells, buys, hires, land, harvest -- each split early/late at `split`."""
    out = []
    for seat in (0, 1):
        s = {"sell_rev": defaultdict(float), "sell_units": defaultdict(int),
             "sell_rev_late": defaultdict(float), "sell_units_late": defaultdict(int),
             "buy_cost": defaultdict(float), "buy_units": defaultdict(int),
             "harvest": defaultdict(int), "harvest_late": defaultdict(int),
             "hire_cost": 0.0, "land_cost": 0.0, "hires": 0}
        out.append(s)
    for step, seat, slot, op, item, price in ctx.units:
        if seat < 0:
            continue
        s = out[seat]
        if op == "SELL":
            s["sell_rev"][item] += price
            s["sell_units"][item] += 1
            if step >= split:
                s["sell_rev_late"][item] += price
                s["sell_units_late"][item] += 1
        else:
            s["buy_cost"][op + ":" + item] += price
            s["buy_units"][op + ":" + item] += 1
    for step, seat, op, cost in ctx.atomic:
        if seat < 0:
            continue
        if op == "HIRE":
            out[seat]["hire_cost"] += cost
            out[seat]["hires"] += 1
        else:
            out[seat]["land_cost"] += cost
    for step, seat, item, units in ctx.harvest:
        if seat < 0:
            continue
        out[seat]["harvest"][item] += units
        if step >= split:
            out[seat]["harvest_late"][item] += units
    return out


def contested_sales(ctx):
    """Steps where both seats sold the same item: who sold first, by queue slot?

    Within a slot the engine is lockstep (both seats quoted the same price per unit), so
    same-slot selling is symmetric; an earlier slot sells ALL its units before the later one.
    Returns per item: [seat0 earlier, seat1 earlier, same slot] counts and the price gap.
    """
    first = {}
    for step, seat, slot, op, item, price in ctx.units:
        if op != "SELL" or seat < 0:
            continue
        key = (step, item, seat)
        if key not in first:
            first[key] = slot
    tally = defaultdict(lambda: [0, 0, 0])
    for (step, item, seat), slot in first.items():
        if seat != 0:
            continue
        other = first.get((step, item, 1))
        if other is None:
            continue
        if slot < other:
            tally[item][0] += 1
        elif other < slot:
            tally[item][1] += 1
        else:
            tally[item][2] += 1
    return dict(tally)


def _fmt(x):
    return format(x, ",.0f")


def print_ledger(rec, ctx, ver):
    teams = rec.get("teams") or ["seat0", "seat1"]
    summ = summarize(ctx)
    print("\n=== episode %s   %s vs %s   rewards %s   verified=%s"
          % (rec.get("episode"), teams[0], teams[1], ver["rewards"], ver["verified"]))
    if ver["first_mismatch"]:
        print("    FIRST MISMATCH:", ver["first_mismatch"])
    print("    %-12s %12s %12s %8s %8s %12s %12s" % ("item", "rev0", "rev1", "u0", "u1",
                                                   "late rev0", "late rev1"))
    for item in PRODUCTS:
        r0, r1 = summ[0]["sell_rev"][item], summ[1]["sell_rev"][item]
        if not (r0 or r1):
            continue
        print("    %-12s %12s %12s %8d %8d %12s %12s"
              % (item, _fmt(r0), _fmt(r1), summ[0]["sell_units"][item], summ[1]["sell_units"][item],
                 _fmt(summ[0]["sell_rev_late"][item]), _fmt(summ[1]["sell_rev_late"][item])))
    for seat in (0, 1):
        s = summ[seat]
        print("    seat %d: sell %s  buys %s  hires %s (%d)  land %s  harvest %s"
              % (seat, _fmt(sum(s["sell_rev"].values())), _fmt(sum(s["buy_cost"].values())),
                 _fmt(s["hire_cost"]), s["hires"], _fmt(s["land_cost"]),
                 dict(sorted(s["harvest"].items()))))
    print("    contested same-step sales [seat0 first, seat1 first, same slot]:",
          contested_sales(ctx))


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    mode = sys.argv[1]
    if mode == "compact":
        with open(sys.argv[2], encoding="utf-8") as fh:
            replay = json.load(fh)
        save_compact(compact(replay), sys.argv[3])
        print("wrote", sys.argv[3])
        return 0
    if mode == "ledger":
        for path in sys.argv[2:]:
            rec = load_compact(path)
            ctx, ver = resimulate(rec)
            print_ledger(rec, ctx, ver)
        return 0
    raise SystemExit("mode must be compact or ledger")


if __name__ == "__main__":
    raise SystemExit(main())
