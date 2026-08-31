#!/usr/bin/env python3
"""Grade the opponent-aware hold policy against the unmodified route.

Three arms, and the middle one is the point:

* `baseline`   -- `agent_route` untouched
* `hold_never` -- the identical policy machinery with a rise factor no price can reach, so
                  it can never fire. This is P-3's control, and it exists because P-3's own
                  control is what proved the damage there was the holding *decision* and not
                  the code around it. If `hold_never` does not reproduce `baseline`, nothing
                  else on the table can be read.
* `hold`       -- the policy

Scored on the calibrated opponent panel (mirror + v48), both seats, margin as the headline.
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
sys.path.insert(0, HERE)

import bench_field as BF                      # noqa: E402
from hold_policy import control_text, override_text   # noqa: E402

PANEL = (("mirror", os.path.join(REPO, "agent_route", "main.py")),
         ("v48", os.path.join(REPO, "agent_v48", "main.py")))
SEEDS = (7000, 7003, 11, 16, 42, 3, 101, 555)


def play(candidate, opponent, seed, seat):
    order = [candidate, opponent] if seat == 0 else [opponent, candidate]
    env = make("kaggriculture", configuration={"seed": seed}, debug=False)
    env.run(order)
    return (env.steps[-1][seat]["reward"] or 0.0,
            env.steps[-1][1 - seat]["reward"] or 0.0)


def preflight(path):
    """Run the policy once on a real observation and let any exception escape.

    The wrapper ships with `try/except -> base action`, which is right for a submission and
    wrong for a bench: a half-applied edit once left `_HOLD_INFLOW_MAX` referenced but
    undefined, so every call raised, every call fell back to the base action, and the arm
    scored *exactly* baseline -- indistinguishable from "the policy had no effect". This
    gate makes that failure loud.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location("preflight_mod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "_hold_should_defer"):
        return                                  # baseline arm has no policy
    env = make("kaggriculture", configuration={"seed": 7000}, debug=False)
    env.reset(2)
    for turn in range(13 * 24):                 # step into the policy's day window
        env.step([{"farmer": ["PASS"], "hands": [], "market": []}] * 2)
    obs = env.steps[-1][0]["observation"]
    mod._hold_should_defer(obs)                 # any exception here is the point


def main():
    workdir = tempfile.mkdtemp(prefix="hold_")
    arms = {"baseline": BF.build("baseline", "", workdir),
            "hold_never": BF.build("hold_never", control_text(), workdir),
            "hold": BF.build("hold", override_text(), workdir)}
    for name, path in arms.items():
        BF.verify_entry_point(path, name)
        preflight(path)
    print("preflight: every arm's policy runs without raising\n")

    print(f"seeds {SEEDS} x 2 seats x {len(PANEL)} opponents "
          f"= {len(SEEDS) * 2 * len(PANEL)} episodes per arm\n")
    print(f"{'arm':<12}{'our bank':>11}{'opp bank':>11}{'margin':>11}{'W-L-T':>11}")
    print("-" * 56)
    results = {}
    for name, path in arms.items():
        rows = [play(path, opp, s, seat)
                for _, opp in PANEL for s in SEEDS for seat in (0, 1)]
        margins = [a - b for a, b in rows]
        w = sum(1 for m in margins if m > 0)
        loss = sum(1 for m in margins if m < 0)
        results[name] = (st.median([a for a, _ in rows]), st.median(margins), margins)
        print(f"{name:<12}{st.median([a for a, _ in rows]):>11,.0f}"
              f"{st.median([b for _, b in rows]):>11,.0f}{st.median(margins):>+11,.0f}"
              f"{f'{w}-{loss}-{len(margins) - w - loss}':>11}")

    base_m = results["baseline"][2]
    never_m = results["hold_never"][2]
    identical = all(abs(a - b) < 1e-6 for a, b in zip(base_m, never_m))
    print(f"\ncontrol: hold_never {'reproduces' if identical else 'DOES NOT reproduce'} "
          f"baseline episode-for-episode")
    if not identical:
        print("  => the machinery itself moves the game; the `hold` row cannot be read.")
        return 1
    delta = st.median([h - b for h, b in zip(results["hold"][2], base_m)])
    print(f"policy effect vs baseline, paired by episode: {delta:+,.0f} median margin")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
