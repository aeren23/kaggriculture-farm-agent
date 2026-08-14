"""Phase 6 planning: measure the real cost of a day-rollout, and validate the
`actTimeout` watchdog design.

**Research tooling, not production code.** Nothing in `agent/` imports it; pytest does
not collect it (`sim_*.py` does not match `test_*.py`). **`agent/planner.py` is NOT
written by this pass** -- this script measures what a planner *would* cost and proves
the safety mechanism works, so that implementation has no design decisions left to make.

Three questions, in order of importance:

  Q1  What does one candidate evaluation actually cost, end to end, with **Layer B as
      the rollout policy** (not `PASS`)? Section 2.3's budget arithmetic uses the raw
      `interpreter()` step cost, which ignores that every rolled-forward turn also has
      to run `route_turn` to produce the action. That omission is the difference between
      a safe budget and an `actTimeout`.
  Q2  Does the `env.run()` vs `interpreter()` ~36x overhead figure still hold against
      current code? It is the load-bearing reason the search loop may never call
      `env.run()`.
  Q3  **Does a wall-clock watchdog actually protect us?** Simulated by deliberately
      inflating per-candidate cost until the pre-computed budget is wrong, then
      confirming the watchdog bails early and still returns a legal intent.

CLAUDE.md rule 7 -- configuration is printed by every arm below and stated in
`docs/research/simulation-results-planner-budget.md`.

    uv run python docs/research/sim_planner_budget.py --validate   # controls only
    uv run python docs/research/sim_planner_budget.py              # full experiment
"""

from __future__ import annotations

import copy
import os
import statistics
import sys
import time
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture.kaggriculture import interpreter  # noqa: E402

from agent import constants, portfolio, routing, state  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
SEASON_DAYS = 30
TPD = constants.TURNS_PER_DAY
LIVE_TOWN_CENTER_SELL_INTERVAL = 24
PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}
# Capture at hour 1, not hour 0: `_end_of_day` clears `farm["hands"]`, so an
# hour-0 snapshot has an empty crew and is not representative of the board a
# planner actually rolls forward. Hands are hired by the hour-0 market queue and
# are present from hour 1 on.
CAPTURE_HOUR = 1

# agent-design.md section 6.1, measured 2026-08-13 across 96 probes on two builds.
# The canonical figure is the 80-probe geese-era one; the 16-probe Phase 4c re-check
# landed at 1.27x/2.62x, inside rule 6 tolerance.
KAGGLE_INTERP_DERATE = 1.46
KAGGLE_COPY_DERATE = 3.16
ACT_TIMEOUT_MS = 1000.0


class _StubEnv:
    """Minimal stand-in for `kaggle_environments`' `Environment`.

    Mirrors `main.py`'s `_CanaryEnv` -- but with **one field the canary never needed
    and a planner absolutely does**, found by this benchmark crashing on its first
    day-boundary crossing:

        AttributeError: '_StubEnv' object has no attribute 'info'

    `_end_of_day` reads `env.info.get("seed", 0)` to seed the RNG that drives weed
    spawning and shop unlocks (`kaggriculture.py:857`). The Phase 5 canary probe never
    hit this because it only ever ran 10 `interpreter()` calls from a single mid-day
    step, so it never crossed a day boundary. **A planner rolling a full day forward
    crosses one on every rollout**, so `agent/planner.py`'s stub must carry `info`.
    Recorded here because it is exactly the kind of thing that would otherwise be
    discovered as a live `actTimeout`-adjacent crash rather than a local test failure.

    `state.AttrDict` rather than a plain dict because `interpreter()` reads
    `cfg.episodeSteps` by attribute.
    """

    def __init__(self, seed: int = 0) -> None:
        self.info = {"seed": seed}
        self.configuration = state.AttrDict({
            "turnsPerDay": TPD,
            "boardSize": constants.BOARD_SIZE,
            "shedCapacity": constants.SHED_CAPACITY,
            "weedSpawnChance": constants.WEED_SPAWN_CHANCE,
            "townShopSellInterval": constants.TOWN_SHOP_SELL_INTERVAL,
            "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL,
            "townShopUnlockInterval": constants.TOWN_SHOP_UNLOCK_INTERVAL,
            "episodeSteps": SEASON_DAYS * TPD,
        })
        self.done = False


# --------------------------------------------------------------------------
# Capturing real mid-episode states to roll forward from
# --------------------------------------------------------------------------

def capture_states(seed: int, at_days: tuple[int, ...]) -> dict[int, dict]:
    """Run a real v1 episode and snapshot the full observation at `at_days` (hour 0).

    Snapshots are deep-copied out of the live env so the benchmark can roll them
    forward repeatedly without the episode's own progression contaminating them.
    """
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": seed,
        "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL,
    }, debug=False)
    env.reset(2)
    rs = RouterState()
    metrics = EpisodeMetrics(strategy_tag="planner-budget", opponent="pass", player_index=0)
    captured: dict[int, dict] = {}
    wanted = set(at_days)
    while not env.done:
        obs = env.state[0].observation
        parsed = state.parse_observation(obs)
        if parsed.day in wanted and parsed.hour == CAPTURE_HOUR:
            captured[parsed.day] = dict(
                farms=copy.deepcopy(list(obs["farms"])),
                market=copy.deepcopy(dict(obs["market"])),
                town=copy.deepcopy(dict(obs["town"])),
                private=copy.deepcopy(dict(obs["private"])),
                step=parsed.step,
                hands=len(obs["farms"][0]["hands"]),
                animals=sum(1 for row in obs["farms"][0]["tiles"] for t in row
                            if isinstance(t, dict) and t.get("animal")),
                plants=sum(1 for row in obs["farms"][0]["tiles"] for t in row
                           if isinstance(t, dict) and t.get("kind") == "PLANT"),
            )
            wanted.discard(parsed.day)
        action, rs = routing.route_turn(parsed, portfolio.decide(parsed), metrics, rs)
        env.step([action, PASS_ACTION])
    return captured


# --------------------------------------------------------------------------
# The rollout primitive a planner would use
# --------------------------------------------------------------------------

def rollout_days(snapshot: dict, intent, days: int) -> tuple[float, dict]:
    """Roll `days` in-game days forward from `snapshot` under a fixed `intent`.

    **This is the operation section 2.3's budget must be sized against**, and it is
    strictly more expensive than that section's arithmetic assumes: every rolled turn
    runs `route_turn` (Layer B as the rollout policy) *in addition to* `interpreter()`.
    The opponent plays `PASS`, per section 2.3.

    Returns `(elapsed_ms, score_components)`. Deep-copies the snapshot itself, so the
    caller's snapshot is never mutated -- `interpreter()` mutates in place.
    """
    t0 = time.perf_counter()
    farms = copy.deepcopy(snapshot["farms"])
    market = copy.deepcopy(snapshot["market"])
    town = copy.deepcopy(snapshot["town"])
    private = copy.deepcopy(snapshot["private"])
    step = snapshot["step"]

    env_stub = _StubEnv()
    rs = RouterState()
    metrics = EpisodeMetrics(strategy_tag="rollout", opponent="pass", player_index=0)
    turns = days * TPD
    for _ in range(turns):
        obs = state.AttrDict(
            player=0, step=step, day=step // TPD, hour=step % TPD,
            farms=farms, market=market, town=town, private=private,
        )
        parsed = state.parse_observation(obs)
        action, rs = routing.route_turn(parsed, intent, metrics, rs)
        engine_state = state.build_engine_state(
            farms, market, town, [private, private], [action, PASS_ACTION], step,
        )
        engine_state = interpreter(engine_state, env_stub)
        result = engine_state[0].observation
        farms, market, town, private = (
            result["farms"], result["market"], result["town"], result["private"],
        )
        step += 1
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return elapsed_ms, dict(money=farms[0]["money"], shed=dict(private["shed"]))


# --------------------------------------------------------------------------
# Q2 -- env.run() vs interpreter(), re-verified against current code
# --------------------------------------------------------------------------

def verify_env_run_overhead() -> None:
    """CLAUDE.md rule 6: the 36x figure is load-bearing, so it is re-derived, not trusted.

    **Measured as a true isolate.** An earlier draft of this control compared a direct
    `interpreter()` loop against a full `env.run(["main.py","main.py"])` and reported
    **123x** -- which tripped rule 6's deviation flag and, on investigation, was a flaw
    in the *measurement*, not a change in the engine. Two confounds, both mine:

      1. `env.run()`'s per-step cost includes running **both agents' entire decision
         stacks** (Layer A + Layer B + Phase 5's canary probes), while the direct loop
         was engine-only. That is not a like-for-like comparison of harness overhead.
      2. The snapshot was taken at **hour 0**, immediately after `_end_of_day` clears
         `farm["hands"]`, so the direct loop was stepping a board with **zero hands** --
         far lighter than section 2.3's "full board, 15 hands" baseline, which deflates
         the denominator and inflates the ratio.

    Fixed below: identical board, identical pre-computed actions, both paths stepping
    the same number of turns, differing **only** in `env.step()` vs `interpreter()`.
    Bounded on both sides per rule 6 -- an implausibly small overhead would mean the
    work under measurement did not happen.
    """
    print("CONTROL Q2 -- env.step() vs direct interpreter(), TRUE ISOLATE (same board,")
    print("             same actions, same turn count; only the call path differs)")
    # Hour 1 -- after hands are hired, so the board is representative rather than empty.
    snap = capture_states(1, (18,))[18]
    hands_now = len(snap["farms"][0]["hands"])
    n = 120

    # Path A: direct interpreter() on owned state.
    farms = copy.deepcopy(snap["farms"])
    market = copy.deepcopy(snap["market"])
    town = copy.deepcopy(snap["town"])
    private = copy.deepcopy(snap["private"])
    step = snap["step"]
    env_stub = _StubEnv()
    t0 = time.perf_counter()
    for _ in range(n):
        engine_state = state.build_engine_state(
            farms, market, town, [private, private], [PASS_ACTION, PASS_ACTION], step)
        engine_state = interpreter(engine_state, env_stub)
        r = engine_state[0].observation
        farms, market, town, private = r["farms"], r["market"], r["town"], r["private"]
        step += 1
    direct_ms = (time.perf_counter() - t0) / n * 1000.0

    # Path B: env.step() with the SAME fixed actions -- no agent logic on either side.
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": 1,
        "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL}, debug=False)
    env.reset(2)
    t0 = time.perf_counter()
    for _ in range(n):
        env.step([PASS_ACTION, PASS_ACTION])
    env_step_ms = (time.perf_counter() - t0) / n * 1000.0

    ratio = env_step_ms / direct_ms
    print(f"  direct interpreter()  : {direct_ms:.4f} ms/step   "
          f"(board: {snap['plants']} plants, {snap['animals']} animals, {hands_now} hands)")
    print(f"  env.step()            : {env_step_ms:.4f} ms/step   (identical actions, no agent logic)")
    print(f"  ratio                 : {ratio:.1f}x   "
          f"(recorded 36x; rule 6 flags >2x deviation either way, i.e. outside 18x-72x)")
    deviates = ratio < 18 or ratio > 72
    print(f"  verdict               : "
          f"{'** DEVIATES, investigate **' if deviates else 'CONSISTENT with the recorded 36x'}")
    print("  Conclusion either way: the search loop must call interpreter() directly.")
    print()


# --------------------------------------------------------------------------
# Q1 -- what one candidate evaluation really costs
# --------------------------------------------------------------------------

def candidate_variants(base_intent):
    """Coordinate-wise neighbours of Layer A's intent, on the CURRENT cow-centric
    portfolio (section 1.6a). The original design listed `n_geese_to_buy`; geese are
    target 0 unconditionally since Phase 4b, so that axis is dead and is replaced by
    the cow/sheep/land/hands/melon axes that actually move.
    """
    out = [("baseline (Layer A unchanged)", base_intent)]
    for delta in (-4, +4, +8):
        out.append((f"cow_target {delta:+d}",
                    replace(base_intent, cow_target=max(0, base_intent.cow_target + delta))))
    for delta in (-1, +1, +2):
        out.append((f"sheep_target {delta:+d}",
                    replace(base_intent, sheep_target=max(0, base_intent.sheep_target + delta))))
    for hands in (8, 12, 14):
        out.append((f"hire_hands ={hands}", replace(base_intent, hire_hands=hands)))
    for land in (1, 2, 3):
        out.append((f"land_target ={land}", replace(base_intent, land_target=land)))
    for crop, delta in (("MELON", -5), ("MELON", +5), ("WHEAT", +4), ("WHEAT", -4)):
        targets = dict(base_intent.crop_targets)
        if crop in targets:
            targets[crop] = max(0, targets[crop] + delta)
            out.append((f"{crop} tiles {delta:+d}", replace(base_intent, crop_targets=targets)))
    return out


def measure_candidate_cost(days: int) -> None:
    print(f"Q1 -- cost of ONE candidate evaluation at rollout depth {days} day(s)")
    print(f"  {'day':>4} {'plants':>7} {'animals':>8} {'hands':>6} "
          f"{'dev ms':>9} {'Kaggle est ms':>14}")
    rows = []
    for seed in (1, 2, 3):
        snaps = capture_states(seed, (5, 12, 18, 24))
        for day, snap in sorted(snaps.items()):
            obs = state.AttrDict(
                player=0, step=snap["step"], day=day, hour=0,
                farms=snap["farms"], market=snap["market"],
                town=snap["town"], private=snap["private"])
            parsed = state.parse_observation(obs)
            intent = portfolio.decide(parsed)
            ms, _ = rollout_days(snap, intent, days)
            # Derate: the engine portion scales by KAGGLE_INTERP_DERATE. Layer B's own
            # cost is pure Python and derates similarly; using the interpreter derate for
            # the whole measured block is the conservative reading, since deepcopy (the
            # 3.16x component) is a small fraction of a multi-turn rollout.
            est = ms * KAGGLE_INTERP_DERATE
            rows.append((day, snap["plants"], snap["animals"], snap["hands"], ms, est))
            print(f"  {day:>4} {snap['plants']:>7} {snap['animals']:>8} {snap['hands']:>6} "
                  f"{ms:>9.2f} {est:>14.2f}")
    dev = [r[4] for r in rows]
    est = [r[5] for r in rows]
    print(f"  MEAN dev {statistics.mean(dev):.2f} ms | WORST dev {max(dev):.2f} ms")
    print(f"  MEAN Kaggle-est {statistics.mean(est):.2f} ms | "
          f"WORST Kaggle-est {max(est):.2f} ms")
    print(f"  Worst-case candidates fitting in 55% of the {ACT_TIMEOUT_MS:.0f} ms budget: "
          f"{int(0.55 * ACT_TIMEOUT_MS / max(est))}")
    print()
    return rows


# --------------------------------------------------------------------------
# Q3 -- the watchdog
# --------------------------------------------------------------------------

class Watchdog:
    """The mechanism this pass exists to validate.

    Contract, stated so implementation has nothing left to decide:

    * `budget_ms` is the planner's whole slice of the turn, not the `actTimeout`.
    * `start()` is called once, before any candidate is evaluated.
    * `should_continue(worst_seen_ms)` is called **between candidates only** -- never
      inside a rollout. A rollout is atomic: it either runs to completion or is not
      started. This is what keeps the check cheap (one `perf_counter` call per
      candidate, not per turn) and, more importantly, what keeps the returned state
      consistent -- there is no half-rolled candidate to reason about.
    * It refuses to *start* a candidate whose predicted cost would overrun, using the
      worst per-candidate cost observed **so far this turn** as the predictor. That is
      the load-bearing detail: a budget computed offline can be wrong, but the cost of
      the candidate we just ran is measured, current, and on this exact hardware.
    """

    def __init__(self, budget_ms: float, safety_factor: float = 1.25):
        self.budget_ms = budget_ms
        self.safety_factor = safety_factor
        self.t0 = 0.0
        self.checks = 0

    def start(self) -> None:
        self.t0 = time.perf_counter()
        self.checks = 0

    def elapsed_ms(self) -> float:
        return (time.perf_counter() - self.t0) * 1000.0

    def should_continue(self, worst_seen_ms: float) -> bool:
        self.checks += 1
        predicted = worst_seen_ms * self.safety_factor
        return (self.elapsed_ms() + predicted) <= self.budget_ms


def plan_with_watchdog(snapshot, base_intent, candidates, days, budget_ms,
                       cost_inflation=1.0, safety_factor=1.25):
    """A faithful stand-in for what `agent/planner.py` will do.

    `cost_inflation` multiplies each rollout's real cost by busy-waiting, so the
    watchdog can be tested against a world where the offline budget estimate is
    *wrong* -- which is the only scenario in which a watchdog has any value.

    Returns `(chosen_intent, evaluated, bailed, total_ms, wd)`. **`chosen_intent` is
    `base_intent` when nothing was evaluated**, which is the safety property that
    matters: bailing degrades the planner to exactly v1's shipped behaviour.
    """
    wd = Watchdog(budget_ms, safety_factor)
    wd.start()
    best_intent, best_score = base_intent, None
    worst_seen, evaluated, bailed = 0.0, 0, False

    for _, intent in candidates:
        if evaluated > 0 and not wd.should_continue(worst_seen):
            bailed = True
            break
        t0 = time.perf_counter()
        _, result = rollout_days(snapshot, intent, days)
        if cost_inflation > 1.0:
            target = (time.perf_counter() - t0) * cost_inflation
            while (time.perf_counter() - t0) < target:
                pass
        cost = (time.perf_counter() - t0) * 1000.0
        worst_seen = max(worst_seen, cost)
        evaluated += 1
        score = result["money"]
        if best_score is None or score > best_score:
            best_intent, best_score = intent, score

    return best_intent, evaluated, bailed, wd.elapsed_ms(), wd


def validate_watchdog() -> None:
    print("Q3 -- WATCHDOG VALIDATION (the deliverable this pass exists for)")
    snap = capture_states(1, (18,))[18]
    obs = state.AttrDict(player=0, step=snap["step"], day=18, hour=0,
                         farms=snap["farms"], market=snap["market"],
                         town=snap["town"], private=snap["private"])
    parsed = state.parse_observation(obs)
    base = portfolio.decide(parsed)
    cands = candidate_variants(base)
    budget = 450.0  # planner's slice; see the results doc for why not the full 1000 ms

    print(f"  candidates offered: {len(cands)} | planner budget: {budget:.0f} ms "
          f"| rollout depth: 1 day")
    print(f"  {'scenario':<44}{'eval':>6}{'bailed':>8}{'total ms':>10}{'over?':>7}")
    for label, inflation in (
        ("normal cost (budget estimate correct)", 1.0),
        ("2x worse than estimated", 2.0),
        ("5x worse than estimated", 5.0),
        ("12x worse than estimated (pathological)", 12.0),
        ("30x worse (single candidate blows budget)", 30.0),
    ):
        chosen, evaluated, bailed, total, wd = plan_with_watchdog(
            snap, base, cands, days=1, budget_ms=budget, cost_inflation=inflation)
        over = total > budget
        legal = chosen is not None and hasattr(chosen, "cow_target")
        print(f"  {label:<44}{evaluated:>6}{str(bailed):>8}{total:>10.1f}"
              f"{'  OVER' if over else '    ok':>7}"
              f"   legal_intent={legal}")
    print()

    # Watchdog overhead, isolated.
    wd = Watchdog(budget)
    wd.start()
    n = 100_000
    t0 = time.perf_counter()
    for _ in range(n):
        wd.should_continue(10.0)
    per_check_us = (time.perf_counter() - t0) / n * 1e6
    print(f"  watchdog overhead: {per_check_us:.3f} us/check "
          f"({per_check_us * len(cands) / 1000:.4f} ms for {len(cands)} checks)")
    print(f"  -> {per_check_us * len(cands) / 1000 / ACT_TIMEOUT_MS * 100:.5f}% of the "
          f"{ACT_TIMEOUT_MS:.0f} ms actTimeout. Negligible, as required.")
    print()


def main() -> None:
    print("=" * 96)
    print("Phase 6 planning -- rollout budget and actTimeout watchdog")
    print("CLAUDE.md rule 7 -- configuration: shipped agent/portfolio.py + agent/routing.py")
    print("(cow-centric, Phase 4c feed top-up), real interpreter() on deep-copied state,")
    print(f"Layer B as rollout policy, PASS opponent, townCenterSellInterval "
          f"{LIVE_TOWN_CENTER_SELL_INTERVAL} (LIVE).")
    print(f"Kaggle derate applied: interpreter {KAGGLE_INTERP_DERATE}x, "
          f"deepcopy {KAGGLE_COPY_DERATE}x (section 6.1).")
    print("=" * 96)
    print()
    verify_env_run_overhead()
    if "--validate" in sys.argv:
        return
    measure_candidate_cost(days=1)
    measure_candidate_cost(days=2)
    validate_watchdog()
    validate_first_candidate_gap()
    validate_dense_board()
    validate_hardened()




# --------------------------------------------------------------------------
# Q4 -- closing the first-candidate gap, and exception containment
#
# Q3 exposed a real hole: `plan_with_watchdog` checks the clock *between*
# candidates, so the FIRST candidate of every turn runs unprotected. At 30x
# inflation that single rollout cost 248 ms of a 450 ms budget with nothing able
# to stop it. On a board several times heavier it would have blown the actTimeout.
# --------------------------------------------------------------------------

class PlannerState:
    """Cross-turn planner memory -- the fix for the first-candidate gap.

    Mirrors `RouterState`'s contract exactly (threaded explicitly, deep-copyable,
    never hidden module state), so Phase 6's planner can be replayed inside its own
    rollouts the same way Layer B already is.

    `worst_candidate_ms` is the most expensive single candidate evaluation seen so
    far this episode, measured on *this* hardware. It is what lets the watchdog
    refuse to start even the first candidate of a turn: an offline budget can be
    wrong, but last turn's measured cost cannot be.
    """

    def __init__(self) -> None:
        self.worst_candidate_ms = 0.0
        self.turns_planned = 0
        self.turns_skipped = 0

    def observe(self, cost_ms: float) -> None:
        self.worst_candidate_ms = max(self.worst_candidate_ms, cost_ms)


# Offline bound used only before any measurement exists (turn 0 of an episode).
# Worst Kaggle-estimated 1-day candidate measured in Q1 was 27.2 ms; 40 ms is that
# rounded up with margin, so the cold-start guess is conservative rather than tight.
COLD_START_CANDIDATE_MS = 40.0


def plan_guarded(snapshot, base_intent, candidates, days, budget_ms,
                 pstate, cost_inflation=1.0, safety_factor=1.25,
                 raise_on_candidate=None):
    """Full planner contract: cross-turn cost memory + per-candidate watchdog +
    exception containment. This is the behaviour `agent/planner.py` must implement.

    `raise_on_candidate` injects a fault at that index to prove containment.
    """
    t0 = time.perf_counter()
    best_intent, best_score = base_intent, None   # fallback IS Layer A's intent
    evaluated, bailed, skipped_entirely, faulted = 0, False, False, False

    try:
        predicted = pstate.worst_candidate_ms or COLD_START_CANDIDATE_MS
        # Gate the FIRST candidate too -- the hole Q3 found.
        if predicted * safety_factor > budget_ms:
            pstate.turns_skipped += 1
            return base_intent, 0, False, True, False, (time.perf_counter() - t0) * 1000.0

        for index, (_, intent) in enumerate(candidates):
            elapsed = (time.perf_counter() - t0) * 1000.0
            predicted = (pstate.worst_candidate_ms or COLD_START_CANDIDATE_MS) * safety_factor
            if elapsed + predicted > budget_ms:
                bailed = True
                break
            c0 = time.perf_counter()
            if raise_on_candidate is not None and index == raise_on_candidate:
                raise RuntimeError("injected planner fault")
            _, result = rollout_days(snapshot, intent, days)
            if cost_inflation > 1.0:
                target = (time.perf_counter() - c0) * cost_inflation
                while (time.perf_counter() - c0) < target:
                    pass
            cost = (time.perf_counter() - c0) * 1000.0
            pstate.observe(cost)
            evaluated += 1
            if best_score is None or result["money"] > best_score:
                best_intent, best_score = intent, result["money"]
    except Exception:  # noqa: BLE001 -- containment is the point; see the results doc
        faulted = True

    pstate.turns_planned += 1
    return (best_intent, evaluated, bailed, skipped_entirely, faulted,
            (time.perf_counter() - t0) * 1000.0)


def dense_board_snapshot(seed=1):
    """Worst-case board for cost: every empty tile planted, herd placed, full crew.

    Q1's real snapshots top out at ~30 plants because melon gets harvested and the
    crew never fills the board (section 2.4a: 25-35 tiles sit empty every day). Sizing
    the budget on those alone would under-state the tail, so this constructs the board
    the planner would face if Layer B ever *did* fill it.
    """
    snap = capture_states(seed, (18,))[18]
    farm = snap["farms"][0]
    board = len(farm["tiles"])
    planted = 0
    for y in range(board):
        for x in range(board):
            if farm["tiles"][y][x] is None:
                farm["tiles"][y][x] = {
                    "kind": "PLANT", "crop": "WHEAT", "planted_day": 18,
                    "watered_today": False, "consecutive_unwatered": 0,
                    "yield_units": 1, "max_lifespan_step": (18 + 5) * TPD,
                    "fertilized_until_day": -1,
                }
                planted += 1
    snap["plants"] = sum(1 for row in farm["tiles"] for t in row
                         if isinstance(t, dict) and t.get("kind") == "PLANT")
    snap["synthetic_added"] = planted
    return snap


def validate_first_candidate_gap():
    print("Q4 -- closing the first-candidate gap (cross-turn cost memory)")
    snap = capture_states(1, (18,))[18]
    obs = state.AttrDict(player=0, step=snap["step"], day=18, hour=CAPTURE_HOUR,
                         farms=snap["farms"], market=snap["market"],
                         town=snap["town"], private=snap["private"])
    base = portfolio.decide(state.parse_observation(obs))
    cands = candidate_variants(base)
    budget = 450.0

    print(f"  {'scenario':<46}{'eval':>6}{'bail':>6}{'skip':>6}{'fault':>7}{'ms':>9}{'over?':>7}")
    pstate = PlannerState()
    for label, inflation in (("turn 1: normal (cold start)", 1.0),
                             ("turn 2: normal", 1.0),
                             ("turn 3: 30x spike (memory now armed)", 30.0),
                             ("turn 4: 30x spike again", 30.0)):
        chosen, ev, bail, skip, fault, ms = plan_guarded(
            snap, base, cands, 1, budget, pstate, cost_inflation=inflation)
        print(f"  {label:<46}{ev:>6}{str(bail):>6}{str(skip):>6}{str(fault):>7}"
              f"{ms:>9.1f}{'  OVER' if ms > budget else '    ok':>7}")
    print(f"  planner memory after 4 turns: worst_candidate_ms="
          f"{pstate.worst_candidate_ms:.1f} ms, skipped_turns={pstate.turns_skipped}")

    tiny = PlannerState()
    tiny.worst_candidate_ms = 300.0
    chosen, ev, bail, skip, fault, ms = plan_guarded(snap, base, cands, 1, 100.0, tiny)
    print(f"  budget 100 ms vs 300 ms remembered cost -> evaluated={ev} skipped={skip} "
          f"took {ms:.3f} ms  (must be ~0 and skipped=True)")
    print(f"  returned Layer A's intent unchanged: {chosen is base}")
    print()

    print("Q4b -- exception containment (planner fault must degrade to v1, not to PASS)")
    for fault_at in (0, 3):
        ps = PlannerState()
        chosen, ev, bail, skip, fault, ms = plan_guarded(
            snap, base, cands, 1, budget, ps, raise_on_candidate=fault_at)
        legal = hasattr(chosen, "cow_target") and hasattr(chosen, "crop_targets")
        note = "Layer A fallback" if chosen is base else "best-so-far"
        print(f"  fault at candidate {fault_at}: caught={fault} evaluated={ev} "
              f"legal_intent={legal} returned={note} took {ms:.1f} ms")
    print("  -> the planner catches its own faults and still returns an intent, so")
    print("     main.py's guard never sees an exception: a planner bug costs v1-quality")
    print("     play, not a forfeited turn (PASS).")
    print()


def validate_dense_board():
    print("Q4c -- worst-case DENSE board (every empty tile planted) -- the budget tail")
    snap = dense_board_snapshot(1)
    obs = state.AttrDict(player=0, step=snap["step"], day=18, hour=CAPTURE_HOUR,
                         farms=snap["farms"], market=snap["market"],
                         town=snap["town"], private=snap["private"])
    base = portfolio.decide(state.parse_observation(obs))
    print(f"  board: {snap['plants']} plants ({snap['synthetic_added']} synthetic), "
          f"{snap['animals']} animals, {snap['hands']} hands")
    for days in (1, 2):
        costs = [rollout_days(snap, base, days)[0] for _ in range(5)]
        worst_dev = max(costs)
        worst_est = worst_dev * KAGGLE_INTERP_DERATE
        print(f"  depth {days}d: dev worst {worst_dev:.2f} ms | Kaggle-est worst "
              f"{worst_est:.2f} ms | candidates in 55% of budget: "
              f"{int(0.55 * ACT_TIMEOUT_MS / worst_est)}")
    print()


# --------------------------------------------------------------------------
# Q5 -- the residual gap Q4 exposed, and the fix that actually closes it
#
# Q4 turn 4 finished at 479.8 ms against a 450 ms planner budget. The cross-turn
# memory is a *lagging* predictor: turn 3's first candidate cost 356 ms, so turn 4
# predicted 356 * 1.25 = 445 ms, passed the gate, and then actually cost 480 ms.
#
# Root cause is structural, not a tuning error: **a rollout is atomic**. Once
# started it runs to completion, so no between-candidate check can bound it. Two
# independent fixes, both measured here:
#
#   A. Make the rollout itself interruptible -- check a deadline every turn inside
#      the rollout loop and abandon the candidate if it is crossed. 24 checks per
#      day-rollout at 0.187 us each is ~0.004 ms, i.e. free.
#   B. Keep the planner budget far enough below `actTimeout` that even an
#      un-interrupted pathological rollout cannot cause a timeout. This is the
#      layer that protects against bugs in layer A itself.
# --------------------------------------------------------------------------

class DeadlineExceeded(Exception):
    """Raised inside a rollout when the planner's deadline passes."""


def rollout_days_interruptible(snapshot, intent, days, deadline_ms=None,
                               check_every=1, inflate=1.0):
    """`rollout_days` with an intra-rollout deadline check.

    `deadline_ms` is an absolute `time.perf_counter()*1000` value, not a duration.
    **Checked every turn** (`check_every=1`). An earlier draft amortised the check
    over 4 turns; a stress run then blew the actTimeout at 1,171 ms because per-turn
    cost can spike *between* checks, and a coarser check cannot bound what happens in
    the gap. At 0.072 us/turn amortised (Q5b) the check is free, so there is no reason
    to amortise it -- **check every turn** is the shipped requirement.

    Raises `DeadlineExceeded` rather than returning a partial score: a half-rolled
    candidate has no meaningful score, and silently scoring one would be worse than
    not evaluating it. The caller discards the candidate and keeps best-so-far.
    """
    t_start = time.perf_counter()
    farms = copy.deepcopy(snapshot["farms"])
    market = copy.deepcopy(snapshot["market"])
    town = copy.deepcopy(snapshot["town"])
    private = copy.deepcopy(snapshot["private"])
    step = snapshot["step"]
    env_stub = _StubEnv()
    rs = RouterState()
    metrics = EpisodeMetrics(strategy_tag="rollout", opponent="pass", player_index=0)

    for turn in range(days * TPD):
        turn_t0 = time.perf_counter()
        if deadline_ms is not None and turn % check_every == 0:
            if time.perf_counter() * 1000.0 > deadline_ms:
                raise DeadlineExceeded
        obs = state.AttrDict(
            player=0, step=step, day=step // TPD, hour=step % TPD,
            farms=farms, market=market, town=town, private=private)
        parsed = state.parse_observation(obs)
        action, rs = routing.route_turn(parsed, intent, metrics, rs)
        engine_state = state.build_engine_state(
            farms, market, town, [private, private], [action, PASS_ACTION], step)
        engine_state = interpreter(engine_state, env_stub)
        r = engine_state[0].observation
        farms, market, town, private = r["farms"], r["market"], r["town"], r["private"]
        step += 1
        if inflate > 1.0:
            # Uniform per-turn slowdown: busy-wait (inflate-1) x THIS turn's own cost.
            # An earlier draft scaled by the running average instead, which compounded
            # (each turn inflated an already-inflated average) and produced exponential,
            # not uniform, growth -- an artifact of the harness, not a property of the
            # design. Fixed, and recorded because the broken version is what surfaced
            # the check_every finding above.
            work = time.perf_counter() - turn_t0
            end = time.perf_counter() + work * (inflate - 1.0)
            while time.perf_counter() < end:
                pass
    return (time.perf_counter() - t_start) * 1000.0, dict(money=farms[0]["money"])


def plan_hardened(snapshot, base_intent, candidates, days, budget_ms,
                  pstate, inflate=1.0, safety_factor=1.25):
    """The final design: cross-turn memory + between-candidate gate + intra-rollout
    deadline + exception containment. Returns the same tuple shape as `plan_guarded`
    plus the count of candidates abandoned mid-rollout.
    """
    t0 = time.perf_counter()
    deadline = (t0 * 1000.0) + budget_ms
    best_intent, best_score = base_intent, None
    evaluated = bailed = abandoned = 0
    bailed_flag = faulted = skipped = False

    try:
        first_pred = (pstate.worst_candidate_ms or COLD_START_CANDIDATE_MS) * safety_factor
        if first_pred > budget_ms:
            pstate.turns_skipped += 1
            skipped = True
        else:
            for _, intent in candidates:
                elapsed = (time.perf_counter() - t0) * 1000.0
                pred = (pstate.worst_candidate_ms or COLD_START_CANDIDATE_MS) * safety_factor
                if elapsed + pred > budget_ms:
                    bailed_flag = True
                    break
                c0 = time.perf_counter()
                try:
                    _, result = rollout_days_interruptible(
                        snapshot, intent, days, deadline_ms=deadline, inflate=inflate)
                except DeadlineExceeded:
                    abandoned += 1
                    pstate.observe((time.perf_counter() - c0) * 1000.0)
                    bailed_flag = True
                    break
                pstate.observe((time.perf_counter() - c0) * 1000.0)
                evaluated += 1
                if best_score is None or result["money"] > best_score:
                    best_intent, best_score = intent, result["money"]
    except Exception:  # noqa: BLE001
        faulted = True

    pstate.turns_planned += 1
    return (best_intent, evaluated, bailed_flag, skipped, faulted, abandoned,
            (time.perf_counter() - t0) * 1000.0)


def validate_hardened():
    print("Q5 -- HARDENED design: intra-rollout deadline closes Q4's residual overrun")
    snap = capture_states(1, (18,))[18]
    obs = state.AttrDict(player=0, step=snap["step"], day=18, hour=CAPTURE_HOUR,
                         farms=snap["farms"], market=snap["market"],
                         town=snap["town"], private=snap["private"])
    base = portfolio.decide(state.parse_observation(obs))
    cands = candidate_variants(base)
    budget = 450.0

    print(f"  budget {budget:.0f} ms | actTimeout {ACT_TIMEOUT_MS:.0f} ms | "
          f"{len(cands)} candidates | depth 1d")
    print(f"  {'scenario':<42}{'eval':>6}{'aband':>7}{'bail':>6}{'ms':>9}"
          f"{'>budget':>9}{'>timeout':>10}")
    ps = PlannerState()
    worst_total = 0.0
    for label, inflate in (("normal", 1.0), ("normal", 1.0), ("5x uniform slowdown", 5.0),
                           ("30x uniform slowdown", 30.0), ("30x again", 30.0),
                           ("100x (absurd)", 100.0)):
        chosen, ev, bail, skip, fault, aband, ms = plan_hardened(
            snap, base, cands, 1, budget, ps, inflate=inflate)
        worst_total = max(worst_total, ms)
        print(f"  {label:<42}{ev:>6}{aband:>7}{str(bail):>6}{ms:>9.1f}"
              f"{'  YES' if ms > budget else '   no':>9}"
              f"{'  YES' if ms > ACT_TIMEOUT_MS else '    no':>10}")
    print(f"  worst planner total across all scenarios: {worst_total:.1f} ms "
          f"({worst_total / ACT_TIMEOUT_MS * 100:.1f}% of actTimeout)")
    print(f"  planner memory: worst_candidate_ms={ps.worst_candidate_ms:.1f} ms, "
          f"skipped_turns={ps.turns_skipped}")
    print()

    print("Q5b -- intra-rollout deadline check overhead (24 turns/day-rollout)")
    t0 = time.perf_counter()
    n = 200_000
    dl = (time.perf_counter() * 1000.0) + 1e9
    for i in range(n):
        if i % 4 == 0 and time.perf_counter() * 1000.0 > dl:
            pass
    per_turn_us = (time.perf_counter() - t0) / n * 1e6
    print(f"  {per_turn_us:.4f} us/turn amortised -> "
          f"{per_turn_us * 24 / 1000:.5f} ms per 1-day rollout "
          f"({per_turn_us * 24 / 1000 / ACT_TIMEOUT_MS * 100:.6f}% of actTimeout)")
    print()


if __name__ == "__main__":
    main()
