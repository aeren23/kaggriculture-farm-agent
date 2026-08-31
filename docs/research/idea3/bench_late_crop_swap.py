#!/usr/bin/env python3
"""Divert the post-classification strawberry wave to another crop, and measure it.

The user's point, and it is a gap in what I explored: every lever I built acted on WHEN we
sell. None acted on WHAT we grow in response to the opponent -- and I closed that axis early
on the grounds that the portfolio is committed on day 1. Reading the table shows that is
wrong. **23 of our 34 strawberry plantings happen on or after day 11**, funded by a single
`BUY_SEED STRAWBERRY x23` at turn 264 -- three days after the opponent is 99% classifiable.
That is 68% of our strawberry acreage, still open at decision time.

This measures the unconditional version first. If diverting always loses, a conditional
version can only help inside the subset where it fires; if it wins, conditioning is the next
question. Either way the crop identity has to be priced before the trigger is designed.

Candidate destinations and why:

* **TOMATO** -- nobody in the field plants it (0 for us and all three top teams), so its
  inventory only drains. Measured: it reaches just **219 units below I0 by day 29 and $88**,
  because the `hinge` curve stays flat until ~300 below. Not the deep-scarcity pool it looks
  like, but uncontested.
* **WHEAT** -- un-crashable (`log`, `above_target` 0.20). Ryo Hasegawa, the highest bank of
  the top three, plants 160 wheat and 0 carrot.
* **CARROT** -- 842 units of headroom, and Crop Dusta plants 18.

Seed prices differ, so each arm also changes spend: strawberry 100, tomato 50, carrot 20,
wheat 10. That is part of the effect, not a confound to remove -- it is what the swap costs.

Health (`plost`/`alost`) is reported beside margin because that is where every rule-10
failure has shown up.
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

FIRST_TURN = 264          # start of day 11, where the late wave and its seed order sit
PANEL = (("mirror", os.path.join(REPO, "agent_route", "main.py")),
         ("v48", os.path.join(REPO, "agent_v48", "main.py")))
SEEDS = (7000, 7003, 11, 16, 42, 3, 101, 555)


def override(crop):
    """Rewrite late STRAWBERRY plantings and their seed order to `crop`.

    Defines no callable, so `get_last_callable` still resolves to the real entry point --
    a helper function here would silently become the agent.
    """
    return f'''
# --- idea 3b: divert the post-classification strawberry wave to {crop} ---
_SWAP_FROM_TURN = {FIRST_TURN}
_SWAP_CROP = "{crop}"

for _tbl in (_E279_LOW_ACTIONS, _E279_HIGH_ACTIONS):
    for _t in range(_SWAP_FROM_TURN, len(_tbl)):
        _step = _tbl[_t]
        _f = _step.get("farmer")
        if _f and len(_f) > 1 and _f[0] == "PLANT" and _f[1] == "STRAWBERRY":
            _step["farmer"] = ["PLANT", _SWAP_CROP]
        _hs = _step.get("hands") or []
        for _i, _h in enumerate(_hs):
            if _h and len(_h) > 1 and _h[0] == "PLANT" and _h[1] == "STRAWBERRY":
                _hs[_i] = ["PLANT", _SWAP_CROP]
        _orders = _step.get("market") or []
        for _j, _o in enumerate(_orders):
            if isinstance(_o, list) and len(_o) > 1 and _o[0] == "BUY_SEED" \
                    and _o[1] == "STRAWBERRY":
                _orders[_j] = ["BUY_SEED", _SWAP_CROP] + list(_o[2:])
'''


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
    workdir = tempfile.mkdtemp(prefix="swap_")
    arms = {"baseline": BF.build("baseline", "", workdir)}
    for crop in ("TOMATO", "WHEAT", "CARROT"):
        arms[f"late_{crop.lower()}"] = BF.build(f"late_{crop.lower()}",
                                                override(crop), workdir)
    for name, path in arms.items():
        BF.verify_entry_point(path, name)

    import importlib.util
    print("late-wave crop counts in the LOW table (turns >= 264):")
    for name, path in arms.items():
        spec = importlib.util.spec_from_file_location(f"m_{name}", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        counts = {}
        for step in mod._E279_LOW_ACTIONS[FIRST_TURN:]:
            for a in [step.get("farmer")] + list(step.get("hands") or []):
                if a and len(a) > 1 and a[0] == "PLANT":
                    counts[a[1]] = counts.get(a[1], 0) + 1
        print(f"   {name:<16}{counts}")
    print()

    head = (f"{'arm':<16}{'our bank':>11}{'opp bank':>11}{'margin':>11}"
            f"{'W-L-T':>10}{'plost':>8}{'alost':>8}")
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
        print(f"{name:<16}{st.median([r['ours'] for r in rows]):>11,.0f}"
              f"{st.median([r['theirs'] for r in rows]):>11,.0f}"
              f"{st.median(margins):>+11,.0f}"
              f"{f'{w}-{loss}-{len(margins)-w-loss}':>10}"
              f"{st.median([r['plost'] for r in rows]):>8.0f}"
              f"{st.median([r['alost'] for r in rows]):>8.0f}")

    base = results["baseline"]
    print()
    for name in arms:
        if name == "baseline":
            continue
        delta = st.median([a - b for a, b in zip(results[name], base)])
        print(f"{name} vs baseline, paired by episode: {delta:+,.0f} median margin")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
