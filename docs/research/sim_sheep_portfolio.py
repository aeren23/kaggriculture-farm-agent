"""Open Question 8: is section 1.6's "1-2 sheep, opportunistic" allocation still right?

**Research tooling, not production code.** Nothing in `agent/` imports it; pytest does
not collect it (`sim_*.py` does not match `test_*.py`). `agent/portfolio.py` and
`agent/routing.py` are **not modified** -- this is a planning pass.

Why this exists: `docs/research/ladder-performance-analysis.md` measured wool realising
**~$229/unit** against its $200 base across 20 real episodes -- the same "still scarce
despite theoretical headroom" signature that preceded the cow/milk reversal. Section
1.6's sheep row sizes the allocation against wool's **59 units to the $1 floor** ("2
sheep produce ~76 wool against 59 units of headroom; a third sells into the floor").

**`sim_wool_absorption.py` shows that 59 is the wrong number to size against** -- it is a
*standing oversupply* threshold, while wool's season *absorption* is **142-394 units
(mean 254)**, because `SHOPS["YARN_STORE"] = ["WOOL"]` is a single-product shop consuming
**2 units per tick**. So the "a third sheep sells into the floor" reasoning is the same
standing-oversupply-vs-flow conflation that produced the `townCenterSellInterval` error
and then the milk/cow error. That makes the sheep row *suspect*, not *wrong*: this script
tests whether more sheep actually helps.

**The reason it may not, and the structural difference from the cow case.** Sheep do not
compete with cows for market headroom -- they compete for the **feed gate**.
`feedable_herd_growth` is a whole-herd cap (`shed_wheat // 3 - herd`, no species term),
and `_animal_orders` iterates **GOOSE, SHEEP, COW -- sheep ahead of cows**. Every sheep
bought is therefore a cow not bought, at a herd ceiling of ~5-6. So the real question is
not "is wool worth producing" but **"is a sheep worth more than the cow it displaces?"**
That is a per-slot comparison, and it is why a `sheep = 0` arm is included: if sheep crowd
cows the way geese did, the winning direction is *down*, not up.

**The mirror arm is decisive.** A `pass` opponent produces none of the wool contention
that would collapse a scarcity premium, so a sheep-heavy candidate winning there proves
nothing. Weight the verdict on mirror.

    uv run python docs/research/sim_sheep_portfolio.py --validate   # controls only
    uv run python docs/research/sim_sheep_portfolio.py              # full experiment
"""

from __future__ import annotations

import os
import statistics
import sys
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402

from agent import constants, portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
SEASON_DAYS = 30
TPD = constants.TURNS_PER_DAY
# CLAUDE.md rule 7 / section 6.8: the LIVE value, not the package default of 12.
LIVE_TOWN_CENTER_SELL_INTERVAL = 24
PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}
SHIPPED_SHEEP_TARGET = 2
SHIPPED_SHEEP_START_DAY = constants.STEADY_STATE_DAY   # 15
SHIPPED_COW_TARGET = constants.COW_TARGET              # 16


# --------------------------------------------------------------------------
# Candidates: wrap the SHIPPED portfolio.decide, override ONLY the sheep
# allocation (and the cow target where a candidate deliberately trades them).
# Crops, land, hires, melon posture and sell floors stay byte-identical.
# --------------------------------------------------------------------------

def candidate(sheep: int, start_day: int = SHIPPED_SHEEP_START_DAY,
              cows: int = SHIPPED_COW_TARGET):
    def decide(parsed):
        base = portfolio.decide(parsed)
        return replace(
            base,
            sheep_target=0 if parsed.day < start_day else sheep,
            cow_target=0 if parsed.day < 4 else cows,
        )
    return decide


CANDIDATES = [
    ("baseline: 2 sheep from d15 (SHIPPED)", candidate(sheep=2)),
    ("no sheep: 0                         ", candidate(sheep=0)),
    ("modest: 4 sheep from d15            ", candidate(sheep=4)),
    ("larger: 6 sheep from d15            ", candidate(sheep=6)),
    ("large:  8 sheep from d15            ", candidate(sheep=8)),
    ("early:  2 sheep from d4             ", candidate(sheep=2, start_day=4)),
    ("early+: 6 sheep from d4             ", candidate(sheep=6, start_day=4)),
]

# Asymmetric arm: a ladder-realistic wool competitor. juewang1p (episode 92013878,
# $58,129) ran 11 cows + 7 sheep; Jacob Hanlon ran 6 cows + 8 sheep. This is the
# opponent that would collapse a wool scarcity premium if one exists.
LADDER_WOOL_ARCHETYPE = ("ladder wool archetype: 7 sheep from d4, 11 cows",
                         candidate(sheep=7, start_day=4, cows=11))


def run(seed: int, our_decide, opp_decide=None) -> dict:
    """One 30-day season at the LIVE configuration. `opp_decide=None` means `pass`."""
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD,
        "seed": seed,
        "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL,
    }, debug=False)
    env.reset(2)
    rs0, rs1 = RouterState(), RouterState()
    m0 = EpisodeMetrics(strategy_tag="sheep-portfolio", opponent="x", player_index=0)
    m1 = EpisodeMetrics(strategy_tag="sheep-portfolio", opponent="x", player_index=1)

    while not env.done:
        p0 = state.parse_observation(env.state[0].observation)
        a0, rs0 = routing.route_turn(p0, our_decide(p0), m0, rs0)
        if opp_decide is not None:
            p1 = state.parse_observation(env.state[1].observation)
            a1, rs1 = routing.route_turn(p1, opp_decide(p1), m1, rs1)
        else:
            a1 = PASS_ACTION
        env.step([a0, a1])

    c = telemetry.collect_episode_metrics(env, 0, "sheep-portfolio", "x")
    last = env.steps[-1][0].observation
    farm = last.farms[0]
    herd = {a: sum(1 for row in farm["tiles"] for t in row
                   if isinstance(t, dict) and t.get("animal") == a)
            for a in ("GOOSE", "COW", "SHEEP")}
    return dict(
        money=env.state[0].reward, opp_money=env.state[1].reward, herd=herd,
        animals_lost=c.animals_lost_unfed, plants_lost=c.plants_lost_unwatered,
        postcond=c.postcondition_failures, discards=c.shed_discard_events,
        wool_price_end=last.market["prices"]["WOOL"],
        wool_inv_end=last.market["inventory"]["WOOL"] - constants.MARKET_I0,
        milk_price_end=last.market["prices"]["MILK"],
        milk_inv_end=last.market["inventory"]["MILK"] - constants.MARKET_I0,
    )


def summarise(label: str, rows: list[dict], baseline: list[float] | None) -> list[float]:
    monies = [r["money"] for r in rows]
    mean = statistics.mean(monies)
    sd = statistics.pstdev(monies)
    dirty = sum(1 for r in rows if r["postcond"] or r["discards"])
    herd = {a: statistics.mean([r["herd"][a] for r in rows]) for a in ("COW", "SHEEP")}
    line = (f"  {label}  ${mean:>9,.0f}  sd ${sd:>7,.0f}  "
            f"cows {herd['COW']:.1f} sheep {herd['SHEEP']:.1f}  "
            f"wool_end ${statistics.mean([r['wool_price_end'] for r in rows]):>6.0f} "
            f"(inv {statistics.mean([r['wool_inv_end'] for r in rows]):>+6.0f})  "
            f"lost {statistics.mean([r['animals_lost'] for r in rows]):.1f}a")
    if baseline is not None:
        delta = mean - statistics.mean(baseline)
        better = sum(1 for m, b in zip(monies, baseline) if m > b)
        line += f"  |  {delta:>+9,.0f}  {better}/{len(monies)}"
    if dirty:
        line += f"  ** HEALTH GATE DIRTY on {dirty} seeds **"
    print(line)
    return monies


def validate_sheep_yield() -> None:
    """Control A -- reproduce section 1.4's per-animal season yields from the engine.

    The cow experiment flagged sheep at 34 measured against 38 expected (MISMATCH) and
    attributed it to its one-action-per-turn driver losing production to `max_held` on
    the longest-interval animal. Re-run here because sheep is now the subject, so a 10%
    error in its absolute yield matters where it previously did not.
    """
    print("VALIDITY CONTROL A -- section 1.4 per-animal season yields, from the engine")
    print(f"  {'animal':<8}{'section 1.4':>12}{'measured':>10}{'verdict':>10}")
    for animal, exp in (("COW", 39), ("SHEEP", 38)):
        env = make("kaggriculture", configuration={
            "episodeSteps": SEASON_DAYS * TPD, "seed": 1,
            "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL}, debug=False)
        env.reset(2)
        obs = env.state[0].observation
        farm = obs.farms[0]
        tx, ty = farm["farmer"]
        farm["tiles"][ty][tx] = {
            "kind": constants.ANIMALS[animal]["structure"], "animal": animal,
            "placed_day": 0, "yield_units": 0, "fed_today": False, "cared_today": False,
            "consecutive_unfed": 0, "fertilizer_available": False,
        }
        obs.private["shed"]["WHEAT"] = 900
        harvested = 0
        while not env.done:
            o = env.state[0].observation
            t = o.farms[0]["tiles"][ty][tx]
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
        verdict = "OK" if abs(harvested - exp) <= 3 else "MISMATCH"
        print(f"  {animal:<8}{exp:>12}{harvested:>10}{verdict:>10}")
    print()


def validate_baseline() -> None:
    """Control B -- the shipped baseline must reproduce the cow experiment's figures.

    `simulation-results-cow-portfolio.md` measured the cow-only portfolio at **$60,247 vs
    `pass`** and **$48,172 mirror** on these same 8 seeds at this same interval. The
    baseline arm here drives the now-shipped `portfolio.decide` (which *is* that policy),
    so it must land on those numbers. If it does not, this harness is not driving the
    shipping stack and nothing below it can be trusted.
    """
    print("VALIDITY CONTROL B -- shipped baseline vs the cow experiment's recorded figures")
    _, base = CANDIDATES[0]
    for arm, opp, expected in (("vs pass", None, 60_247), ("mirror ", base, 48_172)):
        rows = [run(s, base, opp) for s in SEEDS]
        got = statistics.mean([r["money"] for r in rows])
        delta_pct = 100 * (got - expected) / expected
        verdict = "OK" if abs(delta_pct) < 2.0 else "MISMATCH"
        print(f"  {arm}  expected ${expected:>8,}  measured ${got:>9,.0f}  "
              f"({delta_pct:+.1f}%)  {verdict}")
    print()


def main() -> None:
    print("=" * 118)
    print("Open Question 8 -- sheep/wool re-evaluation against the cow-centric portfolio")
    print("CLAUDE.md rule 7 -- configuration: shipped agent/portfolio.py as base Layer A with")
    print("only the sheep (and where stated, cow) target overridden, driving shipped")
    print(f"agent/routing.py; seeds {SEEDS}; townCenterSellInterval "
          f"{LIVE_TOWN_CENTER_SELL_INTERVAL} (LIVE).")
    print("=" * 118)
    print()

    validate_sheep_yield()
    if "--validate" in sys.argv:
        validate_baseline()
        return
    validate_baseline()

    for arm_name, opp in (("ARM 1 -- vs `pass` (NOT decisive)", None),
                          ("ARM 2 -- MIRROR self-play (DECISIVE)", "mirror")):
        print("=" * 118)
        print(arm_name)
        print("=" * 118)
        baseline_monies = None
        for label, decide in CANDIDATES:
            opp_decide = decide if opp == "mirror" else None
            rows = [run(s, decide, opp_decide) for s in SEEDS]
            monies = summarise(label, rows, baseline_monies)
            if baseline_monies is None:
                baseline_monies = monies
        print()

    print("=" * 118)
    print("ARM 3 -- vs a ladder wool competitor (asymmetric)")
    print("=" * 118)
    opp_label, opp_decide = LADDER_WOOL_ARCHETYPE
    print(f"  opponent: {opp_label}")
    baseline_monies = None
    for label, decide in CANDIDATES:
        rows = [run(s, decide, opp_decide) for s in SEEDS]
        monies = summarise(label, rows, baseline_monies)
        if baseline_monies is None:
            baseline_monies = monies


if __name__ == "__main__":
    main()
