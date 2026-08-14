"""Phase 6: tests for `agent/planner.py` (Layer C, rollout search).

**Every test here was shown to fail before it was trusted.** This project has been bitten
three times by tests that were green for the wrong reason -- F1's dead-code deletion, R5's
double-multiplied percentile, and the byte-identical-candidate artifacts the cow and sheep
portfolio passes each had to diagnose after the fact. A planner is worse than any of those
if it silently stops working: it would simply return Layer A's intent and look exactly
like a healthy v1, forever.

So the watchdog tests do not merely assert "did not exceed budget" -- a planner that
never runs also never exceeds its budget. Each one first constructs the situation where a
missing check *would* overrun, confirms the mechanism engages, and only then asserts the
bound. The discrimination proofs are recorded in
`docs/research/simulation-results-planner-scoring.md`.

Run with `uv run pytest tests/test_planner.py -v` from the repository root.
"""

import os
import sys
import time
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from kaggle_environments import make  # noqa: E402

from agent import constants, planner, portfolio, routing, state  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}
_LIVE_CONFIG = {"townCenterSellInterval": 24, "episodeSteps": 30 * constants.TURNS_PER_DAY}


def _fresh_state(seed=1, advance_to_hour=0, advance_days=0):
    """A real mid-episode `ParsedState`, driven by the shipped v1 stack.

    Real state rather than a hand-built fixture: the planner deep-copies and steps
    whatever it is given through the actual engine, so a synthetic board would test the
    test's idea of a farm rather than the engine's.
    """
    env = make("kaggriculture", configuration={
        "episodeSteps": 30 * constants.TURNS_PER_DAY, "seed": seed,
        "townCenterSellInterval": 24}, debug=False)
    env.reset(2)
    router_state = routing.RouterState()
    metrics = EpisodeMetrics(strategy_tag="test", opponent="pass", player_index=0)
    target = advance_days * constants.TURNS_PER_DAY + advance_to_hour
    while not env.done:
        parsed = state.parse_observation(env.state[0].observation)
        if parsed.step >= target:
            return parsed
        action, router_state = routing.route_turn(
            parsed, portfolio.decide(parsed), metrics, router_state)
        env.step([action, _PASS_ACTION])
    raise AssertionError("episode ended before reaching the requested step")


# --------------------------------------------------------------------------
# The safety property: every abort path returns Layer A's intent unchanged
# --------------------------------------------------------------------------

def test_cold_gate_declines_to_plan_and_returns_layer_a_intent():
    """Checkpoint 1. Remembered cost above budget => do not start at all.

    Discrimination: with `worst_candidate_ms = 0` (a fresh state) the same call evaluates
    a full candidate set and takes real time, which the second half asserts. If the cold
    gate were removed, the first half would take hundreds of ms instead of ~0 and would
    fail on both the elapsed-time and `turns_skipped` assertions.
    """
    parsed = _fresh_state(advance_days=6)
    base = portfolio.decide(parsed)

    gated = planner.PlannerState()
    gated.worst_candidate_ms = planner._PLANNER_BUDGET_MS  # x1.25 > budget
    started = time.perf_counter()
    intent, gated = planner.plan(parsed, base, gated, _LIVE_CONFIG)
    elapsed_ms = (time.perf_counter() - started) * 1000.0

    assert intent is base, "cold gate must return Layer A's intent object unchanged"
    assert gated.turns_skipped == 1
    assert gated.candidates_evaluated == 0
    assert elapsed_ms < 5.0, f"cold gate must not do real work, took {elapsed_ms:.1f} ms"

    # Control: the same state WITHOUT the remembered cost does plan, proving the
    # assertion above is not passing simply because planning never happens here.
    live = planner.PlannerState()
    intent2, live = planner.plan(parsed, base, live, _LIVE_CONFIG)
    assert live.candidates_evaluated > 0, "control: planner must actually run here"
    assert live.turns_skipped == 0


def test_between_candidate_check_stops_early_and_keeps_best_so_far():
    """Checkpoint 2. A budget that fits some but not all candidates must stop cleanly.

    Discrimination: the assertion is two-sided. `0 < evaluated < offered` fails both if
    the check is absent (all candidates evaluated, budget blown) and if the cold gate is
    over-eager (nothing evaluated at all).
    """
    parsed = _fresh_state(advance_days=6)
    base = portfolio.decide(parsed)
    offered = len(planner.candidate_adjustments(base))
    assert offered > 3, "fixture must offer enough candidates for a partial run"

    warm = planner.PlannerState()
    _, warm = planner.plan(parsed, base, warm, _LIVE_CONFIG)   # learn a real cost
    per_candidate = warm.worst_candidate_ms
    assert per_candidate > 0

    partial = planner.PlannerState()
    partial.worst_candidate_ms = per_candidate
    # 1.5x one candidate: enough to finish the first, not enough to predict a second.
    # Sized this tightly on purpose -- see the discrimination note below.
    budget = per_candidate * 1.5
    original_budget = planner._PLANNER_BUDGET_MS
    planner._PLANNER_BUDGET_MS = budget
    try:
        started = time.perf_counter()
        intent, partial = planner.plan(parsed, base, partial, _LIVE_CONFIG)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
    finally:
        planner._PLANNER_BUDGET_MS = original_budget

    assert 0 < partial.candidates_evaluated < offered, (
        f"expected a partial sweep, got {partial.candidates_evaluated} of {offered}")
    assert partial.bail_events >= 1
    # **This is the assertion that makes the test discriminate**, and it was added after
    # a mutation run showed the first version passing with the between-candidate check
    # deleted. With the check gone the planner starts a candidate it cannot finish, the
    # intra-rollout deadline catches it instead, and every other assertion here still
    # holds -- the two guards are indistinguishable by outcome alone. They differ in one
    # place: only the intra-rollout path abandons a partly-run candidate. Requiring zero
    # abandonments therefore pins the bail to the between-candidate check specifically.
    assert partial.candidates_abandoned == 0, (
        "the between-candidate check must stop BEFORE starting a candidate it cannot "
        "afford; an abandonment here means the intra-rollout deadline caught it instead")
    assert elapsed_ms <= budget * 1.6, (
        f"stopped late: {elapsed_ms:.1f} ms against a {budget:.1f} ms budget")
    assert hasattr(intent, "cow_target"), "must still return a legal DayIntent"


def test_intra_rollout_deadline_abandons_the_candidate_unscored():
    """Checkpoint 3. A deadline crossed mid-rollout aborts that rollout.

    This is the check that a between-candidate test cannot cover: a rollout is atomic
    once started, so only an in-loop deadline can bound a single over-running candidate.

    Discrimination is direct -- `_rollout` is called with a deadline already in the past,
    so a missing in-loop check means it runs to completion and returns a float instead of
    raising. The control below (deadline far in the future) proves the same call succeeds
    when there is time, so the raise is caused by the deadline and not by a broken
    fixture.
    """
    parsed = _fresh_state(advance_days=6)
    base = portfolio.decide(parsed)
    snapshot = planner._snapshot(parsed)

    past = time.perf_counter() * 1000.0 - 1.0
    with pytest.raises(planner.DeadlineExceeded):
        planner._rollout(snapshot, base, 1, past, {}, _LIVE_CONFIG)

    future = time.perf_counter() * 1000.0 + 60_000.0
    score = planner._rollout(snapshot, base, 1, future, {}, _LIVE_CONFIG)
    assert isinstance(score, float), "control: the same rollout must complete when in time"


def test_planner_contains_its_own_exceptions_and_falls_back_to_layer_a(monkeypatch):
    """`main.py`'s guard turns a raising turn into PASS, forfeiting 240+ unit-actions.

    A planner fault must therefore cost only the search, never the turn. Discrimination:
    the injected fault is unconditional, so if `plan` did not catch it the test would
    error out rather than fail an assertion.
    """
    parsed = _fresh_state(advance_days=6)
    base = portfolio.decide(parsed)

    def explode(*args, **kwargs):
        raise RuntimeError("injected planner fault")

    monkeypatch.setattr(planner, "_rollout", explode)
    planner_state = planner.PlannerState()
    intent, planner_state = planner.plan(parsed, base, planner_state, _LIVE_CONFIG)

    assert intent is base, "a fault must return Layer A's intent object unchanged"
    assert planner_state.fault_events == 1
    assert planner_state.chosen is None


def test_every_abort_path_returns_a_legal_unmodified_layer_a_intent():
    """The safety property stated as one assertion over all three checkpoints at once."""
    parsed = _fresh_state(advance_days=6)
    base = portfolio.decide(parsed)

    cold = planner.PlannerState()
    cold.worst_candidate_ms = 10_000.0
    cold_intent, _ = planner.plan(parsed, base, cold, _LIVE_CONFIG)

    original_budget = planner._PLANNER_BUDGET_MS
    planner._PLANNER_BUDGET_MS = 0.0001
    try:
        starved_intent, _ = planner.plan(parsed, base, planner.PlannerState(), _LIVE_CONFIG)
    finally:
        planner._PLANNER_BUDGET_MS = original_budget

    for label, intent in (("cold gate", cold_intent), ("zero budget", starved_intent)):
        assert intent is base, f"{label} must return Layer A's intent unchanged"


# --------------------------------------------------------------------------
# Candidate diversity -- the byte-identical-candidate defect class
# --------------------------------------------------------------------------

def test_every_candidate_differs_from_the_baseline():
    """No candidate may be byte-identical to Layer A's intent.

    This is the regression guard for the defect that made the original geese-era
    candidate shape worthless: `n_geese_to_buy` perturbed a target that is 0
    unconditionally, so every "candidate" was the baseline and the search was a no-op
    that still cost a full rollout each.

    Shown to discriminate in `test_candidate_diversity_check_catches_a_dead_axis` below,
    which reintroduces exactly that defect and asserts this check catches it.
    """
    for day in (0, 3, 5, 12, 18, 24):
        parsed = _fresh_state(advance_days=day)
        base = portfolio.decide(parsed)
        adjustments = planner.candidate_adjustments(base)
        baseline_key = planner._intent_key(base)

        assert adjustments[0] is planner.BASELINE, "candidate 0 must be Layer A's intent"
        assert planner._intent_key(adjustments[0].apply(base)) == baseline_key

        seen = {baseline_key}
        for adjustment in adjustments[1:]:
            key = planner._intent_key(adjustment.apply(base))
            assert key != baseline_key, (
                f"day {day}: '{adjustment.label}' is byte-identical to the baseline")
            assert key not in seen, f"day {day}: '{adjustment.label}' duplicates another"
            seen.add(key)


def test_candidate_diversity_check_catches_a_dead_axis():
    """Prove the diversity check above is not vacuous, by reintroducing the real defect.

    `geese_target` is 0 unconditionally since Phase 4b, so perturbing it by -1 clamps
    straight back to 0 -- exactly the dead axis the original design shipped. If
    `candidate_adjustments` ever stops deduplicating, this is what it would let through.
    """
    parsed = _fresh_state(advance_days=6)
    base = portfolio.decide(parsed)
    assert base.geese_target == 0, "fixture assumption: geese are zeroed since Phase 4b"

    dead = planner.Adjustment("geese_target", max(0, base.geese_target - 1), "geese-1")
    assert planner._intent_key(dead.apply(base)) == planner._intent_key(base), (
        "the dead axis must be byte-identical -- otherwise this proof tests nothing")

    # The shipped enumeration must never offer it.
    labels = [a.label for a in planner.candidate_adjustments(base)]
    assert not any("geese" in label for label in labels), (
        f"geese_target must not be a search axis, got {labels}")


def test_perturbing_each_live_axis_changes_the_intent():
    """Each axis the planner searches must be one Layer B actually reads and acts on."""
    parsed = _fresh_state(advance_days=18)
    base = portfolio.decide(parsed)
    adjustments = planner.candidate_adjustments(base)
    fields = {a.field_name for a in adjustments if a.field_name}

    assert "cow_target" in fields
    assert "hire_hands" in fields
    assert "land_target" in fields
    assert "geese_target" not in fields, "dead axis (Phase 4b)"
    assert "sell_floor" not in fields, "section 1.8's posture owns this"

    routing_source = open(
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "agent", "routing.py"), encoding="utf-8").read()
    for field_name in fields:
        assert f"intent.{field_name}" in routing_source, (
            f"'{field_name}' is searched but never read by Layer B -- a dead axis")


# --------------------------------------------------------------------------
# Rollout mechanics
# --------------------------------------------------------------------------

def test_rollout_env_carries_info_for_the_day_boundary():
    """`_end_of_day` reads `env.info["seed"]`; a 1-day rollout always crosses one.

    Discrimination: deleting `info` from the stub makes `_rollout` raise
    `AttributeError`, which is exactly how this was originally found.
    """
    env = planner._RolloutEnv(_LIVE_CONFIG)
    assert isinstance(env.info, dict) and "seed" in env.info
    assert env.configuration["townCenterSellInterval"] == 24, (
        "rollouts must use the LIVE configuration, not constants.py's default of 12")


def test_rollout_uses_live_configuration_not_package_defaults():
    """Section 6.8: the live game runs `townCenterSellInterval: 24`, the package default
    is 12, and melon is the only product whose sole sink is the town centre. A rollout
    built from the default would simulate double melon absorption."""
    assert constants.TOWN_CENTER_SELL_INTERVAL == 12, "fixture assumption"
    from_live = planner._RolloutEnv({"townCenterSellInterval": 24})
    from_none = planner._RolloutEnv(None)
    assert from_live.configuration["townCenterSellInterval"] == 24
    assert from_none.configuration["townCenterSellInterval"] == 12, (
        "with no configuration supplied the constant is the documented fallback")


def test_rollout_does_not_mutate_the_live_observation():
    """`interpreter()` mutates in place, so the planner must hand it copies only."""
    parsed = _fresh_state(advance_days=6)
    base = portfolio.decide(parsed)
    before_money = parsed.my_farm["money"]
    before_shed = dict(parsed.private["shed"])
    before_inventory = dict(parsed.market["inventory"])

    snapshot = planner._snapshot(parsed)
    planner._rollout(snapshot, base, 1, None, {}, _LIVE_CONFIG)

    assert parsed.my_farm["money"] == before_money
    assert dict(parsed.private["shed"]) == before_shed
    assert dict(parsed.market["inventory"]) == before_inventory


def test_rollout_passes_a_throwaway_metrics_object(monkeypatch):
    """Follow-up N6: `metrics` is the one object `route_turn` mutates, so a discarded
    hypothetical branch must not write into the live episode's health counters."""
    parsed = _fresh_state(advance_days=6)
    base = portfolio.decide(parsed)
    seen = []
    original = routing.route_turn

    def spy(parsed_state, intent, metrics, router_state):
        seen.append(metrics)
        return original(parsed_state, intent, metrics, router_state)

    monkeypatch.setattr(routing, "route_turn", spy)
    live_metrics = EpisodeMetrics(strategy_tag="live", opponent="x", player_index=0)
    planner._rollout(planner._snapshot(parsed), base, 1, None, {}, _LIVE_CONFIG)

    assert seen, "rollout must drive Layer B"
    assert all(m is not live_metrics for m in seen)
    assert all(m.strategy_tag == "rollout" for m in seen)


# --------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------

def test_score_credits_capital_so_investment_is_not_scored_as_loss():
    """The defect that made the first implementation lose to v1 by $11,312.

    Discrimination: the assertion compares a farm holding a cow against the same farm
    with the cow removed and its cost returned as cash. A cash-only score rates those
    equal; the shipped score must rate them equal *too* -- that is the point -- while a
    score that ignores capital rates the cow-holding farm $400 worse.
    """
    parsed = _fresh_state(advance_days=18)
    farm = parsed.my_farm
    private = parsed.private
    market_state = parsed.market

    with_capital = planner.score_state(farm, private, market_state)
    cash_only = float(farm["money"]) + planner._liquidation_value(
        private["shed"], market_state["inventory"])

    held_capital = planner._capital_value(farm, private)
    assert held_capital > 0, "fixture must hold some capital by day 18"
    assert with_capital > cash_only, "capital must be credited, not ignored"
    assert with_capital >= cash_only + held_capital - 1e-6


def test_score_values_shed_marginally_not_at_spot_price():
    """CLAUDE.md rule 9 inside the search: dumping N units does not realise N x spot."""
    inventory = {item: constants.MARKET_I0 for item in constants.PRODUCTS}
    shed = {"MELON": 40}
    marginal = planner._liquidation_value(shed, inventory)
    spot = 40 * planner.market.price("MELON", constants.MARKET_I0)
    assert marginal < spot, "40 melons must not be valued at 40 x the first unit's price"


def test_standing_yield_counts_existing_units_but_never_forecasts_growth():
    """`yield_units` already on a tile is banked production; an empty tile is worth 0."""
    inventory = {item: constants.MARKET_I0 for item in constants.PRODUCTS}
    grown = {"tiles": [[{"kind": "PLANT", "crop": "WHEAT", "yield_units": 3}]]}
    empty = {"tiles": [[{"kind": "PLANT", "crop": "WHEAT", "yield_units": 0}]]}
    assert planner._standing_yield_value(grown, inventory) > 0
    assert planner._standing_yield_value(empty, inventory) == 0


# --------------------------------------------------------------------------
# Integration and state hygiene
# --------------------------------------------------------------------------

def test_plan_searches_only_at_the_day_boundary_and_replays_its_choice():
    """Hour 0 searches; later hours re-apply the chosen adjustment to a fresh Layer A
    intent, so Layer A's within-day adaptation (section 1.8's melon posture) survives."""
    parsed = _fresh_state(advance_days=6, advance_to_hour=0)
    base = portfolio.decide(parsed)
    planner_state = planner.PlannerState()
    planner.plan(parsed, base, planner_state, _LIVE_CONFIG)
    assert planner_state.turns_planned == 1

    later = _fresh_state(advance_days=6, advance_to_hour=5)
    before = planner_state.turns_planned
    planner.plan(later, portfolio.decide(later), planner_state, _LIVE_CONFIG)
    assert planner_state.turns_planned == before, "must not re-search mid-day"


def test_planner_state_is_threaded_not_hidden_module_state():
    """Same contract as `RouterState`: two independent states must not interfere."""
    parsed = _fresh_state(advance_days=6)
    base = portfolio.decide(parsed)
    first = planner.PlannerState()
    second = planner.PlannerState()
    planner.plan(parsed, base, first, _LIVE_CONFIG)
    assert first.turns_planned == 1
    assert second.turns_planned == 0, "state must not leak between instances"


def test_observe_turn_records_our_own_market_volume():
    """Drift needs our own sells subtracted out, or it double-counts what the rollout
    already simulates directly."""
    parsed = _fresh_state(advance_days=6)
    planner_state = planner.PlannerState()
    action = {"farmer": ["PASS"], "hands": [],
              "market": [["SELL", "MILK", "3"], ["BUY_PRODUCT", "WHEAT", "5"]]}
    planner.observe_turn(parsed, action, planner_state)
    _, _, sells, buys = planner_state.market_history[-1]
    assert sells["MILK"] == 3
    assert buys["WHEAT"] == 5


def test_drift_falls_back_to_zero_for_floored_products():
    """A sale at the $1 floor does not move market inventory, so opponent volume is
    unidentifiable there. Section 2.3 requires zero drift rather than a guess.

    **The first version of this test asserted `drift == {}` for every product at an
    absurd inventory and failed on WHEAT and EGG — correctly.** Those two use
    `above_func: log` with `above_target: 0.20` and are *un-crashable* (section 1.3):
    egg still prices around $38 after 800 units sold, so no inventory floors them and
    their volume stays perfectly identifiable. The planner was right and the test's
    premise was wrong. Rewritten to assert the real property: crashable products drop
    out, un-crashable ones stay in and report their genuine (here zero) drift.
    """
    parsed = _fresh_state(advance_days=6)
    planner_state = planner.PlannerState()
    floored = 10 ** 9
    for step in (100, 101):
        planner_state.market_history.append(
            (step, {item: floored for item in constants.PRODUCTS}, {}, {}))
    drift = planner._estimate_drift(parsed, planner_state)

    crashable = [item for item in ("MELON", "MILK", "WOOL", "CARROT")
                 if planner.market.price(item, floored) <= constants.PRICE_FLOOR]
    assert crashable, "fixture assumption: some products must actually floor"
    for item in crashable:
        assert item not in drift, (
            f"{item} prices at the floor, so its volume is unidentifiable and it must "
            f"contribute no drift")

    for item in ("WHEAT", "EGG"):
        assert planner.market.price(item, floored) > constants.PRICE_FLOOR, (
            f"{item} is documented un-crashable (section 1.3)")
        assert drift.get(item) == 0.0, (
            f"{item} never floors, so it stays identifiable and reports real drift")


def test_plan_actually_wires_the_deadline_into_the_rollout():
    """**Added by the 2026-08-14 review.** Checkpoint 3 must be *wired*, not just present.

    `test_intra_rollout_deadline_abandons_the_candidate_unscored` calls `_rollout`
    directly with an explicit deadline, so it proves the mechanism works but says nothing
    about whether `plan` passes one. A reviewer mutation that replaced `deadline_ms` with
    `None` at the call site broke **no test at all** -- checkpoint 3 could have been
    silently unwired in production with the suite fully green.

    Discrimination: spies on `_rollout`'s `deadline_ms` argument. Passing `None` (the
    mutation) fails the `is not None` assertion; passing a stale or absurd deadline fails
    the bounds check.
    """
    parsed = _fresh_state(advance_days=6)
    base = portfolio.decide(parsed)
    seen = []
    original = planner._rollout

    def spy(snapshot, intent, days, deadline_ms, drift, configuration):
        seen.append(deadline_ms)
        return original(snapshot, intent, days, deadline_ms, drift, configuration)

    planner._rollout = spy
    try:
        started_ms = time.perf_counter() * 1000.0
        planner.plan(parsed, base, planner.PlannerState(), _LIVE_CONFIG)
    finally:
        planner._rollout = original

    assert seen, "plan must actually run rollouts here"
    for deadline in seen:
        assert deadline is not None, (
            "plan passed deadline_ms=None -- the intra-rollout deadline is unwired")
        assert started_ms < deadline <= started_ms + planner._PLANNER_BUDGET_MS + 5.0, (
            f"deadline {deadline} is not one budget ahead of the start")


def test_main_resets_planner_state_between_episodes():
    """**Added by the 2026-08-14 review.** Stale cost memory must not cross episodes.

    `main.py` reuses its module globals when a harness runs a second episode in the same
    process, detected by the step counter going backwards. `PlannerState` carries
    `worst_candidate_ms` and a market history that describe the *previous* episode's
    hardware and market; carrying either forward would arm the cold gate on stale
    evidence and could suppress planning for a whole episode.

    A reviewer mutation deleting the reset line broke no test:
    `test_planner_state_is_threaded_not_hidden_module_state` proves two *instances* do not
    interfere, which is a different property. This asserts the reset itself.
    """
    import main
    main._planner_state.worst_candidate_ms = 12_345.0
    main._planner_state.turns_planned = 99
    main._last_step = 500              # force the "step went backwards" branch

    env = make("kaggriculture", configuration={
        "episodeSteps": 2 * constants.TURNS_PER_DAY, "seed": 1,
        "townCenterSellInterval": 24}, debug=False)
    env.reset(2)
    main._decide_turn(env.state[0].observation)

    assert main._planner_state.worst_candidate_ms == 0.0, (
        "planner state must be reset when a new episode reuses the process")
    assert main._planner_state.turns_planned == 0
    assert main._planner_state.market_history == []


def test_planner_is_disabled_in_main_and_main_therefore_behaves_as_v1():
    """The master switch is OFF, so the shipped agent is byte-for-byte v1's behaviour.

    Guards the exact regression this phase's evidence forbids: v2 loses head-to-head, so
    an accidental flip of `_PLANNER_ENABLED` must be caught by the suite, not by the
    ladder. Flipping it is legitimate — but only alongside a fresh >=50-episode
    head-to-head, which is what this test's failure message points at.
    """
    import main
    assert main._PLANNER_ENABLED is False, (
        "Layer C must ship disabled until a >=50-episode head-to-head shows v2 beating "
        "v1; see docs/research/simulation-results-planner-scoring.md")


def test_main_agent_accepts_configuration_and_still_works_with_one_argument():
    """The harness truncates the argument list to the agent's own `co_argcount`, so the
    two-parameter signature is what makes the live configuration visible at all."""
    import main
    assert main.agent.__code__.co_argcount == 2, (
        "agent() must declare (obs, configuration) or the harness discards the config")
    env = make("kaggriculture", configuration={
        "episodeSteps": 2 * constants.TURNS_PER_DAY, "seed": 1,
        "townCenterSellInterval": 24}, debug=False)
    env.reset(2)
    obs = env.state[0].observation
    assert isinstance(main.agent(obs), dict), "single-argument call must still work"
