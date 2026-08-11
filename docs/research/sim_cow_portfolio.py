"""Does a cow/milk allocation beat the shipped geese-centric portfolio (section 1.6)?

**Research tooling, not production code.** Nothing in `agent/` imports it; pytest does
not collect it (`sim_*.py` does not match `test_*.py`).

Why this exists: `docs/research/ladder-performance-analysis.md` found that across 20 real
ladder episodes **no opponent ran 4+ geese** (mean 0.7) while 9 of 20 ran 4+ cows, and
milk realised a mean end-of-season price of **$310 against a $160 base** -- chronically
under-supplied. On realised prices a cow looked worth ~4x a goose. That was recorded as
an open question with an explicit counter-case: milk floors at just **+76 units** of net
oversupply, so the premium may be a *free-rider effect* that exists only because almost
nobody currently competes for it.

**The mirror arm is the decisive test.** A `pass` opponent produces none of the
contention that would collapse milk, so a cow candidate winning there proves nothing. Two
cow-heavy players sharing a 76-unit floor is the scenario that refutes the hypothesis, and
the verdict is weighted on mirror accordingly. An asymmetric arm (our candidate vs a
ladder-realistic cow opponent) is run as well, since real opponents do not mirror us
exactly.

**How cows are expressed without touching shipped code.** `DayIntent` has no
`cow_target`, and `routing._animal_orders` iterates only GOOSE/SHEEP. Everything *else*
in Layer B is already species-agnostic -- placement, fetching, pasture building,
feeding, caring, harvesting all iterate `("GOOSE","SHEEP","COW")` and read
`constants.ANIMALS[animal]["structure"]`, and `feedable_herd_growth` counts the whole
herd because every species eats WHEAT. So this script monkeypatches exactly two things,
mirroring the shipped logic and adding COW:

  * `routing._animal_orders`  -- purchase cows against a `cow_target`.
  * `routing._market_orders`  -- count cows in `wants_more_animals`, which sizes the
    wheat sell-reserve. Missing this would recreate blocker B3 (the reserve collapsing
    to 1 unit and starving the herd) for cows specifically.

Both patches are reverted after every arm. Nothing under `agent/` is modified.

Run:
    uv run python docs/research/sim_cow_portfolio.py --validate   # validity controls only
    uv run python docs/research/sim_cow_portfolio.py              # full experiment
"""

from __future__ import annotations

import copy
import os
import statistics
import sys
from dataclasses import dataclass, field
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402

from agent import actions, constants, portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
SEASON_DAYS = 30
TPD = constants.TURNS_PER_DAY
# CLAUDE.md rule 7 / section 6.8: the LIVE value, not the package default of 12.
LIVE_TOWN_CENTER_SELL_INTERVAL = 24
PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

_REAL_ANIMAL_ORDERS = routing._animal_orders
_REAL_MARKET_ORDERS = routing._market_orders


@dataclass
class CowIntent:
    """`DayIntent` plus a cow target. Duck-types as a DayIntent everywhere Layer B
    reads it; only the patched functions below look at `cow_target`."""

    hire_hands: int = 10
    land_target: int = 1
    geese_target: int = 0
    sheep_target: int = 0
    cow_target: int = 0
    crop_targets: dict[str, int] = field(default_factory=dict)
    sell_floor: dict[str, int] = field(default_factory=dict)


def _animal_orders_with_cows(metrics, farm, shed, intent):
    """Shipped `_animal_orders`, with COW added. Same gate, same guard, same order."""
    orders: list[list[str]] = []
    targets = (("GOOSE", intent.geese_target), ("SHEEP", intent.sheep_target),
               ("COW", getattr(intent, "cow_target", 0)))
    for animal, target in targets:
        if target <= 0:
            continue
        held_or_placed = shed.get(animal, 0) + sum(
            1 for row in farm["tiles"] for tile in row
            if routing._is_animal(tile) and tile.get("animal") == animal
        )
        wanted = routing.feedable_herd_growth(farm, shed, max(0, target - held_or_placed))
        if wanted <= 0:
            continue
        guarded = actions.guarded_buy_shed_item(
            metrics, "BUY_ANIMAL", animal, wanted, shed, constants.SHED_CAPACITY,
            farm["money"], constants.ANIMALS[animal]["cost"],
        )
        if guarded != ["PASS"]:
            orders.append(guarded)
    return orders


def _market_orders_with_cows(metrics, farm, private, market_state, intent, day, hour):
    """Shipped `_market_orders`, with COW counted in `wants_more_animals`.

    That flag sizes the wheat sell-reserve; leaving cows out of it would let the reserve
    collapse while cows still needed feeding -- blocker B3's exact failure mode.
    """
    orders = routing._hire_orders(farm, hour, intent.hire_hands)
    if hour == 1:
        orders += routing._land_orders(farm, intent)
        orders += routing._animal_orders(metrics, farm, private["shed"], intent)
        orders += routing._seed_orders(metrics, farm, private, intent, day)
    herd_size = sum(1 for row in farm["tiles"] for tile in row if routing._is_animal(tile))
    placed_or_held = herd_size + sum(private["shed"].get(a, 0) for a in ("GOOSE", "SHEEP", "COW"))
    wants_more_animals = placed_or_held < (
        intent.geese_target + intent.sheep_target + getattr(intent, "cow_target", 0)
    )
    orders += routing._sell_orders(
        metrics, market_state, private["shed"], intent, herd_size, wants_more_animals
    )
    return actions.truncate_market_orders(metrics, orders, constants.MAX_MARKET_ORDERS_PER_TURN)


def enable_cows():
    routing._animal_orders = _animal_orders_with_cows
    routing._market_orders = _market_orders_with_cows


def disable_cows():
    routing._animal_orders = _REAL_ANIMAL_ORDERS
    routing._market_orders = _REAL_MARKET_ORDERS


# --------------------------------------------------------------------------
# Candidate portfolios. Each wraps the SHIPPED portfolio.decide and overrides
# only the animal allocation, so crops/land/hires/sell-floors stay identical.
# --------------------------------------------------------------------------

def candidate(geese: int, cows: int, sheep: int | None = None):
    def decide(parsed) -> CowIntent:
        base = portfolio.decide(parsed)
        day = parsed.day
        return CowIntent(
            hire_hands=base.hire_hands,
            land_target=base.land_target,
            geese_target=0 if day < 4 else geese,
            sheep_target=base.sheep_target if sheep is None else (0 if day < 15 else sheep),
            # Cows share geese's day-4 start: section 6.5's feed-security gate is what
            # actually paces purchases, and cows have first_yield_day 8, so a later start
            # would forfeit production the season cannot recover.
            cow_target=0 if day < 4 else cows,
            crop_targets=base.crop_targets,
            sell_floor=base.sell_floor,
        )
    return decide


CANDIDATES = [
    ("baseline: 20 geese, 0 cows (SHIPPED)", candidate(geese=20, cows=0)),
    ("cow-supplement: 20 geese, 5 cows", candidate(geese=20, cows=5)),
    ("cow-heavy: 8 geese, 12 cows", candidate(geese=8, cows=12)),
    ("cow-only: 0 geese, 16 cows", candidate(geese=0, cows=16)),
]

# A ladder-realistic cow opponent for the asymmetric arm: juewang1p (episode 92013878,
# $58,129) ran 11 cows + 7 sheep + 0 geese; Jacob Hanlon ran 6 cows + 8 sheep.
LADDER_COW_ARCHETYPE = ("ladder cow archetype: 0 geese, 11 cows, 7 sheep",
                        candidate(geese=0, cows=11, sheep=7))


def run(seed: int, our_decide, opp_decide=None) -> dict:
    """One 30-day season at the LIVE configuration. `opp_decide=None` means `pass`."""
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD,
        "seed": seed,
        "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL,
    }, debug=False)
    env.reset(2)
    rs0, rs1 = RouterState(), RouterState()
    m0 = EpisodeMetrics(strategy_tag="cow-portfolio", opponent="x", player_index=0)
    m1 = EpisodeMetrics(strategy_tag="cow-portfolio", opponent="x", player_index=1)

    while not env.done:
        p0 = state.parse_observation(env.state[0].observation)
        a0, rs0 = routing.route_turn(p0, our_decide(p0), m0, rs0)
        if opp_decide is not None:
            p1 = state.parse_observation(env.state[1].observation)
            a1, rs1 = routing.route_turn(p1, opp_decide(p1), m1, rs1)
        else:
            a1 = PASS_ACTION
        env.step([a0, a1])

    c = telemetry.collect_episode_metrics(env, 0, "cow-portfolio", "x")
    last = env.steps[-1][0].observation
    farm = last.farms[0]
    herd = {a: sum(1 for row in farm["tiles"] for t in row
                   if isinstance(t, dict) and t.get("animal") == a)
            for a in ("GOOSE", "COW", "SHEEP")}
    return dict(
        money=env.state[0].reward, opp_money=env.state[1].reward,
        herd=herd, animals_lost=c.animals_lost_unfed, plants_lost=c.plants_lost_unwatered,
        postcond=c.postcondition_failures, discards=c.shed_discard_events,
        milk_price_end=last.market["prices"]["MILK"],
        milk_inv_end=last.market["inventory"]["MILK"] - constants.MARKET_I0,
        egg_price_end=last.market["prices"]["EGG"],
    )


# --------------------------------------------------------------------------
# Validity controls
# --------------------------------------------------------------------------

def validate_animal_yields():
    """Ground-truth self-check: reproduce section 1.4's measured per-animal season yields
    (goose 56, cow 39, sheep 38 with daily FEED + CARE) directly from the engine."""
    from kaggle_environments.envs.kaggriculture.kaggriculture import interpreter

    print("VALIDITY CONTROL A -- section 1.4's per-animal season yields, from the engine")
    print(f"  {'animal':<7}{'section 1.4':>12}{'measured':>10}{'match':>8}")
    expected = {"GOOSE": 56, "COW": 39, "SHEEP": 38}
    for animal, exp in expected.items():
        env = make("kaggriculture", configuration={
            "episodeSteps": SEASON_DAYS * TPD, "seed": 1,
            "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL}, debug=False)
        env.reset(2)
        struct = constants.ANIMALS[animal]["structure"]
        product = constants.ANIMALS[animal]["product"]
        # Hand-place one animal on a structure next to the farmer, feed+care+harvest daily.
        obs = env.state[0].observation
        farm = obs.farms[0]
        fx, fy = farm["farmer"]
        tx, ty = fx, fy
        farm["tiles"][ty][tx] = {"kind": struct, "animal": animal, "placed_day": 0,
                                 "yield_units": 0, "fed_today": False, "cared_today": False,
                                 "consecutive_unfed": 0, "fertilizer_available": False}
        obs.private["shed"]["WHEAT"] = 900
        harvested = 0
        while not env.done:
            o = env.state[0].observation
            f = o.farms[0]
            t = f["tiles"][ty][tx]
            inv = o.private["inventories"][0]
            if not isinstance(t, dict) or not t.get("animal"):
                break
            if inv.get("WHEAT", 0) < 1:
                act = ["PICKUP", "WHEAT", "20"]
            elif not t.get("fed_today"):
                act = ["FEED"]
            elif not t.get("cared_today"):
                act = ["CARE"]
            elif t.get("yield_units", 0) > 0:
                harvested += t["yield_units"]
                act = ["HARVEST"]
            else:
                act = ["PASS"]
            env.step([{"farmer": act, "hands": [], "market": []}, PASS_ACTION])
        ok = "OK" if abs(harvested - exp) <= 3 else "MISMATCH"
        print(f"  {animal:<7}{exp:>12}{harvested:>10}{ok:>8}")
    print()


def validate_baseline():
    """Reproduce the shipped baseline at the live interval. The melon re-validation
    (simulation-results-town-interval.md) measured $38,103 vs `pass` and $26,413 mirror
    for exactly this configuration; the baseline arm here must land on those."""
    print("VALIDITY CONTROL B -- shipped baseline reproduces the known live-config figures")
    _, base = CANDIDATES[0]
    disable_cows()
    vs_pass = [run(s, base)["money"] for s in SEEDS]
    mirror = [run(s, base, base)["money"] for s in SEEDS]
    print(f"  vs pass : ${statistics.mean(vs_pass):>9,.0f}   (expected ~$38,103)")
    print(f"  mirror  : ${statistics.mean(mirror):>9,.0f}   (expected ~$26,413)")
    print()


# --------------------------------------------------------------------------

def arm(title, pairs, opponent_mode):
    print("=" * 108)
    print(title)
    print("=" * 108)
    print(f"{'candidate':<38}{'money':>10}{'sd':>8}{'geese':>7}{'cows':>6}{'sheep':>7}"
          f"{'lost':>6}{'milk end $':>11}{'milk glut':>10}{'health':>8}")
    results = []
    for label, dec in pairs:
        enable_cows()
        try:
            if opponent_mode == "pass":
                rows = [run(s, dec) for s in SEEDS]
            elif opponent_mode == "mirror":
                rows = [run(s, dec, dec) for s in SEEDS]
            else:  # asymmetric: fixed ladder cow archetype as the opponent
                rows = [run(s, dec, opponent_mode) for s in SEEDS]
        finally:
            disable_cows()
        n = len(rows)
        monies = [r["money"] for r in rows]
        mean = statistics.mean(monies)
        sd = statistics.stdev(monies) if n > 1 else 0.0
        health = "clean" if all(r["postcond"] == 0 and r["discards"] == 0 for r in rows) else "DIRTY"
        print(f"{label:<38}{mean:>10,.0f}{sd:>8,.0f}"
              f"{statistics.mean([r['herd']['GOOSE'] for r in rows]):>7.1f}"
              f"{statistics.mean([r['herd']['COW'] for r in rows]):>6.1f}"
              f"{statistics.mean([r['herd']['SHEEP'] for r in rows]):>7.1f}"
              f"{statistics.mean([r['animals_lost'] for r in rows]):>6.1f}"
              f"{statistics.mean([r['milk_price_end'] for r in rows]):>11,.0f}"
              f"{statistics.mean([r['milk_inv_end'] for r in rows]):>+10,.0f}{health:>8}")
        results.append((label, mean, monies))
    base_label, base_mean, base_monies = results[0]
    print(f"\n  vs baseline ({base_label}):")
    for label, mean, monies in results[1:]:
        wins = sum(1 for b, c in zip(base_monies, monies) if c > b)
        deltas = [c - b for b, c in zip(base_monies, monies)]
        sd_d = statistics.stdev(deltas) if len(deltas) > 1 else 0.0
        sep = "SEPARATED" if abs(statistics.mean(deltas)) > sd_d else "inside noise"
        print(f"    {label:<38}{mean-base_mean:>+10,.0f}   {wins}/{len(SEEDS)} seeds   "
              f"per-seed sd {sd_d:>7,.0f}   -> {sep}")
    print()
    return results


def main() -> None:
    print("=" * 108)
    print("Cow/milk portfolio re-evaluation")
    print("CLAUDE.md rule 7 -- configuration: shipped agent/portfolio.py as the base Layer A")
    print("(only the animal allocation overridden) driving shipped agent/routing.py;")
    print(f"seeds {SEEDS}; episodeSteps {SEASON_DAYS*TPD}; "
          f"townCenterSellInterval {LIVE_TOWN_CENTER_SELL_INTERVAL} (LIVE, section 6.8).")
    print("The MIRROR arm is the decisive test; the pass arm cannot refute a free-rider effect.")
    print("=" * 108)
    print()

    validate_animal_yields()
    if "--validate" in sys.argv:
        validate_baseline()
        return
    validate_baseline()

    arm("ARM 1 -- vs `pass` (NOT decisive: no competition for milk headroom)",
        CANDIDATES, "pass")
    arm("ARM 2 -- MIRROR self-play (DECISIVE: both sides share the 76-unit milk floor)",
        CANDIDATES, "mirror")
    arm("ARM 3 -- asymmetric: our candidate vs the ladder cow archetype (11 cows, 7 sheep)",
        CANDIDATES, LADDER_COW_ARCHETYPE[1])


if __name__ == "__main__":
    main()
