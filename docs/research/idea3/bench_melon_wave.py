#!/usr/bin/env python3
"""Cut the second melon wave from the recorded route, and measure it honestly.

**This edits a recorded route, which CLAUDE.md rule 10 forbids and the user explicitly
waived.** The waiver does not make the eight prior failures go away, so the experiment is
built to catch their shape: every one of them changed one term and broke a dependent one
somewhere else, and the damage showed up in health metrics (`alost` 8 -> 78 in W-B.1), not
in the money column. Health is therefore reported next to margin, not after it.

**Why this target.** `findings.md` measured that we plant 20 melon tiles and sell ~120 units
into a sink of roughly **70 units per season** -- melon has no shop demand at all, only the
town centre. Reading the table shows the 20 arrive in two waves:

* **day 0**: 12 plantings (turns 8-20), seeds bought at turn 0
* **days 6-7**: 8 plantings (turns 162-190), seeds bought on days 5-6

At about 6 units per tile the **first wave alone is ~72 units** -- the entire season's
absorption. The second wave lands in a market its own predecessor has already saturated.

**Why this edit is unusually safe as route edits go.** Hands are driven by *relative* moves
(`WEST`, `NORTH`), not coordinates, and `PLANT` does not move a hand. Replacing a
`["PLANT","MELON"]` with `["PASS"]` therefore leaves every later position in the
choreography byte-identical; only the tile stays empty, and the later `WATER`/`HARVEST` on
it become no-ops in place. Melon is not feed, so the feed chain is untouched.

Arms:

* `baseline`      -- unmodified
* `cut_wave2`     -- drop the 8 day-6/7 plantings **and** their 8 seed purchases
* `cut_plants_only` -- drop the plantings, keep the seeds, so the $640 of seed saving can be
  separated from the effect of not planting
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

#: The second wave, read off the table.
WAVE2_TURNS = (162, 165, 179, 182, 184, 187, 189, 190)
#: Melon seed purchases that fund it -- (turn, count), days 5-6.
WAVE2_SEEDS = ((121, 2), (122, 1), (145, 1), (148, 2), (149, 1), (151, 1))

PANEL = (("mirror", os.path.join(REPO, "agent_route", "main.py")),
         ("v48", os.path.join(REPO, "agent_v48", "main.py")))
SEEDS = (7000, 7003, 11, 16, 42, 3, 101, 555)


def override(drop_seeds):
    """Mutate the decoded tables in place. Defines no callable, so the entry point stands.

    `get_last_callable` picks the last callable by insertion order, so an override that
    defines a helper function would silently become the agent. This one uses only loops.
    """
    return f'''
# --- idea 3: cut the second melon wave (rule 10 waived by the user) ---
_MELON_WAVE2_TURNS = {WAVE2_TURNS!r}
_MELON_WAVE2_SEEDS = {WAVE2_SEEDS!r}
_MELON_DROP_SEEDS = {drop_seeds!r}

for _tbl in (_E279_LOW_ACTIONS, _E279_HIGH_ACTIONS):
    for _t in _MELON_WAVE2_TURNS:
        _step = _tbl[_t]
        _f = _step.get("farmer")
        if _f and len(_f) > 1 and _f[0] == "PLANT" and _f[1] == "MELON":
            _step["farmer"] = ["PASS"]
        _hs = _step.get("hands") or []
        for _i, _h in enumerate(_hs):
            if _h and len(_h) > 1 and _h[0] == "PLANT" and _h[1] == "MELON":
                _hs[_i] = ["PASS"]
    if _MELON_DROP_SEEDS:
        for _t, _n in _MELON_WAVE2_SEEDS:
            _orders = _tbl[_t].get("market") or []
            _tbl[_t]["market"] = [
                _o for _o in _orders
                if not (isinstance(_o, list) and len(_o) > 1
                        and _o[0] == "BUY_SEED" and _o[1] == "MELON")
            ]
'''


def play(path, opponent, seed, seat):
    order = [path, opponent] if seat == 0 else [opponent, path]
    env = make("kaggriculture", configuration={"seed": seed}, debug=False)
    env.run(order)
    # The telemetry predicates compare CONSECUTIVE farm states, so walk the episode with
    # them rather than handing them the whole step list -- they are reused verbatim
    # because a hand-rolled PLANT->WEED diff has disagreed with them before.
    plost = alost = 0
    prev = None
    for turn, step in enumerate(env.steps):
        farm = step[0]["observation"]["farms"][seat]
        if prev is not None:
            plost += _count_plants_lost(prev, farm, turn % 24 == 0)
            alost += _count_animals_lost(prev, farm)
        prev = farm
    return {
        "ours": env.steps[-1][seat]["reward"] or 0.0,
        "theirs": env.steps[-1][1 - seat]["reward"] or 0.0,
        "plost": plost,
        "alost": alost,
    }


def main():
    workdir = tempfile.mkdtemp(prefix="melon_")
    arms = {
        "baseline": BF.build("baseline", "", workdir),
        "cut_wave2": BF.build("cut_wave2", override(True), workdir),
        "cut_plants_only": BF.build("cut_plants_only", override(False), workdir),
    }
    for name, path in arms.items():
        BF.verify_entry_point(path, name)

    # Preflight: the edit must actually change the table, or the arms are meaningless.
    import importlib.util
    counts = {}
    for name, path in arms.items():
        spec = importlib.util.spec_from_file_location(f"m_{name}", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        melons = sum(1 for step in mod._E279_LOW_ACTIONS
                     for a in [step.get("farmer")] + list(step.get("hands") or [])
                     if a and len(a) > 1 and a[0] == "PLANT" and a[1] == "MELON")
        counts[name] = melons
    print("melon PLANT actions in the LOW table:", counts)
    if counts["baseline"] == counts["cut_wave2"]:
        print("  !! the edit changed nothing -- stop, the arms are identical")
        return 1
    print()

    head = (f"{'arm':<18}{'our bank':>11}{'opp bank':>11}{'margin':>11}"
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
        print(f"{name:<18}{st.median([r['ours'] for r in rows]):>11,.0f}"
              f"{st.median([r['theirs'] for r in rows]):>11,.0f}"
              f"{st.median(margins):>+11,.0f}"
              f"{f'{w}-{loss}-{len(margins)-w-loss}':>10}"
              f"{st.median([r['plost'] for r in rows]):>8.0f}"
              f"{st.median([r['alost'] for r in rows]):>8.0f}")

    base = results["baseline"]
    for name in ("cut_wave2", "cut_plants_only"):
        delta = st.median([a - b for a, b in zip(results[name], base)])
        print(f"\n{name} vs baseline, paired by episode: {delta:+,.0f} median margin")
    print("\nHealth columns are the point: the eight edits rule 10 was written from all")
    print("broke a dependent term and showed it in plost/alost, not in the money column.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
