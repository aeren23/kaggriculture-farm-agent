"""Path B's first concrete build: a day-indexed crew RAMP, informed by (not copied from)
the meta blueprint's observed structure.

Every prior test of `hire_hands` has been FLAT: crew-ceiling.md's C-1/C-2 tested flat
increases above 10 (catastrophic cash craters); `step2-layer-a-search.md` tested flat
decreases below 10 (catastrophic animal-death violations). **A ramp that starts low and
settles at the already-validated value of 10 has never been tested**, and it is the one
axis the meta blueprint's own decoded structure names directly
(`bench_meta_trace_profile.py`, from earlier this session): their crew ramps
4->6->8->10->11->12 across the first ~10 days, cheaper than our flat 10 in the first six
days and only more expensive once land/animals expand the daily task supply.

**This uses only the STRUCTURE (the shape of a ramp), not any literal trace.** The exact
day thresholds below are original to this script, chosen to settle at day 6-7 (matching
the meta's rough pace) at the SAME value of 10 this project has independently validated
from both directions today -- so the candidate can only differ from shipped in the first
week, and should be no worse than shipped after that by construction, not by measurement.

Wraps `portfolio.decide` via the established `dataclasses.replace(intent, hire_hands=...)`
pattern already used by `sim_strawberry_portfolio.py`'s `Candidate` class for exactly this
field -- not the P4-4 anti-pattern (that was about inconsistent multi-site engine-constant
overrides; a single DayIntent field via `replace` is this project's own established
per-candidate override mechanism).

    uv run python docs/research/sim_crew_ramp.py            # 8-seed sweep
"""
from __future__ import annotations

import os
import statistics
import sys
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def ramp_gentle(day: int) -> int:
    """4 -> 6 -> 8 -> 10, settling day 6. Roughly the meta's own decoded pace."""
    if day == 0:
        return 4
    if day <= 2:
        return 6
    if day <= 4:
        return 8
    return 10


def ramp_fast(day: int) -> int:
    """6 -> 8 -> 10, settling day 3 -- less early saving, less early risk."""
    if day == 0:
        return 6
    if day <= 2:
        return 8
    return 10


CANDIDATES = {
    "flat10 (SHIPPED)": lambda day: 10,
    "ramp_gentle": ramp_gentle,
    "ramp_fast": ramp_fast,
}


def decide_with_ramp(parsed, hire_fn):
    intent = portfolio.decide(parsed)
    return replace(intent, hire_hands=hire_fn(parsed.day))


def run_one(hire_fn, seed: int, mirror: bool) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": 30 * 24, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    rs = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="ramp", opponent="x", player_index=i) for i in (0, 1)}
    while not env.done:
        payloads = {}
        for i in (0, 1):
            if i == 1 and not mirror:
                payloads[i] = _PASS_ACTION
                continue
            parsed = state.parse_observation(env.state[i].observation)
            intent = decide_with_ramp(parsed, hire_fn)
            action, rs[i] = routing.route_turn(parsed, intent, metrics[i], rs[i])
            payloads[i] = action
        env.step([payloads[0], payloads[1]])
    collected = telemetry.collect_episode_metrics(env, 0, "ramp", "x")
    return {
        "money": env.state[0].reward,
        "plost": collected.plants_lost_unwatered,
        "alost": collected.animals_lost_unfed,
    }


def report(label: str, rows: list[dict]) -> float:
    money = [r["money"] for r in rows]
    mean, sd, worst = statistics.mean(money), statistics.pstdev(money), min(money)
    plost, alost = sum(r["plost"] for r in rows), sum(r["alost"] for r in rows)
    health = "CLEAN" if (plost == 0 and alost == 0) else f"VIOLATION plost={plost} alost={alost}"
    print(f"    {label:20s} mean=${mean:>8,.0f} sd=${sd:>7,.0f} worst=${worst:>8,.0f}  {health}", flush=True)
    return mean


def main() -> None:
    for arm, mirror in (("mirror", True), ("pass", False)):
        print(f"\n=== ARM: {arm} {'(DECISIVE)' if mirror else '(reported)'} ===")
        for label, hire_fn in CANDIDATES.items():
            rows = [run_one(hire_fn, s, mirror) for s in SEEDS]
            report(label, rows)


if __name__ == "__main__":
    print("Crew-ramp sweep. Reference (shipped, 8 seeds): "
          "mirror $49,834 (sd $3,311, worst $43,898); pass $68,221 (sd $4,874, worst $61,852)")
    print("HARD GATE: plants_lost_unwatered == 0 AND animals_lost_unfed == 0.\n")
    main()
