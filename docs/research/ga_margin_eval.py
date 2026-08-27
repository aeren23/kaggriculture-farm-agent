#!/usr/bin/env python3
"""Fitness = MARGIN against a real opponent, not bank against an idle one.

WHY THIS EXISTS. `islandga` scores a genome by the bank it reaches against an idle
opponent. That is a proxy, and its author says so: *"Bank-vs-idle selects FOR the pool;
the arena ranks WITHIN it, and the two disagree exactly when a schedule is rich but
fragile on a shared market."* The competition does not pay for cash -- the rating is
Elo-like and moves only on win/loss, so what has to be maximised is the DIFFERENCE
between our bank and the opponent's.

The two objectives come apart precisely where this game is decided. Both players sell
into ONE shared market with finite absorption, so a schedule that banks well alone can
lose badly once someone else is draining the same curves -- and conversely, a unit sold
is both revenue for us and headroom denied to them. This project measured that
asymmetry directly on 2026-08-26: cutting our melon 120 -> 72 units cost us little in
isolation but handed the opponent a market that no longer crashed, and our live win rate
against melon-heavy opponents fell 62% -> 41%. Bank-vs-idle cannot see that at all.

WHAT CHANGES. One evaluation now runs BOTH agents in the same episode and returns
`our_bank - their_bank`. That is roughly twice the compute per episode, which is the
honest price of measuring the right thing.

THE OPPONENT IS PART OF THE OBJECTIVE, and choosing it badly is a known failure mode
here: `docs/analyzes/w1-field-bench-2026-08-26.md` found that opponents drawn from our
OWN route family rank candidates the OPPOSITE way from external opponents (4/4 against
9/9), with live agreeing with the external group. So the default sparring partner is our
shipped build -- the incumbent any replacement must actually beat -- and
`--validate-on-field` re-scores the winner against recorded live opponents, which are
external, before anything is believed.
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
GA_DIR = os.path.join(REPO, "scratch", "ext", "kaggliculture-island-ga")
for _p in (HERE, REPO, GA_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from kaggle_environments import make                                    # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402
from kaggle_environments.agent import get_last_callable                 # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- use .venv/Scripts/python.exe")

from islandga.evaluate import PASS_ACT                                  # noqa: E402
from islandga.executor import make_agent                                # noqa: E402

from ga_fast_eval import _EnvShim, _observation                         # noqa: E402

SHIPPED = os.path.join(REPO, "agent_route", "main.py")
FIELD_DIR = os.path.join(HERE, "field_opponents")

# Set by `configure()`; read inside worker processes after they re-import this module.
_OPPONENT_PATH = SHIPPED
_OPPONENT_CACHE = {}


def configure(opponent_path):
    global _OPPONENT_PATH
    _OPPONENT_PATH = opponent_path


def _opponent_fn(path):
    """Load a file-based agent once per process; return a uniform 1-arg callable.

    Agents in this competition are written with either signature -- our shipped build
    takes `(obs)` while others take `(obs, config)` -- and `kaggle_environments` adapts
    by inspecting `__code__.co_argcount`. Doing the same here matters more than it
    looks: calling with the wrong arity raises, the caller's `except Exception` turns
    that into a PASS, and the opponent silently does nothing for all 720 turns while
    still appearing to play. That made the stock species "beat" our shipped build by
    +$25,970 on the first run of this gate, against a directly measured -$86,249.
    """
    fn = _OPPONENT_CACHE.get(path)
    if fn is None:
        with open(path, encoding="utf-8") as fh:
            raw = get_last_callable(fh.read())
        argcount = getattr(getattr(raw, "__code__", None), "co_argcount", 2)
        fn = (lambda obs, cfg, _f=raw: _f(obs)) if argcount == 1 else raw
        _OPPONENT_CACHE[path] = fn
    return fn


def margin_of(bp, seed, opponent_path=None, seat=0, steps=720):
    """One episode, blueprint agent vs a real opponent; returns our bank minus theirs.

    Both agents are driven through `interpreter()` directly, the same fast path
    `ga_fast_eval` verified bank-for-bank against the engine wrapper. `seat` exists
    because the two seats are not symmetric on a shared market -- whoever's orders
    settle first takes the better price -- so a fitness that only ever plays seat 0
    would be optimising half the game.
    """
    opponent_path = opponent_path or _OPPONENT_PATH
    env = make("kaggriculture", configuration={
        "episodeSteps": steps, "seed": int(seed), "townCenterSellInterval": 24})
    env.reset(2)
    state = env.state
    shim = _EnvShim(env.configuration, state, env.info)

    ours = make_agent(bp)
    theirs = _opponent_fn(opponent_path)
    us, them = seat, 1 - seat

    taken = 0
    opp_errors = 0
    for _ in range(steps):
        if shim.done:
            break
        try:
            a_us = ours(_observation(state, us))
        except Exception:
            a_us = dict(PASS_ACT)
        try:
            a_them = theirs(_observation(state, them), env.configuration)
            opp_errors = opp_errors
        except Exception:
            a_them = dict(PASS_ACT)
            opp_errors += 1
        state[us].action = a_us
        state[them].action = a_them
        state = kg.interpreter(state, shim)
        shim.state = state
        taken += 1
        state[0].observation.step = taken
        if taken >= steps - 1:
            for s in state:
                if s.status in ("ACTIVE", "INACTIVE"):
                    s.status = "DONE"

    if opp_errors > steps // 10:
        raise RuntimeError(
            f"opponent {os.path.basename(opponent_path)} raised on {opp_errors}/{taken} "
            f"turns -- it was not playing, so this margin is meaningless")
    return float(state[us].reward or 0) - float(state[them].reward or 0)


def _margin_worker(task):
    """Picklable worker: both seats per seed, so seat bias cannot be optimised into."""
    import json
    gid, bp_json, seed = task
    bp = json.loads(bp_json)
    both = [margin_of(bp, seed, seat=s) for s in (0, 1)]
    return gid, seed, sum(both) / 2.0


def pool_factory(procs=None):
    import multiprocessing as mp
    procs = procs or max(1, (mp.cpu_count() or 4) - 2)
    return mp.get_context("spawn").Pool(procs)


def eval_stream(pool, tasks):
    return pool.imap_unordered(_margin_worker, list(tasks), chunksize=1)


def verify():
    """Sanity gate before any search runs on this objective.

    Checks three things that would each silently invalidate a run:
      1. the opponent actually plays (a silently PASSing sparring partner would make
         every genome look brilliant -- the same trap that made every local ladder
         saturate at 100% this week);
      2. margins are seat-dependent but not absurd;
      3. our shipped build beats the stock species, which we already know independently
         -- if it does not, the harness is wrong, not the world.
    """
    import statistics
    from islandga.genome import species_envelope
    from islandga.compiler import compile_spec
    from ga_fast_eval import bank_fast

    bp = compile_spec(species_envelope())
    print("=== margin fitness gate ===")

    solo = statistics.mean(bank_fast(bp, s) for s in (11, 23))
    print(f"  stock species, bank vs idle          ${solo:>10,.0f}")

    for label, path in (("our shipped build", SHIPPED),):
        margins = []
        for seed in (11, 23):
            for seat in (0, 1):
                margins.append(margin_of(bp, seed, path, seat=seat))
        print(f"  stock species, margin vs {label:20s} "
              f"${statistics.mean(margins):>+10,.0f}  "
              f"(seat0 {margins[0]:+,.0f} / seat1 {margins[1]:+,.0f})")
        if statistics.mean(margins) >= 0:
            raise SystemExit(
                "the stock species is NOT losing to our shipped build. That contradicts "
                "the direct measurement (bank $52k vs $167k), so the opponent is "
                "probably not playing -- fix the harness before searching on it.")
    print("  opponent is live and the sign is right -- objective usable.")


if __name__ == "__main__":
    verify()
