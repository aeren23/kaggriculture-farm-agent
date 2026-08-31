#!/usr/bin/env python3
"""Buy the fourth quadrant, and try to actually use it.

`supply-is-a-weapon.md` established the profitable direction: our supply of a contested good
earns us revenue *and* suppresses the opponent's in the same good, so every attempt to reduce
it lost. Producing more runs straight into the tile limit -- all four builds measured run
**3 quadrants** and spend exactly $3,000 on land.

Reading the tables shows the route family already answers this, and answers it badly:

    LOW  : BUY_LAND x2 (days 6, 11)     -> 3 quadrants, 187 plantings
    HIGH : BUY_LAND x3 (days 6, 11, 12) -> 4 quadrants, **189** plantings

**HIGH pays $4,000 for the fourth quadrant and plants two more tiles on it.** The land is not
the lever by itself; using it is.

Arms:

* `land4`       -- add the third `BUY_LAND` to LOW and nothing else, isolating the pure cost.
* `land4_plant` -- the same, plus a guard: when a unit would PASS while standing on an empty
  tile, plant WHEAT instead, funded by extra seed orders.

**The expected failure is rule 3, which is why `plost` is the first column to read.** A new
planting starts at `consecutive_unwatered = 1`, so a tile planted and then abandoned WEEDs on
the next day boundary. The crew is ~96% utilised in the planting window, which is exactly what
killed the strawberry expansion in `simulation-results-strawberry-portfolio.md`. If `plost`
climbs, the guard is manufacturing weeds rather than tiles.
"""
import os
import statistics as st
import sys
import tempfile

from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "docs", "research"))
import bench_field as BF  # noqa: E402

sys.path.insert(0, REPO)
from agent.telemetry import _count_animals_lost, _count_plants_lost  # noqa: E402

LAND_TURN = 288           # where HIGH buys its third parcel, day 12
PANEL = (("mirror", os.path.join(REPO, "agent_route", "main.py")),
         ("v48", os.path.join(REPO, "agent_v48", "main.py")))
SEEDS = (7000, 7003, 11, 16, 42, 3, 101, 555)

LAND_ONLY = """
# --- idea 3c: give LOW the fourth quadrant HIGH already buys ---
_FQ_LAND_TURN = %d
_fq_orders = _E279_LOW_ACTIONS[_FQ_LAND_TURN].get("market") or []
if not any(isinstance(_o, list) and _o and _o[0] == "BUY_LAND" for _o in _fq_orders):
    _E279_LOW_ACTIONS[_FQ_LAND_TURN]["market"] = list(_fq_orders) + [["BUY_LAND"]]
""" % LAND_TURN

#: Extra wheat seeds so the idle-hand planter has something to plant. Kept under the
#: 10-order market cap, which the queue probe showed binds on only 1.8% of turns anyway.
SEED_TOPUP = """
for _fq_t in range(300, 620, 8):
    _fq_o = _E279_LOW_ACTIONS[_fq_t].get("market") or []
    if len(_fq_o) < 9:
        _E279_LOW_ACTIONS[_fq_t]["market"] = list(_fq_o) + [["BUY_SEED", "WHEAT", 2]]
"""

#: The guard ADDS behaviour and never substitutes: it only ever rewrites a PASS.
#: `_FQ_ENTRY` is bound last on purpose -- `get_last_callable` returns the last callable by
#: insertion order, and rebinding an existing name does not move it, so without this alias
#: the harness would silently run the unwrapped agent.
PLANT_GUARD = """
_FQ_PLANTED = [0]
_FQ_BASE = kaggriculture_e283_agent


def kaggriculture_e283_agent(obs):
    action = _FQ_BASE(obs)
    try:
        _g = (lambda o, k, d=None: o.get(k, d) if isinstance(o, dict) else getattr(o, k, d))
        seat = int(_g(obs, "player", 0) or 0)
        farms = list(_g(obs, "farms", []) or [])
        if seat >= len(farms):
            return action
        farm = farms[seat]
        private = _g(obs, "private", {}) or {}
        seeds = (private.get("seeds") or {}) if isinstance(private, dict) else {}
        budget = int(seeds.get("WHEAT", 0) or 0)
        if budget <= 0:
            return action
        tiles = farm.get("tiles") or []
        acts = dict(action)
        hands = list(acts.get("hands") or [])
        # A unit IS its [x, y] position: `farm["farmer"]` is `[4, 4]`, not a dict with a
        # "position" key. The first version called `.get("position")` on that list, which
        # raises, and the guard's own `except Exception` swallowed it -- so the planter
        # never fired even once and the arm measured "4th quadrant + wasted seeds" rather
        # than "4th quadrant + idle-hand planting". Corrected 2026-08-31.
        units = [("farmer", farm.get("farmer"))]
        units += [(i, h) for i, h in enumerate(farm.get("hands") or [])]
        for key, pos in units:
            if budget <= 0:
                break
            if not isinstance(pos, (list, tuple)) or len(pos) < 2:
                continue
            x, y = int(pos[0]), int(pos[1])
            if not (0 <= y < len(tiles) and 0 <= x < len(tiles[y])):
                continue
            if tiles[y][x] is not None:
                continue
            if key == "farmer":
                if (acts.get("farmer") or ["PASS"])[0] == "PASS":
                    acts["farmer"] = ["PLANT", "WHEAT"]
                    budget -= 1
                    _FQ_PLANTED[0] += 1
            elif key < len(hands) and (hands[key] or ["PASS"])[0] == "PASS":
                hands[key] = ["PLANT", "WHEAT"]
                budget -= 1
                _FQ_PLANTED[0] += 1
        acts["hands"] = hands
        return acts
    except Exception:
        return action


_FQ_ENTRY = kaggriculture_e283_agent
"""


def play(path, opponent, seed, seat):
    order = [path, opponent] if seat == 0 else [opponent, path]
    env = make("kaggriculture", configuration={"seed": seed}, debug=False)
    env.run(order)
    plost = alost = 0
    prev = None
    for turn, step in enumerate(env.steps):
        farm = step[0]["observation"]["farms"][seat]
        if prev is not None:
            plost += _count_plants_lost(prev, farm, turn % 24 == 0)
            alost += _count_animals_lost(prev, farm)
        prev = farm
    return {"ours": env.steps[-1][seat]["reward"] or 0.0,
            "theirs": env.steps[-1][1 - seat]["reward"] or 0.0,
            "plost": plost, "alost": alost}


def main():
    workdir = tempfile.mkdtemp(prefix="fq_")
    arms = {
        "baseline": BF.build("baseline", "", workdir),
        "land4": BF.build("land4", LAND_ONLY, workdir),
        "land4_plant": BF.build("land4_plant",
                                LAND_ONLY + SEED_TOPUP + PLANT_GUARD, workdir),
    }
    for name, path in arms.items():
        BF.verify_entry_point(path, name)

    import importlib.util
    for name, path in arms.items():
        spec = importlib.util.spec_from_file_location("m_" + name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        lands = sum(1 for s in mod._E279_LOW_ACTIONS
                    for o in (s.get("market") or [])
                    if isinstance(o, list) and o and o[0] == "BUY_LAND")
        wrapped = hasattr(mod, "_FQ_BASE")
        print("   %-14s BUY_LAND in LOW: %d -> %d quadrants, guard=%s"
              % (name, lands, 1 + lands, wrapped))
    print()

    head = ("%-14s%11s%11s%11s%10s%8s%8s"
            % ("arm", "our bank", "opp bank", "margin", "W-L-T", "plost", "alost"))
    print(head)
    print("-" * len(head))
    results = {}
    for name, path in arms.items():
        rows = [play(path, opp, s, seat)
                for _, opp in PANEL for s in SEEDS for seat in (0, 1)]
        margins = [r["ours"] - r["theirs"] for r in rows]
        w = sum(1 for x in margins if x > 0)
        loss = sum(1 for x in margins if x < 0)
        results[name] = margins
        print("%-14s%11s%11s%11s%10s%8.0f%8.0f"
              % (name,
                 format(st.median([r["ours"] for r in rows]), ",.0f"),
                 format(st.median([r["theirs"] for r in rows]), ",.0f"),
                 format(st.median(margins), "+,.0f"),
                 "%d-%d-%d" % (w, loss, len(margins) - w - loss),
                 st.median([r["plost"] for r in rows]),
                 st.median([r["alost"] for r in rows])))

    base = results["baseline"]
    print()
    for name in arms:
        if name != "baseline":
            d = st.median([a - b for a, b in zip(results[name], base)])
            print("%s vs baseline, paired: %s median margin" % (name, format(d, "+,.0f")))
    print("\nRead plost first: a climbing plost means the guard is planting tiles nobody")
    print("waters, which rule 3 turns into weeds on the next day boundary.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
