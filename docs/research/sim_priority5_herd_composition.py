"""Priority 5 scoping (docs/plans/priority-5/sheep-allocation.md section 2.3): what is the
herd actually made of today, and is the sheep ask still inert?

**Scoping evidence only -- deliberately 3 seeds, not 8.** This answers "is there anything
here worth measuring properly", not "which allocation ships". Any shipping decision needs
the full 8-seed both-arms treatment the plan specifies.

Why this exists: `docs/research/simulation-results-sheep-portfolio.md` (2026-08-12) closed
Open Question 8 with "the shipped 1-2 sheep allocation stands" -- but measured it at a herd
of **5-6**, and explicitly flagged its own per-slot numbers as not transferable once the
feed-gate top-up raised the sustainable herd to ~10 (its own reopening box, tracked as
Open Question 9). That is CLAUDE.md rule 9's exact shape, so the numbers are re-derived
here rather than inherited.

The single most decision-relevant fact it recorded: at herd 5-6, asks of **2, 4, 6 and 8
sheep produced byte-identical episodes** -- one sheep bought on day 27 regardless of the
ask. The ask was not merely under-delivered, it was entirely inert, because
`feedable_herd_growth`'s headroom was already negative by the day sheep are first asked
for. **If that is still true at herd ~10, a cow/sheep ratio sweep cannot measure anything**
and the plan must target the gate instead of the ratio. That is what this script checks.

**Override technique -- monkeypatch, not `dataclasses.replace`.** P4-4 established the hard
way that reconstructing an intent field after the fact is not always equivalent to changing
the constant the intent is derived from, and that the failure is invisible for the deciding
player while diverging in mirror self-play (see `sim_priority4_liquidation_day.py`'s
docstring). `portfolio._SHEEP_TARGET` is read at `decide()` call time, so patching the
module attribute directly is provably the same thing as editing the constant -- and this
script asserts that equivalence rather than assuming it.

    uv run python docs/research/sim_priority5_herd_composition.py
"""
from __future__ import annotations

import dataclasses
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import market, portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3)
SEASON_DAYS = 30
TPD = 24
MARKET_I0 = 10000
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def _is_animal_of(tile, species: str) -> bool:
    return routing._is_animal(tile) and tile.get("animal") == species


def run_one(seed: int, mirror: bool) -> dict:
    """One episode at whatever portfolio._SHEEP_TARGET currently holds."""
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="p5scope", opponent="x", player_index=i) for i in (0, 1)}

    peak_herd = 0
    peak_cows = 0
    peak_sheep = 0
    while not env.done:
        obs0 = env.state[0].observation
        payloads = {}
        for index in (0, 1):
            if index == 1 and not mirror:
                payloads[index] = _PASS_ACTION
                continue
            parsed = state.parse_observation(env.state[index].observation)
            action, router_states[index] = routing.route_turn(
                parsed, portfolio.decide(parsed), metrics[index], router_states[index]
            )
            payloads[index] = action

        farm = obs0.farms[0]
        tiles = [t for row in farm["tiles"] for t in row]
        herd = sum(1 for t in tiles if routing._is_animal(t))
        if herd > peak_herd:
            peak_herd = herd
            peak_cows = sum(1 for t in tiles if _is_animal_of(t, "COW"))
            peak_sheep = sum(1 for t in tiles if _is_animal_of(t, "SHEEP"))

        env.step([payloads[0], payloads[1]])

    obs0 = env.state[0].observation
    inv = obs0.market["inventory"]
    collected = telemetry.collect_episode_metrics(env, 0, "p5scope", "x")
    return {
        "money": env.state[0].reward,
        "peak_herd": peak_herd,
        "peak_cows": peak_cows,
        "peak_sheep": peak_sheep,
        "wool_offset": inv["WOOL"] - MARKET_I0,
        "milk_offset": inv["MILK"] - MARKET_I0,
        "wool_price": market.price("WOOL", inv["WOOL"]),
        "milk_price": market.price("MILK", inv["MILK"]),
        "plants_lost": collected.plants_lost_unwatered,
        "animals_lost": collected.animals_lost_unfed,
    }


def report(name, rows):
    money = [r["money"] for r in rows]
    print(f"  {name:28s} mean=${statistics.mean(money):>7.0f} "
          f"peak_herd={[r['peak_herd'] for r in rows]} "
          f"cows={[r['peak_cows'] for r in rows]} sheep={[r['peak_sheep'] for r in rows]} "
          f"plost={sum(r['plants_lost'] for r in rows)} alost={sum(r['animals_lost'] for r in rows)}",
          flush=True)
    print(f"  {'':28s} wool_end={[r['wool_offset'] for r in rows]} @${rows[0]['wool_price']} "
          f"milk_end={[r['milk_offset'] for r in rows]} @${rows[0]['milk_price']}", flush=True)


def _assert_monkeypatch_equals_replace():
    """P4-4's lesson: verify the override technique before trusting a sweep built on it.

    `dataclasses.replace(intent, sheep_target=N)` and monkeypatching
    `portfolio._SHEEP_TARGET = N` must produce the same intent for the same state.
    If they ever diverge, the sweep is measuring the harness, not the policy.
    """
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD, "seed": 1, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    for _ in range(TPD * 20):  # advance to day 20, well past STEADY_STATE_DAY
        env.step([_PASS_ACTION, _PASS_ACTION])
    parsed = state.parse_observation(env.state[0].observation)

    original = portfolio._SHEEP_TARGET
    try:
        portfolio._SHEEP_TARGET = original
        via_replace = dataclasses.replace(portfolio.decide(parsed), sheep_target=6)
        portfolio._SHEEP_TARGET = 6
        via_patch = portfolio.decide(parsed)
    finally:
        portfolio._SHEEP_TARGET = original

    assert via_replace == via_patch, (
        f"override techniques disagree:\n  replace={via_replace}\n  patch={via_patch}"
    )
    print("[control] monkeypatch == dataclasses.replace for sheep_target: OK\n", flush=True)


if __name__ == "__main__":
    print(f"Scoping only, {len(SEEDS)} seeds. Shipped _SHEEP_TARGET = {portfolio._SHEEP_TARGET}, "
          f"COW_TARGET = {portfolio._COW_TARGET}\n")
    _assert_monkeypatch_equals_replace()

    original = portfolio._SHEEP_TARGET
    try:
        for arm, mirror in (("mirror", True), ("pass", False)):
            print(f"=== ARM: {arm} {'(DECISIVE)' if mirror else ''} ===")
            for sheep in (0, 2, 6):
                portfolio._SHEEP_TARGET = sheep
                rows = [run_one(s, mirror) for s in SEEDS]
                label = f"sheep_target={sheep}" + (" (SHIPPED)" if sheep == original else "")
                report(label, rows)
            print()
    finally:
        portfolio._SHEEP_TARGET = original
