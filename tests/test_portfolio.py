"""Phase 4: Layer A (`agent/portfolio.py`).

Run with `uv run pytest tests/test_portfolio.py -v` from the repository root.

The purity test is the load-bearing one: `agent-design.md` section 2.1 requires Layer A
to be a pure function of state because Phase 6's planner replays it inside rollouts, and
a portfolio that accumulated hidden history would silently corrupt every rollout that
branched from a shared prefix.
"""

import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import constants, portfolio, routing  # noqa: E402
from agent.state import ParsedState  # noqa: E402

_BOARD = 10


def _farm(melon_tiles: int = 0, money: float = 5_000.0) -> dict:
    tiles = [[None] * _BOARD for _ in range(_BOARD)]
    for i in range(melon_tiles):
        tiles[i // _BOARD][i % _BOARD] = {
            "kind": "PLANT", "crop": "MELON", "planted_day": 1,
            "watered_today": False, "consecutive_unwatered": 0, "yield_units": 0,
        }
    return {
        "money": money, "tiles": tiles, "farmer": [0, 0], "hands": [],
        "unlocked_quadrants": ["NW"], "hires_today": 0,
    }


def _parsed(day: int, opponent_melon: int = 0, hour: int = 0) -> ParsedState:
    return ParsedState(
        player=0, step=day * 24 + hour, day=day, hour=hour,
        my_farm=_farm(), opponent_farm=_farm(melon_tiles=opponent_melon),
        market={"inventory": {p: 0 for p in ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY",
                                             "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]}},
        town={"unlocked_shops": []},
        private={"shed": {}, "seeds": {}, "inventories": [{}]},
    )


# --- Purity: the property Phase 6 depends on ------------------------------

def test_decide_is_pure_same_state_same_intent():
    """Section 2.1's hard requirement. Phase 6 replays Layer A inside rollouts."""
    parsed = _parsed(day=10, opponent_melon=7)
    first = portfolio.decide(parsed)
    second = portfolio.decide(parsed)
    assert first == second, "same state must produce the same intent"

    # And a *separately constructed* identical state must agree too -- that is what
    # rules out module-level history rather than mere idempotence.
    assert portfolio.decide(_parsed(day=10, opponent_melon=7)) == first


def test_decide_does_not_mutate_the_state_it_is_given():
    """A rollout branches from shared state; mutating it would corrupt siblings."""
    parsed = _parsed(day=20, opponent_melon=18)
    before = copy.deepcopy(parsed)
    portfolio.decide(parsed)
    assert parsed.my_farm == before.my_farm
    assert parsed.opponent_farm == before.opponent_farm
    assert parsed.private == before.private
    assert parsed.market == before.market


def test_decide_carries_no_history_across_out_of_order_calls():
    """Calling day 25 then day 3 must give day 3's answer, not a state-machine's.

    Asserted on `cow_target`, not `geese_target`: since section 1.6's 2026-08-11
    correction the goose target is unconditionally 0, so a `geese_target == 0` check
    here passes for *every* state and could no longer catch the stateful-decide bug it
    was written for. `cow_target` now carries the day-4 gating (0 before, 16 from), so a
    `decide` that returned day 25's cached answer for a day-3 query fails this line --
    which is the point of the test.
    """
    portfolio.decide(_parsed(day=25))
    early = portfolio.decide(_parsed(day=3))
    assert early == portfolio.decide(_parsed(day=3))
    assert early.cow_target == 0, "day 3 precedes section 6.5's day-4 first animals"


# --- Targets are standing quantities, never one-shot flags -----------------

def test_every_purchase_target_is_a_quantity_not_a_boolean():
    """Phase 3.5's bug class: a one-shot flag silently gives up when funds are short.
    Layer B re-derives `target - held` each turn, so integers retry for free."""
    intent = portfolio.decide(_parsed(day=10))
    for field in ("hire_hands", "land_target", "geese_target", "sheep_target", "cow_target"):
        value = getattr(intent, field)
        assert isinstance(value, int) and not isinstance(value, bool), (
            f"{field} must be an int quantity, got {type(value).__name__}"
        )
    assert all(isinstance(v, int) for v in intent.crop_targets.values())


# --- Resolved decisions (section 2.1a, 1.7, 2.4b) -------------------------

def test_geese_target_is_always_zero():
    """Section 1.6, corrected 2026-08-11: cows replace geese as the core engine. Not
    merely lowered -- zero, every day, unconditionally. A nonzero goose target would
    crowd cows out of `feedable_herd_growth`'s per-turn allowance (see the module
    docstring's crowding warning) and silently reproduce the measured-worse "20 geese +
    5 cows" result instead of the winning cow-only one."""
    for day in (0, 3, 4, 10, 20, 29):
        assert portfolio.decide(_parsed(day=day)).geese_target == 0


def test_cow_target_is_sixteen_from_day_four():
    """Section 1.6, corrected 2026-08-11: mirror self-play (the decisive arm) measured
    +$21,759 on 8/8 seeds for this target, replacing the geese-centric baseline. Same
    day-4 gating geese used to have -- `feedable_herd_growth` is what actually paces
    purchases, so asking early costs nothing (section 2.1a's reasoning, now applied to
    cows)."""
    assert portfolio.decide(_parsed(day=3)).cow_target == 0
    for day in (4, 10, 20, 29):
        assert portfolio.decide(_parsed(day=day)).cow_target == 16


def test_land_target_is_two_and_lapses_at_steady_state():
    """Section 2.4b: the 3rd quadrant loses money under both measured configurations
    and breaks the health gate against a mirror opponent.

    W2d (2026-08-18, docs/plans/priority-2-cash-crater-recovery.md) does not change
    this on the *shipped* baseline: `_land_target`'s need-based gate only defers when
    the day's own crop-seed bill would not fit the opening bank alongside land, and
    the shipped 3-crop portfolio fits with $360 to spare (`_parsed`'s default farm has
    no strawberry). A first, blanket "defer for every portfolio regardless of need"
    version was measured and rejected same-day -- it cost the shipped baseline
    `animals_lost_unfed` 0 -> 3 (mirror, 8 seeds) / 0 -> 12 (pass, 8 seeds). This test
    is what would have caught that: it must keep passing unchanged for the shipped
    portfolio no matter how the deferral mechanism is implemented."""
    assert portfolio.decide(_parsed(day=0)).land_target == 2
    assert portfolio.decide(_parsed(day=14)).land_target == 2
    assert portfolio.decide(_parsed(day=15)).land_target == 1


def test_land_target_defers_only_when_the_opening_cannot_afford_it():
    """W2d (docs/plans/priority-2-cash-crater-recovery.md): the second quadrant is
    deferred to `LAND_DEFER_DAY` only when this portfolio's own opening seed bill plus
    land would exceed `STARTING_MONEY` -- not for every portfolio by blanket day cutoff
    (see `_land_target`'s docstring for why the blanket version was rejected).

    A cash-short portfolio is simulated the same way the sim harness injects
    strawberry: read the shipped `crop_targets`, add a crop expensive enough to blow
    the opening budget, and confirm `_land_target` (not `decide`, since `decide`'s own
    `_crop_targets` never includes a crop this expensive -- CLAUDE.md's "skip
    strawberry" is still shipped) defers while the affordable baseline does not.
    Deleting the affordability check (i.e. making `_land_target` unconditional again)
    must turn this red -- that is what makes it discriminating."""
    affordable = portfolio._crop_targets(day=0, opponent_farm=_farm())
    assert portfolio._land_target(day=0, crop_targets=affordable) == 2
    assert portfolio._land_target(day=constants.LAND_DEFER_DAY - 1, crop_targets=affordable) == 2

    cash_short = dict(affordable, STRAWBERRY=15)  # $1,500 more seed than the opening bank has room for
    assert portfolio._land_target(day=0, crop_targets=cash_short) == 1
    assert portfolio._land_target(day=constants.LAND_DEFER_DAY - 1, crop_targets=cash_short) == 1
    assert portfolio._land_target(day=constants.LAND_DEFER_DAY, crop_targets=cash_short) == 2
    assert portfolio._land_target(day=constants.STEADY_STATE_DAY, crop_targets=cash_short) == 1


def test_melon_is_always_replanted_under_every_posture():
    """Section 1.7: always-replant won or tied 24/24 cells; conditional replanting was
    tested and rejected. Posture changes *how much*, never *whether* (see the module's
    note on section 1.8's superseded 'cut the second cycle' row)."""
    for opponent_tiles in (0, 5, 6, 15, 16, 40):
        intent = portfolio.decide(_parsed(day=12, opponent_melon=opponent_tiles))
        assert intent.crop_targets.get("MELON", 0) > 0, (
            f"melon target dropped to zero at {opponent_tiles} opponent tiles"
        )


def test_melon_posture_shrinks_position_and_floor_as_opponent_commits():
    """Section 1.8's table, as a monotone response rather than an on/off switch."""
    light = portfolio.melon_posture(_farm(melon_tiles=2))
    medium = portfolio.melon_posture(_farm(melon_tiles=10))
    heavy = portfolio.melon_posture(_farm(melon_tiles=20))
    assert light[0] == medium[0] > heavy[0], "heavy commitment should shrink our position"
    assert light[1] > medium[1] > heavy[1], "heavier commitment should front-load selling"


# --- Endgame (section 2.5) ------------------------------------------------

def test_planting_cutoff_removes_crops_that_cannot_mature():
    """Section 2.5 rule 1: a deadline from CROPS, not a risk posture. Melon's last
    plantable day is 18, wheat's is 26."""
    assert "MELON" in portfolio.decide(_parsed(day=18)).crop_targets
    assert "MELON" not in portfolio.decide(_parsed(day=19)).crop_targets
    assert "WHEAT" in portfolio.decide(_parsed(day=26)).crop_targets
    assert "WHEAT" not in portfolio.decide(_parsed(day=27)).crop_targets


def test_liquidation_drops_every_floor_from_day_twenty_five():
    """Section 2.5 rule 2: unsold inventory scores zero, so dump ahead of the opponent."""
    before = portfolio.decide(_parsed(day=24)).sell_floor
    after = portfolio.decide(_parsed(day=25)).sell_floor
    assert before and all(v > 1 for v in before.values())
    assert after and all(v == 1 for v in after.values())
    assert set(after) == set(before), "liquidation must not drop items from the schedule"


def test_fertilizer_is_a_priced_revenue_stream_not_dumped_or_ignored():
    """Section 1.6a: ~493 units of permanently-glutted headroom shared with the
    opponent, free on visits the crew already makes. It must be floored like melon --
    absent from `sell_floor` would make Layer B dump it at any price."""
    floors = portfolio.decide(_parsed(day=20)).sell_floor
    assert "FERTILIZER" in floors and floors["FERTILIZER"] > 1


# --- Layer boundary -------------------------------------------------------

def test_layer_a_owns_the_liquidation_schedule_not_layer_b():
    """Follow-up N3 from the Phase 3 review: `routing._sell_orders` used to override the
    intent with its own day-25 rule, so Layer B outvoted Layer A on a portfolio call.
    Layer B must now use the floor it is handed, unchanged."""
    import inspect
    source = inspect.getsource(routing._sell_orders)
    assert "_LIQUIDATION_DAY" not in source, (
        "routing._sell_orders must not apply its own liquidation schedule"
    )
    assert "intent.sell_floor[item]" in source


def test_portfolio_module_respects_the_dependency_direction():
    """CLAUDE.md rule 2 / section 2.6: portfolio sits above routing, below main."""
    import ast
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "agent", "portfolio.py")
    with open(path, encoding="utf-8") as handle:
        tree = ast.parse(handle.read(), filename="portfolio.py")
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("agent"):
            imported.add(node.module)
        if isinstance(node, ast.Import):
            imported.update(a.name for a in node.names if a.name.startswith("agent."))
    allowed = {"agent", "agent.constants", "agent.market", "agent.routing",
               "agent.state", "agent.telemetry", "agent.actions"}
    assert not imported - allowed, f"portfolio.py imports disallowed modules: {imported - allowed}"
    assert "agent.planner" not in imported, "Layer A must not depend on Layer C"
