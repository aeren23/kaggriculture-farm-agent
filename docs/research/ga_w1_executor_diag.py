#!/usr/bin/env python3
"""W-1: where does the island-GA reference executor lose its 4-6x?

W-0 measured the multiplier without explaining it: the same portfolio banks $167,582 under
our route's executor and $28,800-$40,864 under the library's
([`ga-w0-attribution-2026-08-31.md`](../analyzes/ga-w0-attribution-2026-08-31.md)). The
library's author says `executor.py` is "the MULTIPLIER on every schedule this search finds"
and recommends improving it. **Before rewriting 339 lines blind, measure where it loses.**

Both executors run **the same portfolio** and are instrumented identically, so the columns
are comparable rather than merely adjacent.

METHOD, reused verbatim from `probe_noops.py` rather than re-derived: the engine's own
`_apply_unit_action` is wrapped, and an action counts as a **silent no-op** when the farm and
private state are byte-identical before and after. Not a hand-rolled precondition checker --
this project has already been burned by a hand-rolled predicate disagreeing with the real
function, and a wrapper cannot drift from the engine because it *is* the engine. `PASS` is
excluded: it is a legal no-op, not a leak.

Our route's own figures, for the comparison: **0.3% silent no-ops** (34 of 12,494
unit-actions) and **92.4% CARE coverage**.
"""
import copy
import os
import statistics as st
import sys
import warnings
from collections import Counter

warnings.filterwarnings("ignore")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = os.path.join(REPO, "scratch", "ext", "kaggliculture-island-ga")
sys.path.insert(0, REPO)
sys.path.insert(0, LIB)

from kaggle_environments import make                              # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

sys.path.insert(0, os.path.join(REPO, "docs", "research"))
from ga_w0_attribution import ENCODINGS, OUR_BASE                 # noqa: E402

SEEDS = (7000, 7003, 11, 16)
SHIPPED = os.path.join(REPO, "agent_route", "main.py")
PASS_ACT = {"farmer": ["PASS"], "hands": [], "market": []}

_ORIG_APPLY = kg._apply_unit_action


class Probe:
    """Counts silent no-ops per op, and what an idle unit was standing on."""

    def __init__(self):
        self.ops = Counter()
        self.idle_tile = Counter()
        self.total_unit_actions = 0

    def install(self):
        probe = self

        def counting_apply(farm, private, idx, action, *a, **kw):
            op = (str(action[0]).upper()
                  if isinstance(action, (list, tuple)) and action else "")
            probe.total_unit_actions += 1
            if op in ("", "PASS"):
                probe.ops[("PASS", "idle")] += 1
                probe._note_idle(farm, private, idx)
                return _ORIG_APPLY(farm, private, idx, action, *a, **kw)
            before = (copy.deepcopy(farm), copy.deepcopy(private))
            out = _ORIG_APPLY(farm, private, idx, action, *a, **kw)
            changed = (farm != before[0] or private != before[1])
            probe.ops[(op, "ok" if changed else "NOOP")] += 1
            return out

        kg._apply_unit_action = counting_apply

    @staticmethod
    def uninstall():
        kg._apply_unit_action = _ORIG_APPLY

    def _note_idle(self, farm, private, idx):
        """What is under the unit that just did nothing?"""
        try:
            # A unit IS its [x, y] position -- `farm["farmer"]` is `[4, 4]`, not a dict.
            # Reading it as `unit.get("position")` raises on a list, and an enclosing
            # `except Exception` then swallows it, so the counter silently stays empty.
            # That exact mistake also silently disabled the idle-hand planter in
            # `bench_fourth_quadrant.py`; see that file's header.
            pos = farm["farmer"] if idx == 0 else (farm.get("hands") or [])[idx - 1]
            if not isinstance(pos, (list, tuple)) or len(pos) < 2:
                return
            x, y = int(pos[0]), int(pos[1])
            tiles = farm.get("tiles") or []
            if not (0 <= y < len(tiles) and 0 <= x < len(tiles[y])):
                return
            cell = tiles[y][x]
            if cell is None:
                self.idle_tile["empty (plantable)"] += 1
            elif not isinstance(cell, dict):
                self.idle_tile["other"] += 1
            elif cell.get("kind") == "PLANT":
                key = ("unwatered PLANT" if not cell.get("watered_today")
                       else "watered PLANT")
                self.idle_tile[key] += 1
            elif cell.get("animal"):
                key = ("uncared animal" if not cell.get("cared_today")
                       else "cared animal")
                self.idle_tile[key] += 1
            else:
                self.idle_tile[str(cell.get("kind"))] += 1
        except Exception:
            return


def health(steps, seat=0):
    """Plants lost to thirst and animals lost to hunger, via our own telemetry."""
    from agent.telemetry import _count_animals_lost, _count_plants_lost
    plost = alost = 0
    prev = None
    for turn, step in enumerate(steps):
        farm = step[0]["observation"]["farms"][seat]
        if prev is not None:
            plost += _count_plants_lost(prev, farm, turn % 24 == 0)
            alost += _count_animals_lost(prev, farm)
        prev = farm
    return plost, alost


def run_library(genome, seed, probe):
    """One episode of the library's executor vs idle, with the probe installed."""
    import json
    from islandga.compiler import compile_spec
    from islandga.evaluate import full_observation
    from islandga.executor import make_agent

    bp = compile_spec(json.loads(json.dumps(genome)))
    env = make("kaggriculture",
               configuration={"episodeSteps": 720, "seed": int(seed)})
    env.reset(2)
    agent = make_agent(bp)
    while not env.done:
        try:
            ours = agent(full_observation(env, 0))
        except Exception:
            ours = dict(PASS_ACT)
        env.step([ours, dict(PASS_ACT)])
    return float(env.state[0].reward or 0), env.steps


def run_ours(seed, probe):
    env = make("kaggriculture", configuration={"seed": int(seed)}, debug=False)
    env.run([SHIPPED, "pass"])
    return float(env.steps[-1][0]["reward"] or 0), env.steps


def report(label, probe, banks, healths):
    noop = sum(n for (op, kind), n in probe.ops.items() if kind == "NOOP")
    ok = sum(n for (op, kind), n in probe.ops.items() if kind == "ok")
    idle = sum(n for (op, kind), n in probe.ops.items() if kind == "idle")
    acting = noop + ok
    print("\n=== %s ===" % label)
    print("   bank (median over %d seeds): $%s" % (len(banks), format(st.median(banks), ",.0f")))
    print("   unit-actions: %s total | %s acting | %s idle(PASS)"
          % (format(probe.total_unit_actions, ","), format(acting, ","), format(idle, ",")))
    if acting:
        print("   SILENT NO-OPS: %s of %s acting = %.1f%%"
              % (format(noop, ","), format(acting, ","), noop / acting * 100))
    print("   idle share of all unit-actions: %.1f%%"
          % (idle / max(1, probe.total_unit_actions) * 100))
    print("   plants lost unwatered (median): %.0f | animals lost unfed: %.0f"
          % (st.median([p for p, _ in healths]), st.median([a for _, a in healths])))
    worst = sorted(((n, op) for (op, kind), n in probe.ops.items() if kind == "NOOP"),
                   reverse=True)[:6]
    if worst:
        print("   no-ops by op: " + ", ".join("%s x%s" % (op, format(n, ",")) for n, op in worst))
    if probe.idle_tile:
        tot = sum(probe.idle_tile.values())
        print("   what an idle unit stood on:")
        for what, n in probe.idle_tile.most_common(6):
            print("      %-22s %7s  %5.1f%%" % (what, format(n, ","), n / tot * 100))


def main():
    genome = dict(OUR_BASE)
    genome["prog"] = ENCODINGS["melon"]      # the stronger of the two W-0 encodings

    lib_probe = Probe()
    lib_probe.install()
    lib_banks, lib_health = [], []
    try:
        for seed in SEEDS:
            bank, steps = run_library(genome, seed, lib_probe)
            lib_banks.append(bank)
            lib_health.append(health(steps))
    finally:
        Probe.uninstall()

    our_probe = Probe()
    our_probe.install()
    our_banks, our_health = [], []
    try:
        for seed in SEEDS:
            bank, steps = run_ours(seed, our_probe)
            our_banks.append(bank)
            our_health.append(health(steps))
    finally:
        Probe.uninstall()

    print("Same portfolio, two executors, identical instrumentation. Idle opponent.")
    report("island-GA reference executor", lib_probe, lib_banks, lib_health)
    report("agent_route (ours)", our_probe, our_banks, our_health)
    print("\nThe no-op rate and the idle-tile breakdown are the work list: an idle unit")
    print("standing on an unwatered plant or an empty tile is production the schedule")
    print("bought and the executor did not collect.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
