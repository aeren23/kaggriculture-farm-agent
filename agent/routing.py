"""Layer B: per-unit routing and the priority-ordered decision loop.

Implements the feed -> water -> care -> harvest -> deliver -> plant/build ->
dig weeds -> pass loop from `docs/architecture/agent-design.md` section 2.2,
where loss-avoidance strictly outranks value capture. Tile-selection algorithm
and structure-placement layout are resolved by simulation in section 2.2a:
greedy nearest-unclaimed dispatch with persistent per-turn assignments, and
shed-outward clustering for new structures. Do not build a zone-based router
or anything more elaborate than greedy nearest-neighbor -- that was tested
and explicitly rejected (+0.8 coverage points for +8.6% router cost).

`route_turn` consumes `agent.state.ParsedState`, never a raw `obs` dict --
`state.py` is the only module allowed to touch that (CLAUDE.md rule 2). Every
action this module builds goes through an `agent.actions.guarded_*` function;
none of the fifteen-plus-seven guard preconditions are re-implemented here.

`RouterState` is passed in and returned explicitly rather than held as hidden
instance state, so it can be deep-copied alongside engine state the same way
Phase 6's rollout planner copies everything else it replays Layer B over
(section 2.3).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from agent import actions, constants, market
from agent.state import ParsedState
from agent.telemetry import EpisodeMetrics

# Priority order from section 2.2. PLANT/BUILD is a first-class assignable tier,
# not a fallback reached only once every care task is exhausted -- section 6.5's
# simulation found PLANT firing zero times all season when it was a fallback,
# because daily animal chores saturated every unit.
# `DELIVER` sits where section 2.2 puts it -- step 5, after harvest, before
# plant/build. It is the one tier whose target is not a tile needing work but
# the shed itself, keyed off the acting unit's own inventory. It was missing
# entirely until the 2026-08-09 review: delivery happened only as a fallback
# for units with no assignment, gated on a *global* "is any animal unfed"
# condition that had nothing to do with the acting unit's own task. A unit
# that harvested wheat therefore refused to bank it and idled, while
# FEED-assigned units idled against an empty shed -- 68 such turns on seed 3,
# with animals starving beside 20 units of undelivered wheat. As a real tier
# the ordering does the work instead: FEED outranks DELIVER, so a unit that
# *is* feeding keeps its wheat, and a unit that is not banks it.
_TIER_ORDER = ("FEED", "WATER", "CARE", "HARVEST", "COLLECT_FERTILIZER", "DELIVER", "DIG", "BUILD", "PLANT")

# Fraction of the crew that works growth (PLANT/BUILD) ahead of animal chores,
# reserved so growth is never fully starved. Section 2.2a / 6.5's simulation:
# without this reservation a ~20-goose farm generates enough daily chores to
# saturate an 11-unit crew before growth work is ever reached.
#
# PLANT outranks BUILD here: WHEAT is non-ongoing and expires ~5 days after
# planting regardless of care (`_decay_plants`'s `max_lifespan_step`), so it
# needs continuous replanting to keep producing feed at all, while an
# unplaced animal sitting in the shed has no clock (see
# `_carried_animal_action`). With BUILD ranked above PLANT, a live 30-day
# trace found every reserved grower absorbed into building coops for
# not-yet-fed geese while WHEAT seeds sat unused and standing WHEAT tiles
# ran down to zero for over a week straight -- animals then starved because
# there was nothing left in the pipeline to feed them, not because any
# individual FEED/WATER assignment failed. WATER still leads: protecting an
# already-growing tile from dying is still loss avoidance, not growth.
# Growers carry `DELIVER` too, at the same relative rank (straight after
# HARVEST): a reserved grower that harvests is exactly as capable of stranding
# goods in its own inventory as any other unit.
_GROWER_TIER_ORDER = (
    "WATER", "PLANT", "BUILD", "HARVEST", "DELIVER", "DIG", "FEED", "CARE", "COLLECT_FERTILIZER",
)
_GROWER_SHARE = 0.35

# Cap on simultaneously growing crop tiles per unit, so planting never outruns
# the crew's ability to water what it plants -- an unwatered plant is a dead
# plant, not a delayed one (section 2.2, priority tier 2).
_CROP_TILES_PER_UNIT = 4

# Never plant a tile the crew cannot also water today. 18 (6 hours' margin)
# was not conservative enough: a live trace found a WHEAT tile planted at
# hour 16 assigned to a waterer 8 tiles away under greedy nearest-task
# dispatch (section 2.2a) -- 7 remaining hours were not enough turns to
# close that distance, and the plant died having never been reached. Greedy
# per-unit dispatch is not globally distance-aware (a deliberate, resolved
# tradeoff -- section 2.2a explicitly rejected a zone-based router over
# this), so the margin here has to absorb a worst-case walk across an
# unlocked region, not just the best case. 9 gives half the day.
#
# **The paragraph above is STALE as a justification, and the value is correct anyway.**
# It describes pre-Phase-4 dispatch. Phase 4's pass-1 (`distance_zero_only` in
# `refresh_assignments`) moved "plants watered by their own planter" 46.9% -> 100.0%,
# which is exactly the failure this margin was sized to absorb -- so by 2026-08-20 this
# was a Phase 3 value (34f9182) resting on a premise Phase 4 (e27783d) had removed, and
# it had never been re-derived. That is CLAUDE.md rule 9's recurring shape, and it was
# also the single largest source of idle crew: measured 2026-08-20, **100% of our idle
# unit-turns are "plant-gated" and 76.6% of those refusals are this constant alone**
# (`docs/research/bench_starvation_breakdown.py`).
#
# **Re-measured, and 9 wins decisively -- for a different reason than the paragraph
# above gives.** CLAUDE.md rule 7 -- configuration: shipped `agent/portfolio.py` as
# Layer A, 8 seeds, engine 1.32.6, `townCenterSellInterval: 24`, both arms (mirror
# decisive). Control cell reproduced the recorded baseline to the dollar.
#   hour= 9 (SHIPPED)  mirror $49,834  sd $3,311  worst $43,898  idle 36.5%  CLEAN
#   hour=12            mirror $43,942  sd $8,783  worst $25,122  idle 19.6%  CLEAN
#   hour=15            mirror $27,912  sd $4,576  worst $23,748  idle 19.9%  CLEAN
#   hour=18            mirror $19,598  sd $4,415  worst $13,675  idle 19.3%  plants_lost=1
#   hour=21            mirror $16,038  sd $3,905  worst $ 9,777  idle 18.6%  CLEAN
# `pass` agrees in sign at every cell (-5.2% to -41.2%), so rule 7's disagreement clause
# never fires. Even hour=12, the least-bad cell, more than doubles mirror sd and drops the
# worst seed to $25,122 -- it fails W2g's distribution clause on its own.
#
# **The mechanism is a value swap, not a capacity gain, and that is why raising this
# cannot work** (`docs/research/sim_w2_planting_window_why.py`): a later cutoff does fill
# the idle crew as designed (idle 36.5% -> 18.6%, plantings 139 -> 244), but the extra
# watering load (+60%) displaces the whole animal-husbandry tier -- FEED, CARE and
# COLLECT_FERTILIZER all fall ~53% together, peak herd 10 -> 8/6 -- so the crew produces
# **wheat, the cheapest good in the game**, instead of milk (-47%) and wool (-88%).
# **Do not re-sweep this constant.** The idle rate it produces is a correctly-tuned
# constraint, not a defect. Full account: `docs/plans/contested-market-benchmark.md` section 4.
_LAST_PLANTING_HOUR = 9
_DELIVERY_BUFFER_DAYS = 2  # section 2.5's per-crop planting cutoff
_SEASON_DAYS = 30
# Days of feed that must already be banked before an animal may be bought --
# section 6.5's feed-security rule, which is a correctness rule, not a tuning
# knob. Section 6.5 states the rule as
# `shed_wheat + standing_wheat_yield >= 2 x (herd + purchase)`, but
# `feedable_herd_growth` (see its docstring) had to drop the
# `standing_wheat_yield` term outright: standing yield is not feed until a
# HARVEST and a DROP have carried it in. Dropping a whole capacity term makes
# the gate strictly *tighter* than section 6.5 specified, so the multiplier is
# not independently "resolved at 2" -- it is one side of a formula whose other
# side already changed, and it has to be re-measured, not inherited.
#
# Measured across 15 seeds (only these four values have been tested):
#   buffer=2  52 animals / 11 plants lost, mean $15,082  -- shipped first, rejected
#   buffer=3  28 animals /  6 plants lost, mean $17,798  -- ADOPTED
#   buffer=4  first goose slips to day 23 on seed 1      -- rejected
#   buffer=6  first goose slips past day 20 on a seed    -- rejected
# 4 and 6 break section 6.5's resolved "day 4 onward: first geese" opening.
# 3 does not: first-goose day is byte-identical to buffer=2 on all 15 seeds
# (`[9,4,7,4,9,4,4,4,4,4,4,4,4,4,4]`), so it costs that opening nothing.
# An earlier revision of this comment claimed "every value above 2" delays the
# opening; that was an overgeneralisation from the 4-and-6 evidence, never
# tested at 3, and the 2026-08-09 review disproved it.
#
# CLAUDE.md rule 7 -- **every figure above was measured with a goose herd**, before
# section 1.6's 2026-08-11 correction made cows the core engine. The value was NOT
# re-derived for cows at the time; Phase 4b's acceptance run (0 animal losses across
# 40 episodes, section 1.9) said 3 was at least safe for the cow herd, but said
# nothing about whether it was still *optimal* -- tracked as Known Risk R1.
#
# R1 RESOLVED 2026-08-12 (section 6.9): re-derived for cows and re-measured at 1, 2,
# 3 and 4 under the cow portfolio (8 seeds, both opponents, `townCenterSellInterval:
# 24`) -- **3 still wins**, now on cow evidence rather than carried-forward goose
# evidence. Do not retune this constant: `docs/research/simulation-results-feed-gate.md`
# also tested four *flow*-based replacements for the gate this buffer feeds, and every
# one lost money in both arms -- the "caps the herd at ~5-6" diagnosis was itself half
# wrong (measured wheat production genuinely cannot sustain more, so the gate's
# rejection was correct). The fix that ships is `_wheat_topup_order` below, which adds
# wheat *supply* and leaves this gate untouched; it lifts the achievable herd to ~10.
_FEED_DAYS_BUFFER = 3
# A unit only ever feeds ONE animal per assignment cycle under this module's
# 1-unit-per-1-task model (no route-batching where one unit visits several
# animals per shed trip -- that is a real gap against section 2.2's "PICKUP
# WHEAT n, then feed n animals as it walks" description, not yet implemented).
# Given that, PICKUP_BATCH must equal per-feed consumption, not a speculative
# larger batch: every unit assigned FEED does its OWN independent PICKUP, so a
# batch of 6 with 5 simultaneously-unfed animals draws 5 x 6 = 30 wheat from
# the shed to cover 5 units of actual demand. Measured before this fix: wheat
# reserves were blown through every time several animals needed feeding on
# the same turn, and animals starved as a direct result.
_PICKUP_BATCH = 1

# Feed-security top-up (section 6.9, Known Risk R1 resolved 2026-08-12): relaxes wheat
# *supply* rather than `feedable_herd_growth`'s test of it. Four flow-based redesigns of
# that gate were built and measured, and every one lost money in both arms -- sustained
# wheat production really is only ~5.5 units/day against a 5-animal herd, so the gate's
# rejection was correct, not a mismeasured signal. What actually unlocks a larger herd is
# more wheat, not a different test of the wheat that exists. `_wheat_topup_order` below
# buys the shortfall on the market each turn; `feedable_herd_growth` is untouched and
# reads the resulting shed stock exactly as it always has.
#
# CLAUDE.md rule 7 -- configuration: shipped `agent/portfolio.py` as Layer A (cow 16 from
# day 4, sheep 2 from day 15, geese 0), 8 seeds, `townCenterSellInterval: 24`, three
# opponents (`pass`, mirror -- decisive, and a ladder cow/wool archetype). Full sweep and
# every rejected alternative: `docs/research/simulation-results-feed-gate.md`.
#   lookahead 1, to day 28              +$4,336 mirror / +$6,746 vs pass       (8/8 each)
#   lookahead 4, to day 28              +$4,902 mirror / +$7,917 vs pass       (8/8 each)
#   lookahead 1, to day 21              +$5,636 mirror / +$8,266 vs pass       (8/8 each)
#   lookahead 4, to day 21 -- SHIPPED   +$6,734 mirror / +$9,048 vs pass /
#                                       +$9,051 vs ladder archetype            (8/8 each)
# Peak herd 6.5 -> 10.0 mirror, animal losses 0.00 -> 0.00 in every arm, health gate
# clean on all 24 acceptance episodes of the shipped configuration.
#
# `_FEED_TOPUP_LAST_DAY`, not the season boundary: a cow's `first_yield_day` is 8, so
# feed bought for a *new* animal cannot produce before day 30 and is pure cost once
# `21 + first_yield_day > 30`-ish. Cutting purchases off earlier (17/19) actively starves
# the herd already standing (0.50/0.38 animals lost vs 0.00 at 21); cutting later (24/28)
# was originally measured to cost money without moving losses, and 21 shipped as the
# mechanism's own predicted boundary.
#
# **Corrected 2026-08-22, engine 1.32.6 -> 1.32.7 migration.** That reasoning conflates
# two different questions this one knob cannot distinguish: "stop buying feed for a
# animal that can't pay back" (correct, and the reason 21 exists) is not the same
# question as "stop protecting the herd already standing and still producing" (not pure
# cost -- a cow at day 27 still has ~3 more days of MILK ahead of it). Migrating to the
# corrected market model (`docs/architecture/engine-version-migration-1.32.6-to-1.32.7.md`)
# shifted seed 8's cash trajectory enough to empty the shed after day 21 for the first
# time on any of this function's own 8 measurement seeds -- traced live (not assumed):
# turn 696, tile (3,3), a SHEEP starved after a hand spent 48 turns unable to win the
# shed's last few WHEAT units against other hands doing the same (a separate, now-fixed
# same-turn reservation race, see `_restock_wheat_for_feeding`'s own docstring) -- with
# zero feed purchases available past day 21 to cover the gap either way.
#
# Re-measured clean (`docs/research/sweep_feed_topup_last_day.py`, monkeypatching only
# this constant, no other change, same `route_turn`/`portfolio.decide` path the shipped
# code runs, 8 seeds, both arms -- CLAUDE.md rule 7):
#   last_day=21 (was shipped)  $67,714 vs pass / $49,234 mirror   lost 1/8 seeds (seed 8)
#   last_day=24 -- SHIPPED     $67,896 vs pass / $48,630 mirror   lost 0/8 seeds
#   last_day=26                $67,243 vs pass / $47,965 mirror   lost 0/8 seeds
#   last_day=28                $66,387 vs pass / $47,147 mirror   lost 0/8 seeds
# 24 is the first value that clears the health gate and both arms agree in sign versus
# 21: +$182 vs pass, -$604 mirror -- inside this exact function's own recorded noise
# floor (mirror sd $3,900-$9,700 across its measurement history) -- while 26/28 keep
# costing money past the point the health gate is already clean, the same "diminishing
# past the fix" shape 21 was originally chosen against. `sim_feed_gate.py`'s own
# `topup_sweep()` cannot be reused for this question: its "with top-up" candidates layer
# an *additional* `_wheat_topup_order` call on top of the one already embedded in the
# real, shipped `_market_orders` -- a double-application, most likely predating that
# function's merge into production -- so its last_day comparison is contaminated and was
# not trusted here.
_FEED_TOPUP_LOOKAHEAD = 4
_FEED_TOPUP_LAST_DAY = 24
# The two constants below are **NOT independently measured** (CLAUDE.md rule 7), and the
# 2026-08-13 review flagged that the evidence block above could be misread as covering all
# four. It does not: every arm of `sim_feed_gate.py`'s sweep held these two fixed at the
# values here and varied only lookahead and last_day. They are therefore *reasoned*
# defaults validated only in combination, by the end-to-end acceptance run -- the same
# status `_hire_orders` carries under Known Risks, and the opposite of
# `_LAND_TARGET_QUADRANTS`, which carries two measured configurations at its definition.
# Sweeping them is a cheap, unclaimed follow-up; neither is load-bearing for section 6.9's
# conclusion, which rests on lookahead/last_day.
#
# Never spend more than this fraction of cash on one turn's feed purchase. Chosen as a
# conservative bound on a single turn's spend, not as a measured optimum. Note the clamp
# is computed from the *first* unit's price while the engine re-quotes each unit as
# inventory falls, so actual spend can drift slightly above this fraction on a large
# order; at the ~10-20 unit orders this issues, on wheat's near-flat curve region, the
# drift is negligible and the engine stops committing units when money runs out anyway.
_FEED_TOPUP_MONEY_FRACTION = 0.25
# Headroom above the gate's own threshold, so this same turn's feeding PICKUPs cannot
# drop the shed back under it before the next day's order -- `_sell_orders`' identical
# reasoning for its own reserve margin, `_PICKUP_BATCH` above. Also unswept.
_FEED_TOPUP_MARGIN = 2

# Policy thresholds shared with `portfolio.py` live in `constants.py` (CLAUDE.md rule 4).
# They used to be duplicated here, which let Layer A's copy drift from the one
# `default_intent` below reads. The land-target value carries its rule 7 measurement
# record at its definition there, not here.
_STEADY_STATE_DAY = constants.STEADY_STATE_DAY
_LAND_TARGET_QUADRANTS = constants.LAND_TARGET_QUADRANTS
_LIQUIDATION_DAY = constants.LIQUIDATION_DAY


# --------------------------------------------------------------------------
# Board geometry
#
# Deliberately reimplemented rather than imported from kaggle_environments:
# agent/ must stay stdlib-only for anything reachable from a live submission
# (docs/project_plan.md's Global Constraints), and this geometry is pure and
# small enough that duplicating it is cheaper than depending on engine
# internals. tests/test_routing.py asserts parity with the engine's own
# `_shed_access_tiles`, the same way tests/test_constants.py guards constants.
# --------------------------------------------------------------------------

def shed_access_tiles(board_size: int) -> list[tuple[int, int]]:
    """The four shed-adjacent tiles at board centre, in NWSE order."""
    half = board_size // 2
    return [(half - 1, half - 1), (half, half - 1), (half - 1, half), (half, half)]


def shed_centre(board_size: int) -> tuple[int, int]:
    half = board_size // 2
    return (half - 1, half - 1)


def is_shed_adjacent(position: list[int], board_size: int) -> bool:
    return tuple(position) in set(shed_access_tiles(board_size))


def usable_shed_position(position: list[int], standing_tile: Any, board_size: int) -> bool:
    """Whether a unit can actually use the shed from here right now.

    Positional adjacency alone is not enough: `shed_access_tiles` returns all
    four centre tiles regardless of quadrant lock state, but three of them
    can be `"LOCKED"` until their quadrant is bought, and `_apply_unit_action`
    rejects every non-movement action outright while standing on one. A hand
    can be *positionally* shed-adjacent on a locked tile and still have every
    `PICKUP`/`DROP` silently fail. Measured before this check existed: 208 of
    236 guard trips in one 15-day episode were rejected `PICKUP` calls, all
    from units standing on a locked shed-access tile.
    """
    return is_shed_adjacent(position, board_size) and standing_tile != "LOCKED"


def _manhattan(a: tuple[int, int], b: tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _nearest_usable_shed_tile(
    farm: dict[str, Any], position: list[int], board_size: int
) -> tuple[int, int] | None:
    """The closest shed-access tile this unit can actually act from, or `None`.

    Three of the four centre tiles start `"LOCKED"`, and every non-movement
    action no-ops while standing on one (`usable_shed_position`). Walking to
    the nearest *usable* one rather than always to index 0 (NW, the only tile
    guaranteed unlocked from turn 0) saves the whole crew a detour once more
    quadrants are bought, and cannot strand a unit on a locked tile.
    """
    best, best_distance = None, None
    for xy in shed_access_tiles(board_size):
        if _tile_at(farm, xy) == "LOCKED":
            continue
        distance = _manhattan(tuple(position), xy)
        if best_distance is None or distance < best_distance:
            best, best_distance = xy, distance
    return best


def _step_toward(position: list[int], target: tuple[int, int], board_size: int) -> list[str] | None:
    """One movement op reducing Manhattan distance to `target`, or `None` if already there."""
    dx, dy = target[0] - position[0], target[1] - position[1]
    if dx == 0 and dy == 0:
        return None
    if abs(dx) >= abs(dy) and dx != 0:
        op, delta = ("EAST", (1, 0)) if dx > 0 else ("WEST", (-1, 0))
    else:
        op, delta = ("SOUTH", (0, 1)) if dy > 0 else ("NORTH", (0, -1))
    nx, ny = position[0] + delta[0], position[1] + delta[1]
    if not (0 <= nx < board_size and 0 <= ny < board_size):
        return None
    return [op]


# --------------------------------------------------------------------------
# Task scanning
# --------------------------------------------------------------------------

def _is_animal(tile: Any) -> bool:
    return isinstance(tile, dict) and bool(tile.get("animal"))


def _is_plant(tile: Any) -> bool:
    return isinstance(tile, dict) and tile.get("kind") == "PLANT"


def _tile_at(farm: dict[str, Any], xy: tuple[int, int]) -> Any:
    return farm["tiles"][xy[1]][xy[0]]


def _deliverable_items(inventory: dict[str, int]) -> dict[str, int]:
    """What a unit is carrying that belongs in the shed (section 2.2 step 5).

    Animals are excluded: they are carried to a coop/pasture, not banked, and
    `_carried_animal_action` owns that. The exclusion is also load-bearing at
    the engine level -- `_apply_unit_action`'s `PLACE` branch tries its
    *animal-placement* mode first whenever `action[1] in ANIMALS`, so a
    `PLACE GOOSE n` meant as a shed drop would be reinterpreted as a placement
    attempt if the unit happened to be standing on an empty coop.

    Everything else -- harvested crops, animal products, fertilizer -- is
    deliverable, wheat very much included. Wheat sitting in a unit's inventory
    is invisible to every *other* unit, because `FEED` reads only the acting
    unit's own inventory and `PICKUP` draws only from the shed.
    """
    return {item: n for item, n in inventory.items() if n > 0 and item not in constants.ANIMALS}


def scan_tasks(farm: dict[str, Any], day: int) -> dict[str, list[tuple[int, int]]]:
    """Bucket every tile needing attention into its priority tier.

    Computed once per turn and shared by every unit -- with up to 11 units and
    100 tiles, rescanning per unit would be ~1,100 inspections instead of ~100.
    `BUILD` candidates are pre-sorted shed-outward (section 2.2a decision 1):
    new structures cluster near the shed rather than landing wherever a unit
    happens to be nearest.
    """
    tasks: dict[str, list[tuple[int, int]]] = {tier: [] for tier in _TIER_ORDER}
    centre = shed_centre(len(farm["tiles"]))
    for y, row in enumerate(farm["tiles"]):
        for x, tile in enumerate(row):
            xy = (x, y)
            if tile is None:
                tasks["PLANT"].append(xy)
                tasks["BUILD"].append(xy)
            elif tile == "LOCKED":
                continue
            elif tile.get("kind") == "WEED":
                tasks["DIG"].append(xy)
            elif _is_plant(tile):
                if not tile.get("watered_today"):
                    tasks["WATER"].append(xy)
                if tile.get("yield_units", 0) > 0 and actions.is_mature_plant(tile, day):
                    tasks["HARVEST"].append(xy)
            elif _is_animal(tile):
                if not tile.get("fed_today"):
                    tasks["FEED"].append(xy)
                if not tile.get("cared_today"):
                    tasks["CARE"].append(xy)
                if tile.get("yield_units", 0) > 0:
                    tasks["HARVEST"].append(xy)
                if tile.get("fertilizer_available"):
                    tasks["COLLECT_FERTILIZER"].append(xy)
    tasks["BUILD"].sort(key=lambda xy: _manhattan(xy, centre))
    return tasks


def _task_still_valid(farm: dict[str, Any], op: str, xy: tuple[int, int], day: int) -> bool:
    """Whether a previously-assigned task still needs doing -- drives assignment persistence.

    `DELIVER` is deliberately not handled here: its validity depends on the
    acting unit's inventory rather than on any tile, so `refresh_assignments`
    checks it separately against that unit's own goods.
    """
    tile = _tile_at(farm, xy)
    if op == "FEED":
        return _is_animal(tile) and not tile.get("fed_today")
    if op == "CARE":
        return _is_animal(tile) and not tile.get("cared_today")
    if op == "COLLECT_FERTILIZER":
        return _is_animal(tile) and bool(tile.get("fertilizer_available"))
    if op == "WATER":
        return _is_plant(tile) and not tile.get("watered_today")
    if op == "HARVEST":
        if not isinstance(tile, dict) or tile.get("yield_units", 0) <= 0:
            return False
        return actions.is_mature_plant(tile, day) if _is_plant(tile) else _is_animal(tile)
    if op == "DIG":
        return isinstance(tile, dict) and tile.get("kind") == "WEED"
    if op in ("PLANT", "BUILD"):
        return tile is None
    return False


# --------------------------------------------------------------------------
# Assignment (section 2.2a: persistent, one unit per task)
# --------------------------------------------------------------------------

@dataclass
class RouterState:
    """Layer B's own small persistent state, threaded explicitly turn to turn.

    Without persistence every unit re-picks the globally nearest task from
    scratch each turn, several converge on the same tile, and roughly two
    thirds of all actions become walking (measured in section 2.2a's
    experiment). One unit per task, held until the task is done or invalid.
    """

    assignments: dict[int, tuple[str, tuple[int, int]]] = field(default_factory=dict)


def _pick_task(
    position: list[int],
    tasks: dict[str, list[tuple[int, int]]],
    taken: set[tuple[int, int]],
    can_feed: bool,
    can_plant: bool,
    can_build: bool,
    deliver_target: tuple[int, int] | None,
    tier_order: tuple[str, ...],
    farm: dict[str, Any],
) -> tuple[str, tuple[int, int]] | None:
    """Nearest unclaimed task in the highest non-empty priority tier.

    `BUILD` is the one tier not chosen by proximity to the unit -- its list is
    pre-sorted shed-outward in `scan_tasks`, so this just takes the first
    unclaimed entry to preserve that ordering.

    `DELIVER` does not come from `tasks` at all and ignores `taken`: its target
    is the shed, which is a shared destination rather than a unit of work, so
    any number of units may head there at once. `deliver_target` is `None` when
    this unit has nothing to bank (or no reachable unlocked shed tile), which
    is what makes the tier inapplicable.
    """
    allowed = {
        "FEED": can_feed, "PLANT": can_plant, "BUILD": can_build,
        "DELIVER": deliver_target is not None,
    }
    for tier in tier_order:
        if not allowed.get(tier, True):
            continue
        if tier == "DELIVER":
            return tier, deliver_target  # type: ignore[return-value]
        candidates = tasks.get(tier, [])
        if tier == "BUILD":
            for xy in candidates:
                if xy not in taken:
                    return tier, xy
            continue
        best, best_distance, best_risk = None, None, -1
        for xy in candidates:
            if xy in taken:
                continue
            distance = _manhattan(tuple(position), xy)
            risk = 0
            if tier == "WATER":
                tile = _tile_at(farm, xy)
                risk = tile.get("consecutive_unwatered", 0) if isinstance(tile, dict) else 0
            if best is None or risk > best_risk or (risk == best_risk and distance < best_distance):
                best, best_distance, best_risk = xy, distance, risk
        if best is not None:
            return tier, best
    return None


def _can_plant(farm: dict[str, Any], private: dict[str, Any], day: int, hour: int, n_units: int, plantings_this_turn: int = 0) -> bool:
    """Whether planting/building is worth assigning a unit to right now."""
    if hour > _LAST_PLANTING_HOUR:
        return False
    growing_weight = sum(
        constants.CROP_WATERING_WEIGHTS.get(tile.get("crop"), 1.0)
        for row in farm["tiles"] for tile in row
        if _is_plant(tile)
    )
    if growing_weight >= n_units * _CROP_TILES_PER_UNIT:
        return False
        
    unwatered = sum(
        1 for row in farm["tiles"] for tile in row
        if _is_plant(tile) and not tile.get("watered_today")
    )
    
    # W2b: Strict same-day water flow cap.
    # Prevent planting if the backlog of unwatered plants is too large.
    # Allowing the backlog to grow wastes early daylight on planting, causing thirst deaths.
    if unwatered + plantings_this_turn > n_units * constants.WATER_FLOW_CAP_PER_UNIT:
        return False

    return any(
        n > 0 and not planting_cutoff_passed(crop, day)
        for crop, n in private["seeds"].items()
    )


def _empty_structure_count(farm: dict[str, Any], structure_kind: str) -> int:
    return sum(
        1 for row in farm["tiles"] for tile in row
        if isinstance(tile, dict) and tile.get("kind") == structure_kind and not tile.get("animal")
    )


def _can_build(farm: dict[str, Any], private: dict[str, Any]) -> bool:
    """An unplaced animal in the shed earns nothing -- a structure for it outranks
    a crop, but only while demand (unplaced animals) exceeds existing supply
    (empty structures already waiting). Without the supply check, `BUILD` kept
    firing for as long as *any* animal sat in the shed regardless of whether a
    structure to receive it already existed -- measured: 29 coops built for a
    12-goose target, 25 of them never occupied.
    """
    shed = private["shed"]
    if shed.get("GOOSE", 0) > _empty_structure_count(farm, "COOP"):
        return True
    pasture_demand = shed.get("SHEEP", 0) + shed.get("COW", 0)
    return pasture_demand > _empty_structure_count(farm, "PASTURE")


def refresh_assignments(
    router_state: RouterState,
    farm: dict[str, Any],
    private: dict[str, Any],
    tasks: dict[str, list[tuple[int, int]]],
    positions: list[list[int]],
    day: int,
    hour: int,
) -> RouterState:
    """Drop invalid assignments, then fill any unit left without one. Returns a new
    `RouterState` rather than mutating in place, matching this module's stateless
    contract."""
    inventories = private["inventories"]
    board_size = len(farm["tiles"])

    def _inventory_of(idx: int) -> dict[str, int]:
        return inventories[idx] if idx < len(inventories) else {}

    kept: dict[int, tuple[str, tuple[int, int]]] = {}
    for idx, (op, xy) in router_state.assignments.items():
        if idx >= len(positions):
            continue
        # DELIVER stays valid while the unit still has something to bank;
        # every other tier is judged against the tile it targets.
        still_valid = (
            bool(_deliverable_items(_inventory_of(idx))) if op == "DELIVER"
            else _task_still_valid(farm, op, xy, day)
        )
        if still_valid:
            kept[idx] = (op, xy)

    # DELIVER targets are excluded from `taken`: the shed is a shared
    # destination, not an exclusive unit of work.
    taken = {xy for op, xy in kept.values() if op != "DELIVER"}
    feeders = sum(1 for op, _ in kept.values() if op == "FEED")
    feeders_allowed = len(tasks["FEED"])
    can_build = _can_build(farm, private)
    n_growers = max(1, int(len(positions) * _GROWER_SHARE)) if len(positions) > 2 else 0

    # Two passes over the same `_pick_task`. Pass 1 accepts a pick only when the unit is
    # already standing on it; pass 2 assigns everything else.
    #
    # With a single pass this loop hands out tasks in *unit-index* order and marks each
    # claimed tile `taken`, so a unit standing ON a tile -- distance 0, which no other
    # unit can beat -- loses it to a distant, lower-indexed unit processed first. The
    # clearest victim is a tile a unit has just planted: it is standing there and could
    # water it next turn with zero walking, yet only 46.9% of plants were watered by
    # their own planter (section 2.4a).
    #
    # Pass 1 deliberately accepts only what `_pick_task` would have chosen for that unit
    # anyway, so it re-orders *who* claims a tile without changing *which tier* any unit
    # works. A unit standing on a weed still feeds a starving animal first.
    #
    # Landed in Phase 4, not Phase 3.5, and the delay was the point: this fix's sign
    # depends on the Layer A it runs under. Diagnosed at +$4,912 under a research draft
    # policy but -$1,974 under the then-shipping `default_intent`, it was reverted
    # pending real portfolio logic (section 2.4b). Re-measured under `portfolio.decide`
    # (CLAUDE.md rule 7 -- configuration: agent/portfolio.py as shipped in Phase 4,
    # 8 seeds, both opponents): +$4,912 vs `pass` and +$4,431 vs mirror, 7/8 seeds each,
    # plants watered by their own planter 46.9% -> 100.0%, health gate clean. Animal
    # losses move 1.88 -> 2.38 vs `pass` and 3.00 -> 2.38 vs mirror -- slightly worse in
    # one arm, better in the other, and reported rather than averaged away.
    for distance_zero_only in (True, False):
        for idx, position in enumerate(positions):
            if idx in kept:
                continue
            deliver_target = (
                _nearest_usable_shed_tile(farm, position, board_size)
                if _deliverable_items(_inventory_of(idx)) else None
            )
            tier_order = _GROWER_TIER_ORDER if idx < n_growers else _TIER_ORDER
            plantings = sum(1 for op, _ in kept.values() if op == "PLANT")
            can_plant = _can_plant(farm, private, day, hour, len(positions), plantings)
            picked = _pick_task(
                position, tasks, taken, feeders < feeders_allowed,
                can_plant, can_build, deliver_target, tier_order, farm,
            )
            if picked is None:
                continue
            op, xy = picked
            if distance_zero_only and tuple(position) != xy:
                continue
            if op == "FEED":
                feeders += 1
            kept[idx] = (op, xy)
            if op != "DELIVER":
                taken.add(xy)

    return RouterState(assignments=kept)


def planting_cutoff_passed(crop: str, day: int) -> bool:
    """Section 2.5: stop planting a crop once it cannot mature and sell before
    the season ends.

    W2f-0 (`docs/plans/priority-2-w2f-strawberry-sweep.md` section 3): `first_yield_day`
    alone is correct for a one-shot crop (WHEAT/CARROT/MELON), which produces once and is
    done. It undercounts the lead time for an `ongoing` crop (TOMATO/STRAWBERRY), which
    keeps producing every `interval` days up to `max_yield` times
    (`_daily_refresh_plants`, `kaggriculture.py`) -- the *last* production, not the
    first, is what determines whether planting that late is worth it at all. Before this
    fix, the cutoff let strawberry be planted through day 18, which realizes only 1 of
    its 4 productions (day 18 -> yields once, at day 28) for the full $100 seed cost and
    11 days of tile occupancy and every-other-day watering -- a standing 25-75% write-off
    on the game's most expensive seed, paid in the crew throughput CLAUDE.md names as
    strawberry's actual binding constraint.

    Provably a no-op on the shipped agent: only TOMATO and STRAWBERRY carry
    `ongoing: True` in `constants.CROPS`, and `portfolio._crop_targets` never requests
    either -- verified by the 8-seed D1 baseline staying byte-identical to `be948e1`'s
    $68,221 (`pass`) / $49,834 (`mirror`) after this change.
    """
    crop_info = constants.CROPS[crop]
    lead_time = crop_info["first_yield_day"]
    if crop_info["ongoing"]:
        lead_time += crop_info["interval"] * (crop_info["max_yield"] - 1)
    return day > _SEASON_DAYS - lead_time - _DELIVERY_BUFFER_DAYS


# --------------------------------------------------------------------------
# Per-unit action
# --------------------------------------------------------------------------

def _unit_positions(farm: dict[str, Any]) -> list[list[int]]:
    """Farmer first, then each hired hand, matching action-payload order."""
    return [list(farm["farmer"])] + [list(p) for p in farm["hands"]]


def _find_empty_structure(farm: dict[str, Any], structure_kind: str) -> list[int] | None:
    """The empty structure closest to the shed, not the first found scanning from (0,0)
    -- section 2.2a decision 1 clusters structures, so placement search must too."""
    centre = shed_centre(len(farm["tiles"]))
    best, best_distance = None, None
    for y, row in enumerate(farm["tiles"]):
        for x, tile in enumerate(row):
            if isinstance(tile, dict) and tile.get("kind") == structure_kind and not tile.get("animal"):
                distance = _manhattan((x, y), centre)
                if best_distance is None or distance < best_distance:
                    best, best_distance = [x, y], distance
    return best


def _carried_animal_action(
    metrics: EpisodeMetrics, farm: dict[str, Any], position: list[int],
    inventory: dict[str, int], board_size: int,
) -> list[str] | None:
    """A unit already carrying a purchased animal must finish placing it.

    Checked unconditionally, ahead of any assignment: abandoning a carried
    animal mid-walk wastes the purchase and the pickup for nothing. This is
    genuinely a loss-avoidance case, unlike fetching a *new* animal from the
    shed (see `_fetch_animal_from_shed`), which is not.
    """
    for animal in ("GOOSE", "SHEEP", "COW"):
        if inventory.get(animal, 0) > 0:
            structure = constants.ANIMALS[animal]["structure"]
            spot = _find_empty_structure(farm, structure)
            if spot is None:
                return None  # no structure yet; the BUILD tier will make one
            if not actions.unit_is_at(position, spot):
                return _step_toward(position, tuple(spot), board_size)
            tile = _tile_at(farm, tuple(spot))
            return actions.guarded_place_animal(metrics, position, spot, tile, structure, inventory, animal)
    return None


def _fetch_animal_from_shed(
    farm: dict[str, Any], private: dict[str, Any], unit_index: int,
    position: list[int], board_size: int, shed_adjacent: bool,
) -> list[str] | None:
    """Fetch a purchased-but-unplaced animal from the shed.

    Restricted to unit 0 (the farmer) so the whole crew doesn't detour for
    one animal, and to units with **no other assignment** this turn: fetching
    is value capture, not loss avoidance, and must not preempt a FEED/WATER/
    CARE assignment. Checking this before the assignment lookup (as an
    earlier version of this module did) meant the farmer abandoned its
    feeding duty on *every* turn a purchased animal sat in the shed --
    measured directly as animals left unfed with no feeder assigned at all,
    for the entire day the purchase was pending placement.
    """
    if unit_index >= constants.ANIMAL_FETCHERS:
        return None
    for animal in ("GOOSE", "SHEEP", "COW"):
        if private["shed"].get(animal, 0) <= 0:
            continue
        if _find_empty_structure(farm, constants.ANIMALS[animal]["structure"]) is None:
            return None
        if shed_adjacent:
            return ["PICKUP", animal, "1"]
        target = _nearest_usable_shed_tile(farm, position, board_size)
        return _step_toward(position, target, board_size) if target else None
    return None


def _guarded_op(
    metrics: EpisodeMetrics, farm: dict[str, Any], private: dict[str, Any],
    position: list[int], op: str, xy: tuple[int, int], day: int, inventory: dict[str, int],
    intent: "DayIntent", plant_reserved: dict[str, int],
) -> list[str]:
    tile = _tile_at(farm, xy)
    target = list(xy)
    if op == "FEED":
        return actions.guarded_feed(metrics, position, target, tile, inventory)
    if op == "WATER":
        return actions.guarded_water(metrics, position, target, tile)
    if op == "CARE":
        return actions.guarded_care(metrics, position, target, tile)
    if op == "HARVEST":
        return actions.guarded_harvest(metrics, position, target, tile, day)
    if op == "COLLECT_FERTILIZER":
        return actions.guarded_collect_fertilizer(metrics, position, target, tile)
    if op == "DIG":
        return actions.guarded_dig(metrics, position, target, tile)
    if op == "BUILD":
        kind = "BUILD_COOP" if private["shed"].get("GOOSE", 0) > 0 else "BUILD_PASTURE"
        return actions.guarded_build_structure(metrics, position, target, tile, kind)
    if op == "PLANT":
        return _plant_crop(metrics, farm, private, position, target, tile, day, intent, plant_reserved)
    return ["PASS"]


def _planted_tile_count(farm: dict[str, Any], crop: str) -> int:
    return sum(
        1 for row in farm["tiles"] for tile in row
        if _is_plant(tile) and tile.get("crop") == crop
    )


def _plant_crop(
    metrics: EpisodeMetrics, farm: dict[str, Any], private: dict[str, Any], position: list[int],
    target: list[int], tile: Any, day: int, intent: "DayIntent", plant_reserved: dict[str, int],
) -> list[str]:
    """Plant whichever seeded crop is furthest below its own `crop_targets` count.

    Not simply "the first crop in order with any seed available": that
    strategy fully exhausts one crop's seed before ever touching the next,
    which in testing planted 14 carrot tiles before wheat -- the actual feed
    source -- was ever planted at all, starving the very geese the opening
    was trying to establish. Picking the largest proportional deficit
    interleaves crops instead, matching section 6.5's "plant and water the
    enlarged board" description of days 0-3, not a strict sequence.

    `plant_reserved` tracks how many PLANT requests for each crop have
    already been handed out to earlier units *this same turn*. Required
    because the engine validates PLANT atomically per crop across the whole
    turn (interpreter's `_allowed`): if combined same-turn demand for a crop
    exceeds its seed stock, EVERY request for that crop is dropped, not just
    the excess -- confirmed by a live trace where 4 units independently
    passed `has_seed` against a pre-turn snapshot of 3 CARROT seeds, all 4
    were submitted, and the engine silently rejected all 4, not 3-of-4. This
    reservation makes the seed check turn-aware: a crop is only offered while
    seeds minus units already assigned to it this turn is still positive.
    """
    seeds = private["seeds"]
    best_crop, best_deficit = None, 0
    for crop, target_count in intent.crop_targets.items():
        if planting_cutoff_passed(crop, day):
            continue
        remaining = seeds.get(crop, 0) - plant_reserved.get(crop, 0)
        if remaining <= 0:
            continue
        deficit = target_count - _planted_tile_count(farm, crop)
        if deficit > best_deficit:
            best_crop, best_deficit = crop, deficit
    if best_crop is None:
        return ["PASS"]
    plant_reserved[best_crop] = plant_reserved.get(best_crop, 0) + 1
    return actions.guarded_plant(metrics, position, target, tile, seeds, best_crop)


def _restock_wheat_for_feeding(
    metrics: EpisodeMetrics, farm: dict[str, Any], private: dict[str, Any], position: list[int],
    standing_tile: Any, board_size: int, shed_adjacent: bool, wheat_reserved: dict[str, int],
) -> list[str] | None:
    """FEED reads the acting unit's own inventory, never the shed (section 2.2) --
    a unit assigned to FEED with no wheat on hand must fetch it first. Batches
    `_PICKUP_BATCH` units at once so one pickup covers several feeds along a walk.

    `wheat_reserved` tracks how many `PICKUP WHEAT` requests have already been
    handed out to earlier units *this same turn* -- the same turn-local
    reservation pattern `_plant_crop`'s `plant_reserved` uses for seeds, needed
    for the identical reason. Unlike PLANT (which the engine validates
    atomically per crop, dropping every request if combined demand exceeds
    stock), the engine processes PICKUP sequentially and independently per unit
    (`n = min(n, available)`), so units earlier in processing order silently
    exhaust the shed while later ones -- built from the same pre-turn snapshot,
    unaware of each other -- keep submitting requests the shed can no longer
    satisfy. Confirmed by live trace, seed 8/engine 1.32.7: a single hand spent
    two full days (48 turns) submitting `PICKUP WHEAT 1` against a shed several
    other hands were draining the same turn, never once succeeding, and its
    assigned sheep starved. Reserving locally makes the stock check turn-aware,
    the same fix shape as `_plant_crop`'s, so a unit this turn can no longer see
    wheat that an earlier unit already claimed.
    """
    available = private["shed"].get("WHEAT", 0) - wheat_reserved.get("WHEAT", 0)
    if available <= 0:
        return None
    if shed_adjacent:
        qty = min(_PICKUP_BATCH, available)
        wheat_reserved["WHEAT"] = wheat_reserved.get("WHEAT", 0) + qty
        return actions.guarded_pickup(metrics, standing_tile, shed_adjacent, "WHEAT", qty, private["shed"])
    target = _nearest_usable_shed_tile(farm, position, board_size)
    return _step_toward(position, target, board_size) if target else None


def _deliver_action(
    metrics: EpisodeMetrics, private: dict[str, Any], position: list[int], target: tuple[int, int],
    inventory: dict[str, int], standing_tile: Any, board_size: int, shed_adjacent: bool,
) -> list[str]:
    """Execute the `DELIVER` tier: walk to the shed and bank one carried item.

    Uses `PLACE <item> <n>`, never `DROP`. Both are shed-drop ops, but
    `_apply_unit_action`'s `DROP` branch iterates the whole inventory and runs
    `del inv[item]` *unconditionally* -- whatever does not fit in the shed is
    destroyed, not left in hand. `PLACE` clamps to the room available
    (`n = min(n, room)`) and moves only that much, so a full shed costs a turn
    instead of the goods. One item per turn is the price of that safety; a unit
    carrying several kinds banks them over consecutive turns.
    """
    if not actions.unit_is_at(position, list(target)):
        move = _step_toward(position, target, board_size)
        return move if move else ["PASS"]
    carried = _deliverable_items(inventory)
    if not carried:
        return ["PASS"]
    item, qty = next(iter(carried.items()))
    return actions.guarded_place_shed_drop(
        metrics, standing_tile, shed_adjacent, item, qty, inventory,
        private["shed"], constants.SHED_CAPACITY,
    )


def _unit_action(
    metrics: EpisodeMetrics, farm: dict[str, Any], private: dict[str, Any], router_state: RouterState,
    unit_index: int, position: list[int], board_size: int, day: int, intent: "DayIntent",
    plant_reserved: dict[str, int], wheat_reserved: dict[str, int],
) -> list[str]:
    inventory = private["inventories"][unit_index] if unit_index < len(private["inventories"]) else {}
    standing_tile = _tile_at(farm, (position[0], position[1]))
    shed_adjacent = usable_shed_position(position, standing_tile, board_size)

    carried = _carried_animal_action(metrics, farm, position, inventory, board_size)
    if carried is not None:
        return carried

    assignment = router_state.assignments.get(unit_index)
    if assignment is None:
        fetched = _fetch_animal_from_shed(farm, private, unit_index, position, board_size, shed_adjacent)
        if fetched is not None:
            return fetched
        # Nothing left to fall back to: banking carried goods is the DELIVER
        # tier's job now, so a unit reaching here is genuinely idle.
        return ["PASS"]

    op, xy = assignment
    if op == "DELIVER":
        return _deliver_action(
            metrics, private, position, xy, inventory, standing_tile, board_size, shed_adjacent
        )
    if op == "FEED" and inventory.get("WHEAT", 0) <= 0:
        restock = _restock_wheat_for_feeding(
            metrics, farm, private, position, standing_tile, board_size, shed_adjacent, wheat_reserved
        )
        if restock is not None:
            return restock
        return ["PASS"]  # shed is also out of wheat; nothing this unit can do this turn

    if not actions.unit_is_at(position, list(xy)):
        move = _step_toward(position, xy, board_size)
        return move if move else ["PASS"]
    return _guarded_op(metrics, farm, private, position, op, xy, day, inventory, intent, plant_reserved)


# --------------------------------------------------------------------------
# Market orders
# --------------------------------------------------------------------------

def _fib(n: int) -> int:
    """Mirrors the engine's hire-cost sequence (agent-design.md section 2.4):
    1, 1, 2, 3, 5, 8, 13, ..."""
    a, b = 1, 1
    for _ in range(n):
        a, b = b, a + b
    return a

def _cost_to_hire(n_hands: int) -> float:
    """Calculates the cumulative cost to hire `n_hands` at hour 0.
    Used for reserve calculations; actual hiring has its own early-break logic.
    """
    return sum(constants.FARM_HAND_COST_MULT * _fib(i) for i in range(n_hands))


def _hire_orders(farm: dict[str, Any], hour: int, hands_wanted: int, reserve_for_feed: float = 0.0) -> list[list[str]]:
    """`HIRE` is a market order capped at `maxMarketOrdersPerTurn`; only issue it
    at hour 0 so hour 1's land/animal/seed orders have queue room this same turn.
    Stops early if the cumulative fib-scaled cost would exceed available money --
    HIRE has no dedicated actions.py guard (it wasn't in Phase 2's G1-G7 scope),
    so this is a local, inline precondition rather than a new guard function.
    """
    if hour != 0:
        return []
    already = farm.get("hires_today", 0)
    want = max(0, hands_wanted - already)
    orders: list[list[str]] = []
    money = max(0.0, farm["money"] - reserve_for_feed)
    for i in range(min(want, constants.MAX_MARKET_ORDERS_PER_TURN)):
        cost = constants.FARM_HAND_COST_MULT * _fib(already + i)
        if money < cost:
            break
        money -= cost
        orders.append(["HIRE"])
    return orders


def _land_orders(budget: list[float], farm: dict[str, Any], intent: "DayIntent") -> list[list[str]]:
    """Section 6.5: `BUY_LAND` before any animal purchase, while the intent still
    wants more quadrants and the next one is affordable. Sequencing (this function
    running before `_animal_orders` in `_market_orders` below) is what enforces
    "land first" -- not a flag checked at purchase time, since both are ordinary
    market orders with no inherent precedence to the engine.

    `land_target` is a **standing quantity**, not a one-shot request, and the retry
    behaviour falls out of that: every turn the intent still wants land, this asks
    again, and the affordability check below simply defers the purchase to a turn
    that can pay for it. The previous interface was a `buy_land` bool that
    `default_intent` raised on two fixed days -- when the day-10 attempt met $165
    against a $2,000 price it was silently abandoned for the rest of the episode,
    capping the farm at 50 tiles while money reached $14,555 one day later
    (section 2.4a). A quantity cannot fail that way; only a schedule can.
    """
    unlocked = len(farm["unlocked_quadrants"])
    if unlocked >= intent.land_target:
        return []
    n_unlocked_extra = unlocked - 1
    if n_unlocked_extra >= len(constants.LAND_PRICES):
        return []
    if budget[0] < constants.LAND_PRICES[n_unlocked_extra]:
        return []
    budget[0] -= constants.LAND_PRICES[n_unlocked_extra]
    return [["BUY_LAND"]]


def feedable_herd_growth(farm: dict[str, Any], shed: dict[str, int], wanted: int) -> int:
    """How many more animals can safely be bought right now.

    Section 6.5's correctness rule, not a tuning knob: never buy an animal the
    farm cannot feed for `_FEED_DAYS_BUFFER` days. Omitting this starved entire
    herds in section 6.5's simulation and inverted the opening-candidate
    ranking outright. Every animal species eats WHEAT (`_apply_unit_action`'s
    FEED branch does not distinguish by species), so capacity is checked
    against the whole herd, not per-species.

    This conceptually belongs to Layer A (portfolio.py, Phase 4), which will
    decide *how many* animals to target in the first place. It lives here
    because Phase 3 has no caller to hand it to yet, and an unenforced
    correctness rule is worse than a provisional home -- Phase 4 should call
    this function (or absorb it) rather than re-derive the same rule.

    Capacity counts only `shed` wheat -- already harvested and already liquid --
    not standing tiles' `yield_units`. An earlier version of this function also
    added each wheat tile's currently accumulated `yield_units` (already a fix
    over counting `CROPS["WHEAT"]["max_yield"]`, the lifetime cap, which counted
    a tile planted seconds ago as 6 units before any of it existed). But standing
    yield still is not feed: `FEED` reads only the acting unit's own inventory,
    filled by `PICKUP` from `shed`, never from a tile directly -- getting standing
    yield into the shed needs a HARVEST then a DROP, both competing with every
    other tile for the same crew-time this whole phase is about. Counting it as
    capacity approved purchases against wheat that existed on a plant but hadn't
    been carried in yet, and animals starved waiting for a harvest trip that
    never came before their 2-day clock ran out. Only `shed` stock is counted now.
    """
    herd = sum(1 for row in farm["tiles"] for tile in row if _is_animal(tile))
    capacity = shed.get("WHEAT", 0)
    affordable = capacity // _FEED_DAYS_BUFFER - herd
    return max(0, min(wanted, affordable))


def _animal_orders(
    metrics: EpisodeMetrics, budget: list[float], farm: dict[str, Any], private: dict[str, Any], intent: "DayIntent"
) -> list[list[str]]:
    orders: list[list[str]] = []
    shed = private["shed"]
    # Order matters: `feedable_herd_growth` approves roughly one animal per species per
    # eligible turn, so whichever species is listed first consumes that turn's allowance
    # first. Section 1.6's shipped policy asks 0 geese, so this doesn't currently ration
    # between species -- but the ordering is exactly what made "20 geese + N cows"
    # measure as inside noise during the re-evaluation (geese, listed first, starved
    # cows of the gate's allowance every turn). Left as GOOSE, SHEEP, COW rather than
    # reordered, since the shipped targets make the order moot; a future policy that
    # revives a nonzero goose target should re-derive this ordering, not assume it.
    for animal, target in (
        ("GOOSE", intent.geese_target), ("SHEEP", intent.sheep_target), ("COW", intent.cow_target),
    ):
        if target <= 0:
            continue
        carried = sum(inv.get(animal, 0) for inv in private.get("inventories", []))
        held_or_placed = shed.get(animal, 0) + carried + sum(
            1 for row in farm["tiles"] for tile in row
            if _is_animal(tile) and tile.get("animal") == animal
        )
        wanted = feedable_herd_growth(farm, shed, max(0, target - held_or_placed))
        if wanted <= 0:
            continue
        cost = constants.ANIMALS[animal]["cost"]
        max_buyable = int(budget[0] // cost)
        wanted = min(wanted, max_buyable)
        if wanted <= 0:
            continue
        guarded = actions.guarded_buy_shed_item(
            metrics, "BUY_ANIMAL", animal, wanted, shed, constants.SHED_CAPACITY,
            budget[0], cost,
        )
        if guarded != ["PASS"]:
            # guarded_buy_shed_item doesn't restrict by budget if we pass budget[0] correctly, 
            # but we already clamped `wanted`.
            # We assume it returned exactly what we asked for.
            budget[0] -= wanted * cost
            orders.append(guarded)
    return orders


def _seed_orders(
    metrics: EpisodeMetrics, budget: list[float], farm: dict[str, Any], private: dict[str, Any], intent: "DayIntent", day: int
) -> list[list[str]]:
    orders: list[list[str]] = []
    for crop, target in intent.crop_targets.items():
        if planting_cutoff_passed(crop, day):
            continue
        have = _planted_tile_count(farm, crop) + private["seeds"].get(crop, 0)
        if have >= target:
            continue
        seed_cost = constants.CROPS[crop]["seed"]
        max_buyable = int(budget[0] // seed_cost)
        buy_qty = min(target - have, max_buyable)
        if buy_qty <= 0:
            continue
        guarded = actions.guarded_buy_seed(metrics, crop, buy_qty, budget[0])
        if guarded != ["PASS"]:
            budget[0] -= buy_qty * seed_cost
            orders.append(guarded)
    return orders


def _wheat_topup_order(
    metrics: EpisodeMetrics, farm: dict[str, Any], private: dict[str, Any],
    market_state: dict[str, Any], intent: "DayIntent", day: int,
) -> list[str] | None:
    """One `BUY_PRODUCT WHEAT` order that relaxes feed *supply*, not `feedable_herd_growth`.

    Section 6.9 (Known Risk R1, resolved 2026-08-12): the gate was suspected of
    testing a shed stock where it should test a production flow, but four flow-based
    redesigns were built and measured, and every one lost money in both arms.
    Sustained wheat production really is only ~5.5 units/day against a 5-animal
    herd -- the gate's negative headroom was accurate, not a mismeasured signal.
    What unlocks a larger herd is more wheat, not a different test of the wheat that
    exists, so this buys the shortfall on the market. `feedable_herd_growth` is not
    called from here and is not modified by this function's existence.

    Sized to `_FEED_DAYS_BUFFER x min(herd + _FEED_TOPUP_LOOKAHEAD, target)` -- the
    same buffer the gate itself reads, banking feed for `_FEED_TOPUP_LOOKAHEAD`
    animals beyond the current herd rather than one at a time, so the gate's own
    one-purchase-per-turn ratchet (see its docstring) can clear more than one
    purchase on a turn that has the funds. Priced at post-buy inventory because the
    engine quotes `BUY_PRODUCT` that way (`kaggriculture.py`'s per-unit market
    loop) -- a naive `inventory` quote would under-price the affordability clamp at
    the margin. Returns `None`, never `["PASS"]`, when there is nothing to buy, so
    `_market_orders` can skip it without spending a `maxMarketOrdersPerTurn` slot.
    """
    if day > _FEED_TOPUP_LAST_DAY:
        return None
    shed = private["shed"]
    herd = sum(1 for row in farm["tiles"] for tile in row if _is_animal(tile))
    herd += sum(shed.get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
    if herd == 0:
        return None
    total_target = intent.geese_target + intent.sheep_target + intent.cow_target
    want = (
        _FEED_DAYS_BUFFER * min(herd + _FEED_TOPUP_LOOKAHEAD, total_target)
        + _FEED_TOPUP_MARGIN
    )
    need = want - shed.get("WHEAT", 0)
    if need <= 0:
        return None
    unit_price = market.price("WHEAT", market_state["inventory"]["WHEAT"] - 1)
    room = constants.SHED_CAPACITY - sum(shed.values())
    budget_units = int(farm["money"] * _FEED_TOPUP_MONEY_FRACTION) // max(1, unit_price)
    quantity = min(need, room, budget_units)
    if quantity <= 0:
        return None
    
    guarded = actions.guarded_buy_shed_item(
        metrics, "BUY_PRODUCT", "WHEAT", quantity, shed, constants.SHED_CAPACITY,
        farm["money"], unit_price,
    )
    if guarded != ["PASS"]:
        return guarded
    return None

def _sell_orders(
    metrics: EpisodeMetrics, market_state: dict[str, Any], shed: dict[str, int],
    intent: "DayIntent", herd_size: int, wants_more_animals: bool,
) -> list[list[str]]:
    """Build this turn's SELL orders.

    The WHEAT reserve carries an extra `_PICKUP_BATCH` of headroom on top of
    the feed-days buffer. Both `shed` here and any feeding unit's `PICKUP`
    this same turn draw from the identical pool, and `_apply_unit_action`
    (which processes `PICKUP`) runs before `_process_market` (which processes
    `SELL`) within a turn -- so a sell quantity computed from this turn's
    *starting* shed count can undercut what's actually left once this turn's
    own pickups have already drawn it down. Measured without this margin:
    wheat oscillated between ~0 and ~28 in the shed turn to turn, and animals
    starved during the troughs.

    The reserve also covers **one animal beyond the current herd** while the
    intent still wants more, and that is not a nicety -- without it the farm
    cannot bootstrap at all. `feedable_herd_growth` will not approve a purchase
    until the shed holds `_FEED_DAYS_BUFFER x (herd + 1)`, but a reserve sized
    to the *current* herd sells everything above `herd x _FEED_DAYS_BUFFER`
    first. At herd 0 that pins the shed at exactly `_PICKUP_BATCH` (1 unit),
    the gate reads `1 // 3 == 0`, no animal is ever bought, the herd stays 0,
    and the reserve stays 1 -- a closed loop. Measured directly on seed 1 while
    re-verifying B2: shed wheat sat at exactly 1 for 13 consecutive days and the
    first goose slipped from day 9 to day 26. This conflict predates the DELIVER
    tier; it was merely hidden by the stranded-wheat bug B2 fixed, because wheat
    stuck in a unit's inventory is invisible to `_sell_orders` (which reads only
    the shed) and so accumulated past the gate by accident.
    """
    orders: list[list[str]] = []
    for item, held in sorted(shed.items(), key=lambda kv: -kv[1]):
        if held <= 0 or item in constants.ANIMALS:
            continue
        if item == "WHEAT":
            growth_headroom = 1 if wants_more_animals else 0
            reserve = (herd_size + growth_headroom) * _FEED_DAYS_BUFFER + _PICKUP_BATCH
            qty = max(0, held - reserve)
        elif item in intent.sell_floor:
            # The floor comes from the intent alone. Layer B sizes the sell against it;
            # deciding *what* the floor is -- including dropping it for section 2.5's
            # endgame liquidation -- is Layer A's call (portfolio.py's `_sell_floor`).
            # This function previously overrode the intent with `1 if day >= 25`, which
            # meant Layer B silently outvoted Layer A on a portfolio decision; that was
            # follow-up N3 from the Phase 3 review and is closed here.
            floor = intent.sell_floor[item]
            qty = min(held, max(0, market.max_units_above_price(item, market_state["inventory"][item], floor)))
        else:
            qty = held
        if qty <= 0:
            continue
        guarded = actions.guarded_sell(metrics, item, qty, shed)
        if guarded != ["PASS"]:
            orders.append(guarded)
    return orders


def _market_orders(
    metrics: EpisodeMetrics, farm: dict[str, Any], private: dict[str, Any],
    market_state: dict[str, Any], intent: "DayIntent", day: int, hour: int,
) -> list[list[str]]:
    """Assemble this turn's market queue, respecting `maxMarketOrdersPerTurn`.

    Order of construction is itself a decision, and it is deliberately NOT `master`'s
    original land -> animals -> seeds -> topup order. This tree queues HIRE first (hour 0
    only), then the wheat feed top-up, then land, then animals, then seeds, then sells.
    Because the engine spends a turn's market queue strictly in order
    (`kaggriculture.py::_process_market` processes orders index by index, each
    `_commit_unit` call decrementing `farm["money"]` immediately), queue position is
    literal same-turn spending priority -- whichever section is queued first gets first
    claim on the day's cash.

    Putting the top-up first was measured (2026-08-19, `docs/plans/
    priority-2-w2g-topup-ordering-and-variance.md`) to do far more than protect feed: with
    growth (land/animals/seeds) queued first instead, herd growth outpaces the shipped
    baseline's pace enough that, in the mirror arm only, both players' cows start
    producing milk in the same few-day window and flood the **shared** milk market --
    price collapses to the $1 floor by day 26 in the traced case, against a stable
    $239-$249 under this ordering. `master`'s own ordering reproduces that collapse on 3
    of 8 mirror seeds (sd $14,132 vs this tree's $3,311). Topup-first costs ~$2,694 of
    `pass`-arm mean relative to `master` -- the price of also functioning, apparently by
    accident, as a herd-growth-pace throttle that keeps mirror-synchronized production
    from crashing the game's dominant revenue good. Do not restore `master`'s ordering to
    "recover" that $2,694 without re-measuring the mirror arm's full per-seed distribution,
    not just its mean -- see the plan above for the evidence and why a feed-risk-gated
    compromise was investigated and retired rather than shipped.

    Land-before-animal is section 6.5's original, still-correct reasoning; the top-up
    ahead of sells (section 6.9) is so it is not immediately resold by `_sell_orders`' own
    reserve calculation on the same turn. Enforced by simply building the list in this
    order and truncating from the end if it overflows the budget.
    """
    # Predict feed cost at hour 0 to prioritize it over HIRE ONLY when feed is critically low
    feed_reserve = 0.0
    if hour == 0:
        herd_size = sum(1 for row in farm["tiles"] for tile in row if _is_animal(tile))
        herd_size += sum(private["shed"].get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
        
        # Only reserve money from HIRE if we have animals and are critically low on feed (e.g. less than 1.5 days worth)
        # This prevents starving cows on poor seeds without unnecessarily crippling HIRE on rich seeds.
        if herd_size > 0 and private["shed"].get("WHEAT", 0) < herd_size * constants.FEED_CRITICAL_DAYS_BUFFER:
            topup_mock = _wheat_topup_order(metrics, farm, private, market_state, intent, day)
            if topup_mock is not None:
                qty_mock = int(topup_mock[2]) if len(topup_mock) > 2 else 0
                feed_reserve = market.cumulative_buy_cost("WHEAT", qty_mock, market_state["inventory"]["WHEAT"] - 1)
            
    orders = _hire_orders(farm, hour, intent.hire_hands, reserve_for_feed=feed_reserve)
    if hour == 1:
        current_hands = len(farm["hands"])
        hands_still_needed = max(0, intent.hire_hands - current_hands)
        if hands_still_needed > 0:
            reserve = _cost_to_hire(intent.hire_hands)
        else:
            reserve = 0.0
        
        topup = _wheat_topup_order(metrics, farm, private, market_state, intent, day)
        if topup is not None:
            orders.append(topup)
            # Subtract the topup cost from farm money before calculating the budget for growth
            qty = int(topup[2]) if len(topup) > 2 else 0
            actual_cost = market.cumulative_buy_cost("WHEAT", qty, market_state["inventory"]["WHEAT"] - 1)
            budget = [max(0.0, farm["money"] - reserve - actual_cost)]
        else:
            budget = [max(0.0, farm["money"] - reserve)]

        orders += _land_orders(budget, farm, intent)
        orders += _animal_orders(metrics, budget, farm, private, intent)
        orders += _seed_orders(metrics, budget, farm, private, intent, day)
    herd_size = sum(1 for row in farm["tiles"] for tile in row if _is_animal(tile))
    placed_or_held = herd_size + sum(private["shed"].get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
    wants_more_animals = placed_or_held < intent.geese_target + intent.sheep_target + intent.cow_target
    orders += _sell_orders(
        metrics, market_state, private["shed"], intent, herd_size, wants_more_animals
    )
    return actions.truncate_market_orders(metrics, orders, constants.MAX_MARKET_ORDERS_PER_TURN)


# --------------------------------------------------------------------------
# Day intent -- Layer A's interface (Phase 4), with a Phase 3 placeholder
# --------------------------------------------------------------------------


@dataclass
class DayIntent:
    """What Layer A (portfolio.py, Phase 4) wants pursued today.

    This is the interface Phase 4 populates; Phase 3's job is executing it,
    not deciding it (docs/project_plan.md Phase 3 non-scope). `crop_targets`
    is an ordered mapping (crop -> target planted-tile count) -- both the
    planting priority and the per-crop budget in one structure, checked in
    insertion order.
    """

    hire_hands: int = 10
    # Total quadrants wanted, *including* the one the farm starts with -- so 1 means
    # "no expansion" and 3 means "buy two more". A standing quantity rather than a
    # per-day flag, so an attempt deferred for lack of funds is retried rather than
    # abandoned; see `_land_orders`.
    land_target: int = 1
    geese_target: int = 0
    sheep_target: int = 0
    # Section 1.6, corrected 2026-08-11: cows replace geese as the core revenue engine
    # (`docs/research/simulation-results-cow-portfolio.md`). A standing quantity, same
    # contract as every other target here.
    cow_target: int = 0
    crop_targets: dict[str, int] = field(default_factory=dict)
    sell_floor: dict[str, int] = field(default_factory=dict)


def default_intent(day: int) -> DayIntent:
    """Phase 3's placeholder for Layer A, standing in until Phase 4's
    portfolio.py computes this adaptively.

    Encodes *only* the decisions already resolved elsewhere in this document:
    section 6.5's opening (land first, wheat/carrot seed, geese from day 4
    gated by `feedable_herd_growth`, a second land purchase in the opening) and
    section 1.6's steady-state targets from day 15 on. It makes no new
    strategic choices -- melon posture (section 1.8), the endgame liquidation
    schedule's exact timing, and how much land is actually worth buying all
    remain Phase 4 scope.

    Land is expressed as a target of `_LAND_TARGET_QUADRANTS` held for the whole
    opening rather than as purchases scheduled on particular days: section 6.5
    resolved that land comes first and that a second quadrant follows once egg
    revenue is running, but not the exact day, and a day-pinned schedule silently
    loses the purchase whenever that day happens to be short of cash
    (section 2.4a). The target lapses at `_STEADY_STATE_DAY` because a quadrant
    bought after that cannot pay for itself before the season ends -- that is a
    deliberate stop, not the one-shot failure this replaced.
    """
    if day < _STEADY_STATE_DAY:
        return DayIntent(
            hire_hands=10,
            land_target=_LAND_TARGET_QUADRANTS,
            geese_target=0 if day < 4 else 12,  # section 6.5: "Day 4 onward: first geese"
            sheep_target=0,
            crop_targets={"CARROT": 14, "WHEAT": 16},
            sell_floor={},
        )
    floors = dict(constants.SELL_PRICE_FLOORS)
    if day >= _LIQUIDATION_DAY:
        # Section 2.5's endgame dump, expressed through the intent now that
        # `_sell_orders` no longer applies it behind Layer A's back (N3).
        floors = {item: constants.LIQUIDATION_PRICE_FLOOR for item in floors}
    return DayIntent(
        hire_hands=10,
        land_target=1,  # steady state: no further expansion (see the docstring)
        geese_target=20,
        sheep_target=2,
        crop_targets={"WHEAT": 16, "MELON": 12},
        sell_floor=floors,
    )


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def route_turn(
    parsed: ParsedState, intent: DayIntent, metrics: EpisodeMetrics, router_state: RouterState,
) -> tuple[dict[str, Any], RouterState]:
    """Build one turn's full action payload and the updated router state.

    Consumes `ParsedState`, never a raw `obs` dict (CLAUDE.md rule 2) --
    `state.parse_observation(obs)` is the caller's job. Returns the new
    `RouterState` explicitly rather than mutating in place, so a caller (or
    Phase 6's rollout planner) can hold onto the old one if a candidate branch
    needs to be discarded.
    """
    farm, private = parsed.my_farm, parsed.private
    board_size = len(farm["tiles"])
    day, hour = parsed.day, parsed.hour

    tasks = scan_tasks(farm, day)
    positions = _unit_positions(farm)
    router_state = refresh_assignments(router_state, farm, private, tasks, positions, day, hour)

    plant_reserved: dict[str, int] = {}
    wheat_reserved: dict[str, int] = {}
    unit_actions = [
        _unit_action(
            metrics, farm, private, router_state, idx, position, board_size, day, intent,
            plant_reserved, wheat_reserved,
        )
        or ["PASS"]
        for idx, position in enumerate(positions)
    ]

    return {
        "farmer": unit_actions[0],
        "hands": unit_actions[1:],
        "market": _market_orders(metrics, farm, private, parsed.market, intent, day, hour),
    }, router_state
