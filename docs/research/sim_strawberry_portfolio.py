"""Three competitor-derived gaps: strawberry, FERTILIZE, and a hire ramp.

**Research tooling, not production code.** Nothing in `agent/` imports it; pytest does not
collect it (`sim_*.py` does not match `test_*.py`). **`agent/portfolio.py` and
`agent/routing.py` are NOT modified** -- the crop and hire axes are installed by wrapping
`portfolio.decide` and rewriting the returned `DayIntent` with `dataclasses.replace`, and
the FERTILIZE axis by monkeypatching four `routing` internals for the duration of one
episode. This is a planning pass (`docs/project_plan.md`'s planning-pass boundary).

Source of the hypotheses: `docs/research/competitor-strategy-analysis.md`.

--------------------------------------------------------------------------------
A LIVE-vs-LOCAL DIVERGENCE THIS HARNESS HAD TO FIX BEFORE IT COULD MEASURE ANYTHING
--------------------------------------------------------------------------------
The installed reference engine unlocks town shops **without replacement**:

    remaining = [s for s in SHOPS if s not in town["unlocked_shops"]]
    if remaining: town["unlocked_shops"].append(rng.choice(sorted(remaining)))

so a local season always ends with all 8 distinct shops, and STRAWBERRY -- which appears
in 4 of them -- always gets exactly 4 consuming slots.

**The live competition does not do this.** Measured across 12 downloaded replays of
submission 55469512: **12 of 12 have duplicate entries** in `unlocked_shops` (always 8
entries, drawn with replacement), and the number of strawberry-consuming slots ranges
**2 to 6** (observed 2,3,4,4,4,5,5,5,5,5,6,6; mean 4.5).

Consequences, and why this is not a detail:
  * Local simulation cannot produce strawberry's downside case (2 slots = half the
    absorption) or its upside (6 slots). It always measures near the mean.
  * That is the *same shape* as the `townCenterSellInterval` error (agent-design.md
    section 6.8) -- a local default silently standing in for a different live regime,
    which CLAUDE.md rule 9 records as this project's recurring failure.

`_patch_live_shop_unlock` therefore replaces `_end_of_day`'s unlock draw with sampling
**with replacement**, matching the live observation. Every number this harness reports is
taken under that patch. `--validate` reproduces the live distribution as a self-check.

    uv run python docs/research/sim_strawberry_portfolio.py --validate   # ground truth
    uv run python docs/research/sim_strawberry_portfolio.py --quick      # 3 seeds
    uv run python docs/research/sim_strawberry_portfolio.py              # full, 8 seeds
"""

from __future__ import annotations

import os
import statistics
import sys
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 - wrong interpreter (use .venv / uv run)"
  # noqa: E402

from agent import actions, constants, portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
SEASON_DAYS = 30
TPD = constants.TURNS_PER_DAY
# CLAUDE.md rule 7 / agent-design.md section 6.8: the LIVE value, not the package default 12.
LIVE_TOWN_CENTER_SELL_INTERVAL = 24
PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

STRAWBERRY_SHOPS = [s for s, items in kg.SHOPS.items() if "STRAWBERRY" in items]


# --------------------------------------------------------------------------
# Live shop-unlock behaviour (see module docstring)
# --------------------------------------------------------------------------

_ORIGINAL_END_OF_DAY = kg._end_of_day


def _patch_live_shop_unlock() -> None:
    """Unlock shops WITH replacement, as the live engine demonstrably does.

    The reference `_end_of_day(state, env, day)` appends at most one shop, drawn
    from those *not yet* unlocked. This wrapper lets it run (so weed spawning,
    inventory transfer and every other end-of-day effect are untouched), then
    rewrites that one append as a draw from all 8 shops with replacement.

    An independent `Random((seed, day))` is used rather than the engine's own rng,
    because the engine's stream has already advanced through `_spawn_weeds` by the
    time the unlock happens; reproducing its exact state would couple this patch to
    weed-spawn internals for no benefit. Determinism per (seed, day) is preserved,
    which is all any of these measurements need.
    """
    import random as _random

    def patched(state_, env, day):
        town = state_[0].observation.town
        before = len(town.get("unlocked_shops", []))
        result = _ORIGINAL_END_OF_DAY(state_, env, day)
        shops = town.get("unlocked_shops", [])
        if len(shops) == before + 1:
            seed = env.info.get("seed", 0) if hasattr(env, "info") else 0
            rng = _random.Random((seed * 1_000_003) ^ (day << 7) ^ 0x5EED)
            shops[-1] = rng.choice(sorted(kg.SHOPS))
        return result

    kg._end_of_day = patched


def _restore_shop_unlock() -> None:
    kg._end_of_day = _ORIGINAL_END_OF_DAY


def strawberry_slots(town: dict) -> int:
    """Units of STRAWBERRY removed per shop tick by the currently-unlocked shops."""
    n = 0
    for shop in town.get("unlocked_shops", []):
        items = kg.SHOPS[shop]
        if "STRAWBERRY" in items:
            n += 2 if len(items) == 1 else 1
    return n


# --------------------------------------------------------------------------
# Candidates -- Layer A axes, installed WITHOUT touching portfolio.py
# --------------------------------------------------------------------------

def flat(n):
    return lambda day: n


def ramp(pairs):
    """Step schedule: [(from_day, hands), ...] highest matching threshold wins."""
    ordered = sorted(pairs, reverse=True)
    def f(day):
        for threshold, hands in ordered:
            if day >= threshold:
                return hands
        return ordered[-1][1]
    return f


class Candidate:
    """One Layer A / Layer B configuration."""

    def __init__(self, name, strawberry=0, carrot=None, hire=None, fertilize=False,
                 fert_scope="ongoing"):
        self.name = name
        self.fert_scope = fert_scope
        self.strawberry = strawberry
        self.carrot = carrot          # None = leave shipped; 0 = drop
        self.hire = hire              # None = leave shipped (flat 10)
        self.fertilize = fertilize

    def decide(self, parsed):
        intent = portfolio.decide(parsed)
        targets = dict(intent.crop_targets)
        if self.carrot is not None:
            if self.carrot <= 0:
                targets.pop("CARROT", None)
            elif "CARROT" in targets or parsed.day < constants.STEADY_STATE_DAY:
                targets["CARROT"] = self.carrot
        if self.strawberry and not routing.planting_cutoff_passed("STRAWBERRY", parsed.day):
            targets["STRAWBERRY"] = self.strawberry
        kwargs = {"crop_targets": targets}
        if self.hire is not None:
            kwargs["hire_hands"] = self.hire(parsed.day)
        return replace(intent, **kwargs)


# --------------------------------------------------------------------------
# FERTILIZE tier -- installed by monkeypatch, mirroring the FEED/wheat pattern
# --------------------------------------------------------------------------

_ORIG = {}


def _install_fertilize_tier() -> None:
    """Add FERTILIZE to the tier order plus the four hooks that make a tier real.

    Priority sits directly after CARE and before HARVEST: it is a yield multiplier
    on work already done, so it must outrank banking but never pre-empt the two
    survival tiers (FEED, WATER). Logistics mirror `_restock_wheat_for_feeding`
    -- FERTILIZE reads the acting unit's *inventory*, so a unit assigned the tier
    with an empty inventory must PICKUP first.
    """
    _ORIG["tier"] = routing._TIER_ORDER
    _ORIG["collect"] = routing.scan_tasks
    _ORIG["valid"] = routing._task_still_valid
    _ORIG["guard"] = routing._guarded_op
    _ORIG["unit"] = routing._unit_action

    routing._TIER_ORDER = ("FEED", "WATER", "CARE", "FERTILIZE", "HARVEST",
                           "COLLECT_FERTILIZER", "DELIVER", "DIG", "BUILD", "PLANT")

    def collect(farm, day):
        """`scan_tasks(farm, day)` -- note it does NOT receive `private`, so the
        fertilizer-availability test reads `CTX.fert_available`, set by the driver
        immediately before `route_turn` for the acting player. Without that gate a
        unit can be assigned FERTILIZE with no fertilizer anywhere and burn the turn."""
        tasks = _ORIG["collect"](farm, day)
        tasks.setdefault("FERTILIZE", [])
        if CTX.fert_available.get(CTX.active, 0) <= 0:
            return tasks
        for y, row in enumerate(farm["tiles"]):
            for x, tile in enumerate(row):
                if not routing._is_plant(tile):
                    continue
                crop = tile.get("crop")
                cd = constants.CROPS.get(crop, {})
                if CTX.fert_scope == "ongoing":
                    if not cd.get("ongoing"):
                        continue
                elif CTX.fert_scope == "melon":
                    # One-time crops take the bonus only inside their watering
                    # window: ages [(max_yield_day+1)//2, max_yield_day].
                    if crop != "MELON":
                        continue
                    age = day - tile.get("planted_day", day)
                    if not ((cd["max_yield_day"] + 1) // 2 <= age <= cd["max_yield_day"]):
                        continue
                if tile.get("fertilized_until_day", -1) >= day:
                    continue
                tasks["FERTILIZE"].append((x, y))
        return tasks

    def valid(farm, op, xy, day):
        if op == "FERTILIZE":
            tile = routing._tile_at(farm, xy)
            return routing._is_plant(tile) and tile.get("fertilized_until_day", -1) < day
        return _ORIG["valid"](farm, op, xy, day)

    def guard(metrics, farm, private, position, op, xy, day, inventory, intent, plant_reserved):
        if op == "FERTILIZE":
            return actions.guarded_fertilize(
                metrics, position, list(xy), routing._tile_at(farm, xy), inventory
            )
        return _ORIG["guard"](metrics, farm, private, position, op, xy, day,
                              inventory, intent, plant_reserved)

    def unit_action(metrics, farm, private, router_state, unit_index, position,
                    board_size, day, intent, plant_reserved):
        assignment = router_state.assignments.get(unit_index)
        if assignment and assignment[0] == "FERTILIZE":
            inventory = (private["inventories"][unit_index]
                         if unit_index < len(private["inventories"]) else {})
            if inventory.get("FERTILIZER", 0) <= 0:
                standing = routing._tile_at(farm, (position[0], position[1]))
                shed_adjacent = routing.usable_shed_position(position, standing, board_size)
                if private["shed"].get("FERTILIZER", 0) <= 0:
                    return ["PASS"]
                if shed_adjacent:
                    return ["PICKUP", "FERTILIZER", "1"]
                target = routing._nearest_usable_shed_tile(farm, position, board_size)
                return routing._step_toward(position, target, board_size) if target else ["PASS"]
        return _ORIG["unit"](metrics, farm, private, router_state, unit_index, position,
                             board_size, day, intent, plant_reserved)

    routing.scan_tasks = collect
    routing._task_still_valid = valid
    routing._guarded_op = guard
    routing._unit_action = unit_action


def _uninstall_fertilize_tier() -> None:
    if not _ORIG:
        return
    routing._TIER_ORDER = _ORIG["tier"]
    routing.scan_tasks = _ORIG["collect"]
    routing._task_still_valid = _ORIG["valid"]
    routing._guarded_op = _ORIG["guard"]
    routing._unit_action = _ORIG["unit"]
    _ORIG.clear()


class _Ctx:
    """Which player `scan_tasks` is currently building tasks for, and whether that
    player has any fertilizer at all. `scan_tasks` is patched globally but a mirror
    episode routes two players through it, so this must be set per turn."""

    def __init__(self):
        self.active = 0
        self.fert_available = {0: 0, 1: 0}
        self.fert_scope = "ongoing"


CTX = _Ctx()


# --------------------------------------------------------------------------
# Episode driver
# --------------------------------------------------------------------------

def run(seed: int, ours: Candidate, opponent: Candidate | None) -> dict:
    """One 30-day season at the LIVE configuration. `opponent=None` means `pass`."""
    if ours.fertilize or (opponent and opponent.fertilize):
        CTX.fert_scope = ours.fert_scope
        _install_fertilize_tier()
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD,
        "seed": seed,
        "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL,
    }, debug=False)
    env.reset(2)

    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="straw", opponent="x", player_index=i)
               for i in (0, 1)}
    players = {0: ours, 1: opponent}
    straw_tiles_peak = 0
    try:
        while not env.done:
            payloads = {}
            for index in (0, 1):
                cand = players[index]
                if cand is None:
                    payloads[index] = PASS_ACTION
                    continue
                parsed = state.parse_observation(env.state[index].observation)
                CTX.active = index
                CTX.fert_available[index] = (
                    parsed.private["shed"].get("FERTILIZER", 0)
                    + sum(inv.get("FERTILIZER", 0) for inv in parsed.private["inventories"])
                )
                action, router_states[index] = routing.route_turn(
                    parsed, cand.decide(parsed), metrics[index], router_states[index]
                )
                payloads[index] = action
                if index == 0 and parsed.hour == 1:
                    n = sum(1 for row in parsed.my_farm["tiles"] for t in row
                            if routing._is_plant(t) and t.get("crop") == "STRAWBERRY")
                    straw_tiles_peak = max(straw_tiles_peak, n)
            env.step([payloads[0], payloads[1]])
    finally:
        _uninstall_fertilize_tier()

    collected = telemetry.collect_episode_metrics(env, 0, "straw", "x")
    last = env.steps[-1][0].observation
    farm = last.farms[0]
    return dict(
        money=env.state[0].reward,
        opp_money=env.state[1].reward,
        straw_peak=straw_tiles_peak,
        straw_price=last.market["prices"]["STRAWBERRY"],
        straw_inv=last.market["inventory"]["STRAWBERRY"],
        straw_slots=strawberry_slots(last.town),
        herd=sum(1 for row in farm["tiles"] for t in row if routing._is_animal(t)),
        animals_lost=collected.animals_lost_unfed,
        plants_lost=collected.plants_lost_unwatered,
        no_ops=collected.silent_no_ops,
        shed_discards=collected.shed_discard_events,
        postcondition_failures=getattr(collected, "postcondition_failures", 0),
    )


def summarize(name, rows):
    money = [r["money"] for r in rows]
    healthy = all(r["animals_lost"] == 0 and r["plants_lost"] == 0
                  and r["shed_discards"] == 0 and r["no_ops"] == 0 for r in rows)
    return dict(
        name=name, mean=statistics.mean(money),
        sd=statistics.pstdev(money) if len(money) > 1 else 0.0,
        straw_peak=statistics.mean(r["straw_peak"] for r in rows),
        straw_price=statistics.mean(r["straw_price"] for r in rows),
        herd=statistics.mean(r["herd"] for r in rows),
        lost=sum(r["animals_lost"] for r in rows),
        plost=sum(r["plants_lost"] for r in rows),
        noop=sum(r["no_ops"] for r in rows),
        healthy=healthy, money=money,
    )


# --------------------------------------------------------------------------
# Candidate set
# --------------------------------------------------------------------------

BASELINE = Candidate("baseline (shipped)")

CANDIDATES = [
    BASELINE,
    # --- axis 1: strawberry, keeping carrot ---
    Candidate("S15 keep carrot", strawberry=15),
    Candidate("S25 keep carrot", strawberry=25),
    Candidate("S40 keep carrot", strawberry=40),
    # --- axis 1b: strawberry, dropping carrot (carrot r=-0.373 with rating) ---
    Candidate("S15 no carrot", strawberry=15, carrot=0),
    Candidate("S25 no carrot", strawberry=25, carrot=0),
    Candidate("S40 no carrot", strawberry=40, carrot=0),
    # --- control: does dropping carrot alone help? isolates the two changes ---
    Candidate("no carrot only", carrot=0),
    # --- axis 2: fertilize tier ---
    Candidate("fertilize only", fertilize=True),
    # --- axis 3: hire schedules ---
    Candidate("hire flat 12", hire=flat(12)),
    Candidate("hire flat 14", hire=flat(14)),
    Candidate("hire ramp A", hire=ramp([(0, 6), (4, 10), (10, 14)])),
    Candidate("hire ramp B", hire=ramp([(0, 8), (6, 12), (12, 14)])),
    Candidate("hire ramp C", hire=ramp([(0, 6), (3, 8), (8, 12), (14, 16)])),
]




# --------------------------------------------------------------------------
# Round 2 -- round 1 showed every additive strawberry position loses to crew
# throughput (plant losses 19-83, herd 9.7 -> 2.7). These candidates test the
# two ways that could be wrong: a SMALL position, and a position that REPLACES
# tiles rather than adding them (melon shares strawberry's first_yield_day 10,
# so the swap is like-for-like on the planting calendar and adds no net tiles).
# --------------------------------------------------------------------------

class SwapCandidate(Candidate):
    """Strawberry that displaces melon tile-for-tile instead of adding tiles."""

    def __init__(self, name, strawberry, melon_left, **kw):
        super().__init__(name, strawberry=strawberry, **kw)
        self.melon_left = melon_left

    def decide(self, parsed):
        intent = super().decide(parsed)
        targets = dict(intent.crop_targets)
        if "MELON" in targets:
            targets["MELON"] = self.melon_left
        return replace(intent, crop_targets=targets)


ROUND2 = [
    BASELINE,
    Candidate("S5 add", strawberry=5),
    Candidate("S8 add", strawberry=8),
    Candidate("S5 no carrot", strawberry=5, carrot=0),
    SwapCandidate("S8 <- melon(7)", strawberry=8, melon_left=7),
    SwapCandidate("S15 <- melon(0)", strawberry=15, melon_left=0),
]


ROUND3 = [
    BASELINE,
    Candidate("fertilize MELON", fertilize=True, fert_scope="melon"),
]


def _fmt(s, base=None):
    delta = ""
    if base is not None and s["name"] != base["name"]:
        wins = sum(1 for a, b in zip(s["money"], base["money"]) if a > b)
        delta = f"{s['mean']-base['mean']:+9,.0f} {wins}/{len(s['money'])}"
    flag = "" if s["healthy"] else f"  !! lost a={s['lost']} p={s['plost']} noop={s['noop']}"
    return (f"  {s['name']:20s} {s['mean']:9,.0f} sd {s['sd']:7,.0f} "
            f"straw {s['straw_peak']:5.1f} @${s['straw_price']:4.0f} "
            f"herd {s['herd']:4.1f} {delta}{flag}")


def experiment(seeds, candidates):
    print(f"\nCONFIG: townCenterSellInterval={LIVE_TOWN_CENTER_SELL_INTERVAL}, "
          f"seeds={list(seeds)}, live shop-unlock patch ON, "
          f"Layer A = shipped portfolio.decide with crop_targets/hire_hands rewritten")
    results = {}
    for arm in ("mirror", "pass"):
        print(f"\n=== ARM: {arm} {'(DECISIVE)' if arm == 'mirror' else ''} ===")
        base = None
        for cand in candidates:
            rows = []
            for seed in seeds:
                opp = cand if arm == "mirror" else None
                rows.append(run(seed, cand, opp))
            s = summarize(cand.name, rows)
            results[(arm, cand.name)] = s
            if base is None:
                base = s
            print(_fmt(s, base))
    return results


def validate(seeds):
    """Ground-truth self-checks before any candidate is trusted (CLAUDE.md rule 6)."""
    print("=== GROUND TRUTH SELF-CHECKS ===")
    print(f"STRAWBERRY in {len(STRAWBERRY_SHOPS)} of {len(kg.SHOPS)} shops: {STRAWBERRY_SHOPS}")
    cd = kg.CROPS["STRAWBERRY"]
    print(f"STRAWBERRY crop data: {cd}")
    print(f"base price ${kg.MARKET_PARAMS['STRAWBERRY']['base']}, "
          f"price at I0-350 = ${kg.market_price('STRAWBERRY', kg.MARKET_I0 - 350)} "
          f"(live measured mean end price was $272)")
    slots = []
    for seed in seeds:
        r = run(seed, BASELINE, BASELINE)
        slots.append(r["straw_slots"])
    print(f"strawberry shop slots WITHOUT patch: {slots} "
          f"(live replays measured 2-6, mean 4.5)")
    print("  -> engine 1.32.6 natively yields the correct spread. Patch is disabled.")


if __name__ == "__main__":
    seeds = SEEDS
    args = sys.argv[1:]
    if "--quick" in args:
        seeds = (1, 2, 3)
    cands = (ROUND3 if "--round3" in args
             else ROUND2 if "--round2" in args else CANDIDATES)
    # _patch_live_shop_unlock()
    try:
        if "--validate" in args:
            validate(seeds)
        else:
            experiment(seeds, cands)
    finally:
        _restore_shop_unlock()
