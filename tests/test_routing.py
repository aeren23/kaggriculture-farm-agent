"""Phase 3: full-episode integration tests for agent/routing.py's priority
loop, dispatch, and market orders against the real `kaggle_environments`
engine. No `main.py` wiring -- that is Phase 4/5 scope; this drives
`routing.route_turn` directly, the same pattern `tests/test_actions.py`
used for guards in isolation.

Run with `uv run pytest tests/test_routing.py -v` from the repository root.

Known residual risk, measured and not hidden (docs/rules/logging-standards.md
norm -- report what was measured, e.g. docs/research/simulation-results.md's
"0/100 runs meet Phase 3's zero-loss bar" precedent): this module does not
reach zero plant/animal losses on every seed. **An earlier version of this
docstring blamed the whole residual on one cause -- section 6.5's feed-security
buffer versus bursty WHEAT production -- and claimed raising that buffer had to
be reverted because it delayed the resolved "day 4 onward: first geese"
opening. The 2026-08-09 review disproved both halves and the fixes landed;
what follows is the corrected account.**

The residual was never one population, it was two:

1. **A real routing defect (fixed).** Section 2.2's step-5 `DELIVER` tier was
   never implemented. Harvested goods only reached the shed via a fallback for
   units with *no* assignment, itself gated on a global "is any animal unfed"
   condition unrelated to the acting unit's own task -- so a unit that had
   harvested wheat refused to bank it and idled while FEED-assigned units idled
   against an empty shed. Measured: 68 such turns on seed 3, animals starving
   beside 20 units of undelivered wheat. `DELIVER` is now a first-class tier.
2. **Genuine end-of-season supply exhaustion (not fixed, and largely not worth
   fixing).** WHEAT's planting cutoff falls on day 26 (section 2.5), so feed
   production winds down before the season ends on day 29. **20 of the 22
   remaining animal losses across a 15-seed sweep occur on or after day 25**,
   with zero wheat in the shed, in any unit's inventory, or standing
   harvestable. Because `reward = farms[player]["money"]` and a live animal
   scores nothing at game end, an animal lost on day 27 forfeits only its last
   one or two eggs. This is Phase 4's pacing question (how large a herd to
   carry into the final week), not a Phase 3 dispatch failure.

Measured under Layer A as shipped in Phase 4 (`portfolio.decide`, CLAUDE.md rule 7),
8 seeds vs `pass`: **plant losses 0 on every seed** (Phase 3's residual is gone --
the assignment-order fix landed in Phase 4 takes plants watered by their own planter
from 46.9% to 100.0%), `postcondition_failures` and `shed_discard_events` **0/8**, mean
money **~$40,464** against Phase 3's ~$20,086.

Animal losses were **higher**, not lower under that configuration: 19 across 8 seeds
(mean 2.4, max 5) against Phase 3's mean 1.47, driven by end-of-season starvation after
wheat's day-26 cutoff. This is history, not the current figure -- see the correction
below.

> **Re-measured 2026-08-11 (CLAUDE.md rule 7 -- same configuration: this module's
> `_run_episode` helper, `portfolio.decide` as shipped, 8 seeds, `pass` opponent,
> package-default `townCenterSellInterval` since this file does not override it).**
> Section 1.6's portfolio changed from a geese-centric to a cow-centric core engine
> (`docs/research/simulation-results-cow-portfolio.md`) after the figures above were
> recorded. Re-run rather than assumed unchanged:
>
> | | geese-centric (above, historical) | cow-centric (current) |
> |---|---|---|
> | mean money | ~$40,464 | **~$64,557** |
> | animal losses, 8 seeds | 19 total (mean 2.4, max 5) | **0 total, every seed** |
> | plant losses / health gate | 0 / clean | 0 / clean, unchanged |
>
> **Animal losses did not just improve, they went to exactly zero** -- consistent with
> the cow re-evaluation's mirror-arm finding (2.4 -> 0.0), and now confirmed through this
> project's actual test harness rather than only the research script that produced the
> decision. The "money roughly doubled, losses roughly doubled" trade the paragraph above
> described no longer describes what ships: money is up ~60% further and the animal-loss
> trade is gone, not merely smaller. `test_seed_*_zero_losses` and
> `test_multi_seed_loss_rate_bounded`'s bounds are unchanged (all zero was always inside
> their stated tolerance) but now hold as exact zeros rather than at their tolerance
> boundary; see each test for specifics.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from kaggle_environments import make  # noqa: E402

from agent import constants, portfolio, routing, state, telemetry  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

_EPISODE_STEPS = 30 * 24
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def _run_episode(seed: int, episode_steps: int = _EPISODE_STEPS):
    """Drive `routing.route_turn` for a full episode against a `pass` opponent.

    Returns `(env, metrics, collected, plant_action_count, market_orders_by_turn,
    guard_trips_by_action)` so different tests can each check their own slice
    without re-running the (cheap, ~1-2s) episode. `guard_trips_by_action`
    breaks `metrics.guard_trips` down by the action name each trip was
    recorded under (`EpisodeMetrics.record_guard_trip` accepts but does not
    itself aggregate this -- see its docstring), via a scoped monkeypatch, so
    tests can tell a real per-unit rejection (FEED/WATER/...) apart from
    `MARKET_ORDER`, which is deliberate per-turn queue-cap truncation
    (agent-design.md section 2.2), not a wasted action.
    """
    env = make("kaggriculture", configuration={"episodeSteps": episode_steps, "seed": seed}, debug=False)
    env.reset(2)
    router_state = routing.RouterState()
    metrics = EpisodeMetrics(strategy_tag="phase3", opponent="pass", player_index=0)

    guard_trips_by_action: dict[str, int] = {}
    original_record_guard_trip = EpisodeMetrics.record_guard_trip

    def _tracking_record_guard_trip(self, action_name):
        guard_trips_by_action[action_name] = guard_trips_by_action.get(action_name, 0) + 1
        original_record_guard_trip(self, action_name)

    EpisodeMetrics.record_guard_trip = _tracking_record_guard_trip
    try:
        plant_action_count = 0
        market_orders_by_turn = []
        while not env.done:
            obs0 = env.state[0].observation
            parsed = state.parse_observation(obs0)
            # Layer A as shipped in Phase 4. These are integration tests, so they must
            # exercise the configuration that actually ships -- `default_intent` is the
            # superseded Phase 3 placeholder (CLAUDE.md rule 7).
            intent = portfolio.decide(parsed)
            action0, router_state = routing.route_turn(parsed, intent, metrics, router_state)

            unit_actions = [action0["farmer"], *action0["hands"]]
            plant_action_count += sum(1 for a in unit_actions if a and a[0] == "PLANT")
            market_orders_by_turn.append(action0["market"])

            env.step([action0, _PASS_ACTION])
    finally:
        EpisodeMetrics.record_guard_trip = original_record_guard_trip

    collected = telemetry.collect_episode_metrics(env, 0, "phase3", "pass")
    return env, metrics, collected, plant_action_count, market_orders_by_turn, guard_trips_by_action


# --- Loss-avoidance: the done-means bar -----------------------------------

def test_seed_1_zero_losses():
    """A clean reference seed: exact zero on every loss signal, and both
    silent-no-op counter sources stay under the done-means budget of
    <5/episode -- `collected.postcondition_failures` (the post-hoc reactive
    count) directly, and `metrics.guard_trips` (the live proactive count)
    once its one expected, by-design contributor is excluded: per-turn
    `maxMarketOrdersPerTurn` queue-cap truncation is itself recorded as a
    guard trip on purpose (agent-design.md section 2.2 -- "record each drop
    as a guard trip instead of losing it silently on our end too"), not a
    wasted unit action. Every *other* guard (FEED/WATER/PLANT/...) must stay
    under 5, which is the bar this counter source is actually meant to police.
    """
    _, metrics, collected, _, _, guard_trips_by_action = _run_episode(seed=1)
    assert collected.postcondition_failures == 0
    assert collected.plants_lost_unwatered == 0
    assert collected.animals_lost_unfed == 0
    assert collected.shed_discard_events == 0
    non_market_guard_trips = metrics.guard_trips - guard_trips_by_action.get("MARKET_ORDER", 0)
    assert non_market_guard_trips < 5, (
        f"non-market guard trips={non_market_guard_trips} (breakdown={guard_trips_by_action}) -- "
        "these are real per-unit action rejections, not queue-cap truncation"
    )


def test_seed_3_zero_losses():
    """A second clean seed, so the zero-loss result is not a one-seed fluke."""
    _, _, collected, _, _, _ = _run_episode(seed=3)
    assert collected.postcondition_failures == 0
    assert collected.plants_lost_unwatered == 0
    assert collected.animals_lost_unfed == 0
    assert collected.shed_discard_events == 0


def test_multi_seed_loss_rate_bounded():
    """Aggregate honesty check across a broad seed sample.

    **Re-measured 2026-08-11 after section 1.6's cow-centric portfolio change** (see the
    module docstring's correction). Animal losses on this 8-seed sample are now an exact
    0/8, not merely bounded -- tightened from `<= 7`/`< 3.5` (measured against the
    superseded geese-centric policy's 19-total/mean-2.4 result) to match, the same way
    B1/B2 tightened this bound from 12/seed and mean 6.0 previously. Per-seed and mean
    are asserted together as exact zero (matching how plant losses are already asserted
    just below) rather than left with slack, precisely so that if a future change
    reintroduces even one isolated loss -- plausible, since the underlying cause (feed
    exhaustion after WHEAT's day-26 cutoff) still exists structurally -- both assertions
    fail together instead of the per-seed check silently tolerating what the mean check
    would have caught. If these need relaxing again, that is a signal to investigate,
    not to raise the number.
    """
    seeds = [1, 2, 3, 4, 5, 6, 7, 8]
    total_plants_lost = 0
    total_animals_lost = 0
    for seed in seeds:
        _, _, collected, _, _, _ = _run_episode(seed=seed)
        assert collected.postcondition_failures == 0, f"seed={seed}: telemetry-detected silent no-op"
        assert collected.shed_discard_events == 0, f"seed={seed}: shed discard (Phase 3's done-means bar)"
        assert collected.plants_lost_unwatered == 0, f"seed={seed}: {collected.plants_lost_unwatered} plants lost"
        assert collected.animals_lost_unfed == 0, f"seed={seed}: {collected.animals_lost_unfed} animals lost"
        total_plants_lost += collected.plants_lost_unwatered
        total_animals_lost += collected.animals_lost_unfed
    mean_plants = total_plants_lost / len(seeds)
    mean_animals = total_animals_lost / len(seeds)
    assert mean_plants == 0.0, f"mean plants lost/episode={mean_plants:.2f}"
    assert mean_animals == 0.0, f"mean animals lost/episode={mean_animals:.2f}"


# --- PLANT firing rate (this phase's harness bug: zero PLANT firing) ------

def test_plant_fires_at_a_reasonable_rate():
    """Regression guard for the earlier finding that PLANT can fire zero times
    all season when it is treated as a fallback tier instead of a reserved
    grower-share tier (section 2.2/6.5). 30 days x >=1 real plant per day is a
    conservative floor -- measured runs plant dozens of times across the season.
    """
    _, _, _, plant_action_count, _, _ = _run_episode(seed=3)
    assert plant_action_count >= 30, f"only {plant_action_count} PLANT actions fired across 30 days"


# --- DELIVER tier (B2 regression) -----------------------------------------

def test_deliver_tier_is_in_the_priority_order_below_harvest():
    """Section 2.2 step 5 puts `DELIVER` after harvest and before plant/build.
    It was absent entirely until the 2026-08-09 review."""
    order = routing._TIER_ORDER
    assert "DELIVER" in order, "section 2.2's step-5 deliver tier is missing"
    assert order.index("HARVEST") < order.index("DELIVER") < order.index("BUILD")
    assert order.index("DELIVER") < order.index("PLANT")
    assert "DELIVER" in routing._GROWER_TIER_ORDER, "growers strand goods too"


def test_wheat_is_never_stranded_in_inventory_while_animals_starve():
    """The B2 defect, as a behavioural guard rather than a structural one.

    Before `DELIVER` existed, a unit holding wheat with no assignment hit a
    fallback that refused to bank wheat whenever *any* animal was unfed --
    a global condition unrelated to that unit's own task. The wheat never
    reached the shed, so `FEED`-assigned units (which can only `PICKUP` from
    the shed) idled too. Measured 68 such turns on seed 3 before the fix.

    Counts turns where some unit holds wheat, emits `PASS`, and at least one
    animal is unfed -- the exact signature of the deadlock.
    """
    env = make("kaggriculture", configuration={"episodeSteps": _EPISODE_STEPS, "seed": 3}, debug=False)
    env.reset(2)
    router_state = routing.RouterState()
    metrics = EpisodeMetrics(strategy_tag="phase3", opponent="pass", player_index=0)

    stranded_turns = 0
    while not env.done:
        parsed = state.parse_observation(env.state[0].observation)
        farm, private = parsed.my_farm, parsed.private
        action, router_state = routing.route_turn(parsed, routing.default_intent(parsed.day), metrics, router_state)
        unit_actions = [action["farmer"], *action["hands"]]
        animals_unfed = any(
            isinstance(tile, dict) and tile.get("animal") and not tile.get("fed_today")
            for row in farm["tiles"] for tile in row
        )
        if animals_unfed:
            for index, unit_action in enumerate(unit_actions):
                inventory = private["inventories"][index] if index < len(private["inventories"]) else {}
                if inventory.get("WHEAT", 0) > 0 and unit_action and unit_action[0] == "PASS":
                    stranded_turns += 1
                    break
        env.step([action, _PASS_ACTION])

    assert stranded_turns == 0, (
        f"{stranded_turns} turns with wheat idle in a unit's inventory while animals went unfed "
        "-- the DELIVER tier is not banking harvested feed"
    )


# --- Land-purchase order: BUY_LAND before any BUY_ANIMAL -------------------

def test_land_purchase_precedes_animal_purchase():
    """Section 6.5's resolved opening: BUY_LAND is the game's first purchase,
    strictly before any animal. Only the first 4 days are needed -- geese are
    not targeted before day 4 (`default_intent`), so this checks the order is
    enforced by construction, not by accident of timing.
    """
    _, _, _, _, market_orders_by_turn, _ = _run_episode(seed=3, episode_steps=4 * 24)
    first_land_turn = None
    first_animal_turn = None
    for turn, orders in enumerate(market_orders_by_turn):
        for order in orders:
            if not order:
                continue
            if order[0] == "BUY_LAND" and first_land_turn is None:
                first_land_turn = turn
            if order[0] == "BUY_ANIMAL" and first_animal_turn is None:
                first_animal_turn = turn
    assert first_land_turn is not None, "BUY_LAND never fired in the first 4 days"
    if first_animal_turn is not None:
        assert first_land_turn < first_animal_turn, (
            f"BUY_LAND at turn {first_land_turn} did not precede BUY_ANIMAL at turn {first_animal_turn}"
        )


# --- Structure placement: shed-outward clustering (section 2.2a) ----------

def test_structures_cluster_near_shed():
    """Built COOP/PASTURE tiles should sit close to the shed centre, not
    scattered board-wide -- section 2.2a's dominant clustering factor
    (+15.6 coverage points). Compares mean distance of built structures
    against the mean distance of *all* unlocked tiles as the spread baseline.
    """
    env, _, _, _, _, _ = _run_episode(seed=3, episode_steps=20 * 24)
    farm = env.steps[-1][0].observation.farms[0]
    board_size = len(farm["tiles"])
    centre = routing.shed_centre(board_size)

    structure_distances = []
    all_unlocked_distances = []
    for y, row in enumerate(farm["tiles"]):
        for x, tile in enumerate(row):
            if tile == "LOCKED":
                continue
            distance = abs(x - centre[0]) + abs(y - centre[1])
            all_unlocked_distances.append(distance)
            if isinstance(tile, dict) and tile.get("kind") in ("COOP", "PASTURE"):
                structure_distances.append(distance)

    assert len(structure_distances) >= 5, "too few structures built to judge clustering"
    mean_structure_distance = sum(structure_distances) / len(structure_distances)
    mean_board_distance = sum(all_unlocked_distances) / len(all_unlocked_distances)
    assert mean_structure_distance < mean_board_distance, (
        f"structures averaged distance {mean_structure_distance:.2f} from shed, "
        f"no closer than the board-wide average of {mean_board_distance:.2f}"
    )


# --- Wall-clock: router cost is not a concern, but must stay far under actTimeout ---

def test_per_turn_wall_clock_well_under_act_timeout():
    """`EpisodeMetrics` doesn't record wall-clock on its own (that requires the
    `env.logs` path `telemetry.collect_episode_metrics` reads post-hoc) -- time
    `route_turn` directly instead, over a short episode."""
    import time
    env = make("kaggriculture", configuration={"episodeSteps": 5 * 24, "seed": 3}, debug=False)
    env.reset(2)
    router_state = routing.RouterState()
    m = EpisodeMetrics(strategy_tag="phase3", opponent="pass", player_index=0)
    turn_times = []
    while not env.done:
        obs0 = env.state[0].observation
        parsed = state.parse_observation(obs0)
        intent = routing.default_intent(parsed.day)
        t0 = time.perf_counter()
        action0, router_state = routing.route_turn(parsed, intent, m, router_state)
        turn_times.append(time.perf_counter() - t0)
        env.step([action0, _PASS_ACTION])
    turn_times.sort()
    p95 = turn_times[int(len(turn_times) * 0.95)]
    assert p95 < 0.05, f"p95 route_turn wall-clock {p95*1000:.3f}ms -- expected well under 1000ms actTimeout"


# --- Board geometry parity with the engine (N1) ---------------------------

def test_shed_geometry_matches_the_engine():
    """`routing.py` reimplements the shed geometry rather than importing it, so
    `agent/` stays stdlib-only for a live submission. Its module comment claimed
    this test existed before it did (found by the 2026-08-09 review); it does
    now. Same approach as `tests/test_constants.py`: import the engine's own
    object rather than copy-paste an expectation, so a divergence is caught
    instead of reproduced.
    """
    from kaggle_environments.envs.kaggriculture.kaggriculture import (
        _is_shed_adjacent as engine_is_shed_adjacent,
        _shed_access_tiles as engine_shed_access_tiles,
    )

    for board_size in (6, 8, 10, 12):
        assert routing.shed_access_tiles(board_size) == engine_shed_access_tiles(board_size)
        for y in range(board_size):
            for x in range(board_size):
                assert routing.is_shed_adjacent([x, y], board_size) == engine_is_shed_adjacent((x, y), board_size)


# --- Phase 3.5 regressions ------------------------------------------------

def _empty_farm(board_size=10, money=10_000.0, hands=()):
    return {
        "money": money,
        "tiles": [[None] * board_size for _ in range(board_size)],
        "farmer": [0, 0],
        "hands": [list(h) for h in hands],
        "unlocked_quadrants": ["NW"],
        "hires_today": 0,
    }


def _empty_private(n_units=1):
    return {"shed": {}, "seeds": {}, "inventories": [{} for _ in range(n_units)]}


def test_unit_standing_on_a_task_keeps_it_against_a_lower_indexed_distant_unit():
    """Phase 3.5 Fix 1: distance 0 beats unit-index order.

    Two units, one unwatered plant. Unit 0 is far away; unit 1 is standing on it.
    Under the current single-pass loop, units are assigned in index order and each
    claimed tile is marked taken, so unit 0 -- processed first -- takes the tile
    despite being 16 steps away, and unit 1 (already there) is left to do
    something else. That is the defect behind the plant->water handoff measured
    at only 44.3% self-watered (agent-design.md section 2.4a).

    Verified to discriminate: this fixture fails against the shipped single-pass
    loop and passes against the distance-0 pre-pass.
    """
    target = (8, 8)
    farm = _empty_farm(hands=[list(target)])          # unit 1 stands on the tile
    farm["farmer"] = [0, 0]                           # unit 0 is 16 steps away
    farm["tiles"][target[1]][target[0]] = {
        "kind": "PLANT", "crop": "WHEAT", "planted_day": 1,
        "watered_today": False, "consecutive_unwatered": 0, "yield_units": 0,
    }
    private = _empty_private(n_units=2)
    tasks = routing.scan_tasks(farm, day=1)
    assert tasks["WATER"] == [target], "fixture should present exactly one WATER task"

    new_state = routing.refresh_assignments(
        routing.RouterState(), farm, private, tasks,
        routing._unit_positions(farm), day=1, hour=0,
    )

    assert new_state.assignments.get(1) == ("WATER", target), (
        f"the unit standing on the tile must keep it; got {new_state.assignments}"
    )
    assert new_state.assignments.get(0) != ("WATER", target), (
        "the distant lower-indexed unit must not claim a tile another unit is standing on"
    )


def test_land_purchase_is_retried_after_an_unaffordable_day():
    """Phase 3.5 Fix 2: land intent is a standing quantity, not a one-shot day.

    The old placeholder raised a `buy_land` flag on two fixed days; when the
    day-10 attempt met $165 against a $2,000 price it was silently abandoned for
    the rest of the episode, capping the farm at 50 tiles while money reached
    $14,555 one day later (agent-design.md section 2.4a).
    """
    intent = routing.DayIntent(land_target=3)
    farm = _empty_farm(money=100.0)
    farm["unlocked_quadrants"] = ["NW", "NE"]         # one expansion already bought

    # Broke on the day the purchase would ideally happen -> no order, but no giving up.
    assert routing._land_orders(farm, intent) == []

    # Funds arrive on a later day: the same standing intent retries and succeeds.
    farm["money"] = float(constants.LAND_PRICES[1])
    assert routing._land_orders(farm, intent) == [["BUY_LAND"]]

    # Once the target is met it stops, rather than buying land it did not ask for.
    farm["unlocked_quadrants"] = ["NW", "NE", "SW"]
    farm["money"] = 100_000.0
    assert routing._land_orders(farm, intent) == []


def test_land_retry_reproduces_the_old_outcome_rather_than_a_new_one():
    """Phase 3.5's central no-op claim, as a test rather than a report line.

    The old `buy_land` day-list reached exactly 2 quadrants -- not by design but
    because day 0 happens to be affordable ($3,000 starting money against a
    $1,000 first quadrant) while the day-10 attempt met $165 against $2,000 and
    was abandoned. The retry must reproduce *that outcome*, 2 quadrants, not
    quietly expand the farm: `_LAND_TARGET_QUADRANTS` is 2 precisely so shipped
    behaviour is unchanged (agent-design.md section 2.4b).

    Driving a real episode is what makes this meaningful -- it is the end-to-end
    claim ("no Phase 3 result moved"), not just the constant's value.
    """
    env, _, collected, _, market_orders_by_turn, _ = _run_episode(seed=1, episode_steps=20 * 24)
    final_farm = env.steps[-1][0].observation.farms[0]

    assert len(final_farm["unlocked_quadrants"]) == 2, (
        f"the retry must still land on 2 quadrants, got {final_farm['unlocked_quadrants']}"
    )
    land_orders = [
        order for orders in market_orders_by_turn for order in orders
        if order and order[0] == "BUY_LAND"
    ]
    assert len(land_orders) == 1, (
        f"exactly one BUY_LAND should be issued and filled, got {len(land_orders)} -- "
        "more than one means the standing target is re-asking after it was satisfied"
    )
    # And the shipped path stays clean, which is the other half of "nothing moved".
    assert collected.postcondition_failures == 0
    assert collected.shed_discard_events == 0


def test_default_intent_holds_the_land_target_across_the_whole_opening():
    """The retry only works because the target is held every day of the opening,
    not raised on two particular days."""
    opening_targets = {routing.default_intent(day).land_target for day in range(0, 15)}
    assert opening_targets == {routing._LAND_TARGET_QUADRANTS}, (
        f"land target must be held for the whole opening, got {opening_targets}"
    )
    # It lapses at steady state -- a deliberate stop, not the one-shot failure.
    assert routing.default_intent(routing._STEADY_STATE_DAY).land_target == 1


# --- Dependency direction (CLAUDE.md rule 2 / agent-design.md section 2.6) ---

def test_routing_module_does_not_import_disallowed_modules():
    """`routing.py` may depend on `actions`, `constants`, `market`, `state`,
    `telemetry` -- never on `main` or a portfolio module that does not exist
    yet, and never touches raw obs directly (only via `state.ParsedState`)."""
    import ast

    routing_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent", "routing.py")
    with open(routing_path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename="routing.py")

    imported_agent_submodules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("agent"):
            imported_agent_submodules.add(node.module)
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("agent."):
                    imported_agent_submodules.add(alias.name)

    allowed = {"agent", "agent.actions", "agent.constants", "agent.market", "agent.state", "agent.telemetry"}
    disallowed = imported_agent_submodules - allowed
    assert not disallowed, f"agent/routing.py imports disallowed modules: {disallowed}"
