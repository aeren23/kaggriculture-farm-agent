#!/usr/bin/env python3
"""A direct-`interpreter()` evaluator for the island GA, plus its correctness gate.

WHY. `islandga/evaluate.py:bank_of` drives the episode through `env.step()`, which per
step runs action schema validation, builds two `StringIO` buffers with
`redirect_stdout`/`redirect_stderr`, carries traceback machinery, truncates logs, and
appends the whole state to `env.steps`. None of that affects the result. `CLAUDE.md`'s
own recorded baseline puts the wrapper at **4.7 ms/step** against **0.129 ms/step** for
raw `interpreter()` -- a ~36x gap -- and states the rule directly: *"Any search must call
`interpreter()` on a copied state directly."*

This module supplies that fast path through the library's own injectable `eval_stream`
seam, so nothing in `islandga/` is modified.

THE TRAP THIS FILE IS BUILT AROUND. `interpreter()` begins with `if env.done: return
state`. Hand it an env-like object whose `done` is wrong and it returns instantly having
done **nothing**, and the benchmark reports an impossible speedup. That has already
happened once in this project: a round-trip benchmark reported 0.0024 ms/step against a
0.048 ms/step baseline, was logged and worked past, and the cause was exactly this
short-circuit -- it also silently invalidated two correctness tests. `CLAUDE.md` rule 6
exists because of it, and requires benchmarks bounded on BOTH sides.

So `verify()` below is not optional decoration. It asserts the fast path reproduces the
slow path's bank **exactly, per seed**, before any speed number is quoted, and the
speedup is checked against an upper bound as well as a lower one.
"""
from __future__ import annotations

import os
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GA_DIR = os.path.join(REPO, "scratch", "ext", "kaggliculture-island-ga")
for _p in (REPO, GA_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from kaggle_environments import make                                    # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- use .venv/Scripts/python.exe")

from islandga.evaluate import PASS_ACT, bank_of                         # noqa: E402
from islandga.executor import make_agent                                # noqa: E402
from islandga.compiler import compile_spec                              # noqa: E402

# Recorded baseline from CLAUDE.md's Runtime Constraints table, used to bound the
# measured speedup on both sides rather than only from below.
BASELINE_SPEEDUP = 36.0
SPEEDUP_BOUNDS = (4.0, 200.0)


class _EnvShim:
    """The only two attributes `interpreter()` reads off `env`.

    `done` is computed from the live state exactly as `Environment.done` does
    (`all(s.status != "ACTIVE")`). It is a property, never a cached flag: a stale `True`
    turns every subsequent `interpreter()` call into a no-op that still looks like a
    completed episode.
    """

    __slots__ = ("configuration", "state", "info")

    def __init__(self, configuration, state, info):
        self.configuration = configuration
        self.state = state
        # `_end_of_day` reads `env.info["seed"]` to drive weed spawning and the shop
        # unlock draw. Passing the real env's `info` through is what keeps the fast
        # path on the SAME random stream as the wrapper -- drop it and the episode
        # still runs, but on a different world, which the bank comparison would catch
        # as a mismatch rather than as the silent divergence it would otherwise be.
        self.info = info

    @property
    def done(self):
        return all(s.status != "ACTIVE" for s in self.state)


def _observation(state, seat):
    """Seat `seat`'s observation, merged with seat 0's shared fields.

    Mirrors `islandga.evaluate.full_observation`, reading the live state list rather
    than an `Environment`, so the agent sees byte-identical input on both paths.
    """
    shared = state[0].observation
    obs = dict(state[seat].observation)
    for key, value in shared.items():
        if obs.get(key) is None and key != "player":
            obs[key] = value
    return obs


def bank_fast(bp, seed, steps=720):
    """One episode against an idle opponent, stepping `interpreter()` directly.

    Returns seat 0's final bank -- the same quantity `islandga.evaluate.bank_of`
    returns, and asserted equal to it by `verify()`.
    """
    env = make("kaggriculture",
               configuration={"episodeSteps": steps, "seed": int(seed)})
    env.reset(2)                       # exact engine initialisation, done once
    state = env.state
    shim = _EnvShim(env.configuration, state, env.info)
    agent = make_agent(bp)

    # The step counter does NOT come from the interpreter. `Environment` sets it in
    # `__loop_through_interpreter` as `len(self.steps)` -- the accumulated history --
    # so a direct driver has to keep it itself. Verified empirically: after `reset(2)`
    # `len(env.steps) == 1` and `obs.step == 0`; the n-th `env.step()` leaves
    # `obs.step == n`. Omitting this leaves `step` pinned at 0, every day boundary
    # never fires, and the episode banks nothing -- which is exactly what the gate
    # caught on the first attempt.
    taken = 0
    for _ in range(steps):
        if shim.done:
            break
        try:
            ours = agent(_observation(state, 0))
        except Exception:
            ours = dict(PASS_ACT)
        state[0].action = ours
        state[1].action = dict(PASS_ACT)
        state = kg.interpreter(state, shim)
        shim.state = state
        taken += 1
        state[0].observation.step = taken
        # `Environment.step` marks agents DONE once the step budget is spent; the
        # interpreter itself does not, so without this the loop would run past the
        # episode and `done` would never become true.
        if taken >= steps - 1:
            for s in state:
                if s.status in ("ACTIVE", "INACTIVE"):
                    s.status = "DONE"

    return float(state[0].reward or 0)


def verify(seeds=(11, 23, 47), species="envelope"):
    """Gate: identical banks on both paths, and a two-sided speedup bound.

    Returns the measured speedup. Raises if the fast path disagrees with the slow one
    on any seed, or if the speedup falls outside `SPEEDUP_BOUNDS` -- an "impossibly
    fast" result is the more dangerous direction, because it usually means the work
    under measurement did not happen (CLAUDE.md rule 6).
    """
    from islandga.genome import species_envelope, species_boundmix
    genome = {"envelope": species_envelope, "boundmix": species_boundmix}[species]()
    bp = compile_spec(genome)

    slow, fast = {}, {}
    t0 = time.time()
    for seed in seeds:
        slow[seed] = bank_of(bp, seed)
    slow_s = time.time() - t0

    t0 = time.time()
    for seed in seeds:
        fast[seed] = bank_fast(bp, seed)
    fast_s = time.time() - t0

    print(f"{'seed':>6s} {'slow bank':>12s} {'fast bank':>12s}  match")
    mismatched = []
    for seed in seeds:
        ok = slow[seed] == fast[seed]
        if not ok:
            mismatched.append(seed)
        print(f"{seed:>6d} {slow[seed]:>12,.0f} {fast[seed]:>12,.0f}  "
              f"{'yes' if ok else '*** NO ***'}")
    if mismatched:
        raise SystemExit(
            f"fast path disagrees with the engine wrapper on seeds {mismatched}. "
            f"The speed number is meaningless until this is fixed.")

    speedup = slow_s / fast_s if fast_s else float("inf")
    print(f"\nslow {slow_s:.2f}s  fast {fast_s:.2f}s  over {len(seeds)} episodes")
    print(f"  slow {slow_s/len(seeds):.3f} s/game   fast {fast_s/len(seeds):.3f} s/game")
    print(f"  speedup {speedup:.1f}x   (CLAUDE.md records ~{BASELINE_SPEEDUP:.0f}x)")
    lo, hi = SPEEDUP_BOUNDS
    if not (lo <= speedup <= hi):
        raise SystemExit(
            f"speedup {speedup:.1f}x is outside the sanity band {lo}-{hi}x. "
            f"Too fast usually means the work did not happen (rule 6); too slow means "
            f"the fast path is not actually bypassing the wrapper.")
    print("  banks identical on every seed, speedup inside the sanity band -- usable.")
    return speedup


# --------------------------------------------------------------- GA seams
# The two speedups MULTIPLY and must both be kept. The stock search already runs a
# 10-worker pool at ~2.57 s/game, i.e. ~0.257 s/game effective; this fast path is
# 0.303 s/game single-threaded. Injecting it WITHOUT a pool would therefore be slightly
# SLOWER than the stock setup -- the engine win eaten entirely by the lost parallelism.
# So the seam below keeps the pool and puts the fast evaluator inside the worker.
def _fast_worker(task):
    """Module-level (picklable under Windows `spawn`) fast evaluation of one task."""
    import json
    gid, bp_json, seed = task
    return gid, seed, bank_fast(json.loads(bp_json), seed)


def pool_factory(procs=None):
    """A spawn pool whose workers use `bank_fast`.

    Windows `spawn` re-imports this module per worker, which re-imports the engine --
    a few seconds each, paid once per pool, not per task.
    """
    import multiprocessing as mp
    procs = procs or max(1, (mp.cpu_count() or 4) - 2)
    return mp.get_context("spawn").Pool(procs)


def eval_stream(pool, tasks):
    """`eval_stream` seam: `(gid, blueprint_json, seed)` in, `(gid, seed, bank)` out."""
    return pool.imap_unordered(_fast_worker, list(tasks), chunksize=1)


class InlinePool:
    """No-op pool, for debugging the seam without multiprocessing in the way."""

    def close(self):
        pass

    def join(self):
        pass


def inline_eval_stream(pool, tasks):
    """Single-process variant of `eval_stream`, for debugging only."""
    import json
    for gid, bp_json, seed in tasks:
        yield gid, seed, bank_fast(json.loads(bp_json), seed)


if __name__ == "__main__":
    verify()
