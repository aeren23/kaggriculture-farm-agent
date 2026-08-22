"""Layer A: economic portfolio decisions.

Runs once per day plus cheap event triggers; **must be a pure function of state** so
Phase 6's planner can replay it inside rollouts (`agent-design.md` section 2.1). It reads
a `ParsedState` and returns a `DayIntent`; it holds no history, caches nothing, and
mutates nothing it is given. `tests/test_portfolio.py` asserts that directly.

Every target here is a **standing quantity**, never a one-shot flag. Layer B re-derives
what to buy each turn from `target - held`, so a purchase deferred for lack of funds is
retried automatically instead of silently abandoned -- the bug class Phase 3.5 fixed for
`BUY_LAND` (section 2.4b) and which this module must not reintroduce for animals, seeds
or hands.

What is settled here, and where the evidence lives:

  * Animal engine -- **cows, not geese** (section 1.6, corrected 2026-08-11). Zero geese,
    ~16 cows asked from day 4. Milk's "76-unit floor" is standing oversupply, not a
    season cap, and never binds at any herd size the feed gate allows; per animal at
    realised prices a cow is worth ~4x a goose. Measured under mirror self-play (the
    decisive arm): +$21,759, 8/8 seeds, separated
    (`docs/research/simulation-results-cow-portfolio.md`). The herd-pacing *mechanism*
    below is unchanged by this -- only which species fills the ~5-6 slots it settles at.
  * Herd pacing -- ask high from day 4, no wheat pre-commitment; the feed-security gate
    is the only brake (section 2.1a, 256-episode factorial). Capped targets and
    18/22/26-tile wheat pre-commitments were tested and lost. This mechanism paces geese
    in the cited factorial and cows identically -- `feedable_herd_growth` counts the
    whole herd, not by species.
  * Melon -- always replant a second cycle (section 1.7, won or tied 24/24 cells). A
    market-headroom-gated conditional was tested and rejected.
  * Land -- `land_target = 2` quadrants. Reaching the 3rd loses money under both measured
    configurations and breaks the health gate against a mirror opponent (section 2.4b).
  * Fertilizer -- a required revenue stream, not a detail: free on visits the crew is
    already making, ~493 units of permanently-glutted headroom shared with the opponent
    (section 1.6a). Collected on every animal visit regardless of species.

**Do not reintroduce a nonzero `geese_target` without re-measuring.** Cows only win
because geese are zeroed out: `routing._animal_orders` buys species in a fixed order and
`feedable_herd_growth` approves roughly one animal per species per eligible turn, so a
nonzero goose target crowds cows out of that allowance. "20 geese + 5 cows" measured as
inside noise (-$372) against cow-only's +$21,759 -- see the results doc.
"""

from __future__ import annotations

from typing import Any

from agent import constants, routing
from agent.routing import DayIntent
from agent.state import ParsedState

# Policy thresholds this module shares with `routing.py` live in `constants.py`
# (CLAUDE.md rule 4). They were duplicated in both modules until Phase 4's housekeeping
# pass; the aliases below keep the call sites short without reintroducing a second copy.

# --- Opening / steady-state boundary (section 6.5) ------------------------
_STEADY_STATE_DAY = constants.STEADY_STATE_DAY
# section 6.5's "day 4 onward: first geese" opening, now paced identically for cows
# (section 1.6, corrected 2026-08-11) -- `feedable_herd_growth` is what actually paces
# purchases regardless of species, so asking early costs nothing and a later start
# would forfeit production the season cannot recover (cow first_yield_day is 8, not 4,
# so a day-4 ask gives the feed gate room to approve a purchase as soon as capacity
# allows rather than waiting on an arbitrary later day). Verified under this exact
# gating in the mirror-arm measurement cited below.
_FIRST_ANIMAL_DAY = 4

# --- Asset targets (section 1.6, as measured in section 2.1a's factorial) --
# These are the winning cell of that factorial, not a fresh reading of section 1.6's
# prose: P2 (ask 20 from day 4, feed gate the only brake) x M2 (always replant melon).
# GEESE_TARGET is 0, not merely absent -- see the module docstring's crowding warning
# and `constants.COW_TARGET`'s rule 7 evidence for why this must stay paired with a
# nonzero cow target, not read as an independent choice.
_GEESE_TARGET = 0             # section 1.6, corrected 2026-08-11 -- cows replace geese
_COW_TARGET = constants.COW_TARGET
_SHEEP_TARGET = 2             # Confirmed correct at the current herd size (~10), NOT by
                               # the wool-market reasoning section 1.6 originally gave.
                               # That reasoning ("a third sells wool into the floor") is
                               # the standing-oversupply-vs-season-absorption conflation
                               # this project has now named five times, refuted in
                               # `docs/research/simulation-results-sheep-portfolio.md`
                               # 2026-08-12: wool's season absorption is 142-394 units
                               # (mean 254), and end-of-season inventory finishes
                               # 30-570 units BELOW I0 even at 6 sheep -- the market is
                               # scarce, never glutted, at any tested allocation.
                               #
                               # Measured configuration (CLAUDE.md rule 7,
                               # docs/plans/priority-5/sheep-allocation.md P5-2), 8
                               # seeds, sheep_target 2/4/6/8, cow_target held at 16:
                               #
                               #   shipped feed gate, mirror: 2->$49,834; 4/6/8->$50,281
                               #     (+$447) but `pass` arm hits animals_lost_unfed=3 on
                               #     every non-2 cell -- disqualified by the hard gate.
                               #   corrected feed gate (see `_animal_orders`'s docstring
                               #     for the gate this refers to -- NOT shipped, measured
                               #     as a controlled substrate only), mirror:
                               #     2->$47,653; 4/6/8-> flat-to-down ($47,414/$47,390/
                               #     $47,390), health clean throughout, no health issue
                               #     but no win either.
                               #
                               # The shipped-gate "win" is the feed gate over-approving a
                               # second species (see `_animal_orders`) wearing a portfolio
                               # costume: composition data shows the herd GROWS at
                               # sheep>=4 under the shipped gate (peak 9->10, cows
                               # unchanged) but stays flat under the corrected one (peak
                               # 8, cows and sheep trading ~1:1). Once the mechanism
                               # producing the apparent win is corrected, there is no win
                               # -- consistent with the 2026-08-12 per-slot economics
                               # (wool-season ~$8.2k vs milk-season ~$9.7k, close enough
                               # that ordering decides it). Open Question 9 is closed.
                               # Do not re-open without a change to feed-gate throughput
                               # or crew placement capacity -- the same caveat P3's land
                               # axis carries, for the same reason (herd/crew throughput,
                               # not the target itself, is what would move this).
_WHEAT_TILES = 16             # section 1.6's ~15-17, sized to feed the herd
_CARROT_TILES_OPENING = 14    # section 6.5's opening; drops to 0 at steady state
_MELON_TILES = 15             # section 1.7's resolved first-cycle size
# section 2.4b -- do not raise without new measurement; the rule 7 evidence for this
# value is recorded at its definition in `constants.py`.
_LAND_TARGET_QUADRANTS = constants.LAND_TARGET_QUADRANTS
# W2d (docs/plans/priority-2-cash-crater-recovery.md) -- do not lower without new
# measurement; the rule 7 evidence for this value is recorded at its definition
# in `constants.py`.
_LAND_DEFER_DAY = constants.LAND_DEFER_DAY
_HIRE_HANDS = 10              # section 2.4

# --- Selling (sections 1.3, 1.6a, 1.7) ------------------------------------
# Price floors below which a unit is not worth selling *yet*; see `constants.py` for
# which products are floored and why.
_SELL_FLOOR = constants.SELL_PRICE_FLOORS

# --- Endgame (section 2.5) ------------------------------------------------
# Unsold inventory scores zero, so both players must dump before the final turn and
# whoever sells second sells into a crash. From this day the floors drop to $1, which
# makes Layer B's sell sizing take everything it can.
_LIQUIDATION_DAY = constants.LIQUIDATION_DAY
_LIQUIDATION_FLOOR = constants.LIQUIDATION_PRICE_FLOOR

# --- Melon posture (section 1.8) ------------------------------------------
# Opponent melon tiles -> (our melon tile target, our melon sell floor).
#
# NOTE, and a deliberate deviation worth reading: section 1.8's third row says "cut the
# second cycle -- do not replant" at 16+ opponent tiles. That row predates section 1.7's
# second-cycle measurement, which found always-replanting won or tied 24/24 cells and
# explicitly rejected conditional replanting. Posture therefore modulates *how much*
# melon to hold and *how fast* to sell it, and never drops the target to zero. Under
# heavy opponent commitment we hold a smaller position and sell into the early band
# rather than abandoning the cycle -- an empty tile earns nothing at all, which is the
# comparison the "cut" advice was missing.
_MELON_POSTURE = (
    # 0-5 opponent tiles: hold, normal cadence. The floor is the shared baseline rather
    # than a second copy of it, so the two cannot drift.
    (5, _MELON_TILES, constants.SELL_PRICE_FLOORS["MELON"]),
    (15, _MELON_TILES, 80),      # 6-15: hold, but front-load selling
    (10 ** 9, 8, 60),            # 16+: smaller position, sell early and hard
)


def _count_tiles(farm: dict[str, Any], predicate) -> int:
    return sum(1 for row in farm["tiles"] for tile in row if predicate(tile))


def _is_crop(tile: Any, crop: str) -> bool:
    return isinstance(tile, dict) and tile.get("kind") == "PLANT" and tile.get("crop") == crop


def opponent_melon_tiles(opponent_farm: dict[str, Any]) -> int:
    """Melon tiles visible on the opponent's board (section 1.8).

    Public state: the two players farm separate boards but both are in `obs["farms"]`,
    so this is a table lookup on visible information, not prediction (section 4.3).
    """
    return _count_tiles(opponent_farm, lambda t: _is_crop(t, "MELON"))


def melon_posture(opponent_farm: dict[str, Any]) -> tuple[int, int]:
    """`(melon tile target, melon sell floor)` for the opponent's observed commitment."""
    observed = opponent_melon_tiles(opponent_farm)
    for threshold, tiles, floor in _MELON_POSTURE:
        if observed <= threshold:
            return tiles, floor
    return _MELON_POSTURE[-1][1], _MELON_POSTURE[-1][2]


def _crop_targets(day: int, opponent_farm: dict[str, Any]) -> dict[str, int]:
    """Target *planted tile count* per crop, in the order Layer B should prefer them.

    Ordering matters only for tie-breaking -- `routing._plant_crop` picks the largest
    deficit -- but wheat leads deliberately: it is feed, and a herd that outruns its
    feed supply is the failure section 6.5's gate exists to prevent.

    Crops past their planting cutoff are omitted rather than set to 0, so Layer B never
    spends a seed order on something that cannot mature and sell in time (section 2.5).
    """
    melon_tiles, _ = melon_posture(opponent_farm)
    wanted = {"WHEAT": _WHEAT_TILES}
    if day < _STEADY_STATE_DAY:
        wanted["CARROT"] = _CARROT_TILES_OPENING
    wanted["MELON"] = melon_tiles
    return {
        crop: count for crop, count in wanted.items()
        if count > 0 and not routing.planting_cutoff_passed(crop, day)
    }


def _opening_seed_bill(crop_targets: dict[str, int]) -> int:
    """Cost of buying every seed the day's `crop_targets` ask for, at fixed
    `BUY_SEED` pricing (`constants.CROPS[item]["seed"]` is flat, not market-quoted --
    `actions.guarded_buy_seed`'s docstring)."""
    return sum(n * constants.CROPS[crop]["seed"] for crop, n in crop_targets.items())


def _land_target(day: int, crop_targets: dict[str, int]) -> int:
    """Standing quadrant target for today (section 2.4b, amended by W2d).

    Defers the second quadrant past `_LAND_DEFER_DAY` **only while this portfolio's
    own opening seed bill would exceed the opening bank alongside it** -- not a
    blanket day cutoff for every portfolio regardless of need.

    W2d (`docs/plans/priority-2-cash-crater-recovery.md`) first shipped a blanket
    `1 if day < _LAND_DEFER_DAY else _LAND_TARGET_QUADRANTS` rule, found by tracing a
    15-tile strawberry portfolio's cash crater (seed bill $2,860 + day-0 land $1,000
    against a $3,000 bank -- $860 short, which pins cash near $0 for days and
    collapses the crew). Measured 8 seeds, both arms, against the **shipped
    3-crop baseline** (which was never cash-constrained: $1,640 seed bill + $1,000
    land = $2,640, $360 of slack) that blanket rule introduced NEW losses it had no
    reason to touch: `animals_lost_unfed` 0 -> 3 (mirror) / 0 -> 12 (pass). This
    need-based gate reproduces the pre-W2d baseline exactly (uses
    `constants.STARTING_MONEY`, not live money, so the decision is a fixed property
    of the portfolio's opening shape and cannot flip-flop turn to turn within a day
    the way a live-money check would) while still deferring for any portfolio whose
    opening genuinely does not fit -- including a future strawberry-inclusive
    `_crop_targets` (W2f), without needing separate re-tuning when that lands.
    """
    if day >= _STEADY_STATE_DAY:
        return 1
    if _opening_seed_bill(crop_targets) + constants.LAND_PRICES[0] > constants.STARTING_MONEY:
        return 1 if day < _LAND_DEFER_DAY else _LAND_TARGET_QUADRANTS
    return _LAND_TARGET_QUADRANTS


def _sell_floor(day: int, opponent_farm: dict[str, Any]) -> dict[str, int]:
    """Per-item price floors, dropped to $1 once the endgame liquidation starts.

    Layer B owns *sizing* the sell against the floor (`market.max_units_above_price`);
    Layer A owns *what the floor is*, which is why the day-25 schedule lives here rather
    than in `routing.py`. During the opening nothing is floored: there is little premium
    stock yet and the opening needs cash.
    """
    if day < _STEADY_STATE_DAY:
        return {}
    if day >= _LIQUIDATION_DAY:
        return {item: _LIQUIDATION_FLOOR for item in _SELL_FLOOR}
    floors = dict(_SELL_FLOOR)
    _, melon_floor = melon_posture(opponent_farm)
    floors["MELON"] = melon_floor
    return floors


def decide(parsed: ParsedState) -> DayIntent:
    """Layer A's whole job: read state, return the day's `DayIntent`.

    Pure -- same state in, same intent out, no accumulated history (section 2.1, so
    Phase 6 can replay it inside rollouts). Called every turn rather than only at
    `hour == 0`; it is cheap and stateless, and re-deriving each turn is what makes
    every target self-correcting when an earlier purchase was deferred.
    """
    day = parsed.day
    opponent_farm = parsed.opponent_farm
    crop_targets = _crop_targets(day, opponent_farm)
    return DayIntent(
        hire_hands=_HIRE_HANDS,
        # Standing quantity: `_land_orders` retries until it is met or affordable
        # (section 2.4b). Lapses at steady state -- land bought later cannot pay back.
        # W2d: deferred at the opening too, but only when this portfolio's own opening
        # seed bill needs the cash -- see `_land_target`'s docstring for why a blanket
        # day cutoff was tried first and rejected.
        land_target=_land_target(day, crop_targets),
        # Geese are zero, unconditionally -- section 1.6's corrected decision. Left as
        # an explicit field rather than dropped, since `DayIntent.geese_target` still
        # exists (routing.py's Phase 3 `default_intent` placeholder still uses it) and
        # a bare 0 here is the clearest way to say "deliberately none", not "forgot to
        # ask".
        geese_target=_GEESE_TARGET,
        # Ask for the full herd from day 4 and let `feedable_herd_growth` brake it.
        # Asking high costs nothing; a lower "realistic" target was measured worst
        # for geese (section 2.1a) and the same mechanism applies here.
        cow_target=0 if day < _FIRST_ANIMAL_DAY else _COW_TARGET,
        sheep_target=0 if day < _STEADY_STATE_DAY else _SHEEP_TARGET,
        crop_targets=crop_targets,
        sell_floor=_sell_floor(day, opponent_farm),
    )
