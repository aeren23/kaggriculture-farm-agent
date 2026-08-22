"""Step 2 of `docs/analyzes/local-optimum-analysis-2026-08-20.md` s6: an offline,
JOINT search over Layer A's portfolio constants, replacing one-factor-at-a-time sweeps.

Every NO-GO this project has recorded (~20 experiments, `docs/plans/step1-unpin-plumbing.md`
and its ancestors) tested one constant with the rest pinned at their shipped values, and the
measured interaction terms (up to 41% of the baseline bank, sign-flipping between cells --
`sim_j1_wheat_strawberry_factorial.py`) prove that method cannot see this portfolio's real
neighbourhood. This script is the method-level fix: coordinate descent over five Layer A
constants TOGETHER, evaluated by full-season rollouts, rather than another hand-picked
single change.

**Axes searched** (module-attribute patches, P4-4's standing rule; STRAWBERRY is
deliberately NOT an axis -- closed for three independent reasons this session,
`step1-unpin-plumbing.md` s9.3 -- and LAND_TARGET_QUADRANTS is fixed at shipped 2, already
exhaustively closed at 1 and 3 in `priority-3/opening-sequence.md`):

    WHEAT_TILES    portfolio._WHEAT_TILES               {16 (shipped), 12, 20}
    MELON_TILES    portfolio._MELON_POSTURE's hold tier  {15 (shipped), 10, 20}
                   (patched as a whole tuple -- `_MELON_POSTURE`'s rows bake in
                   `_MELON_TILES`'s value at Python's tuple-literal evaluation time, so
                   patching `_MELON_TILES` alone is a no-op; confirmed by reading the
                   source, not assumed)
    COW_TARGET     portfolio._COW_TARGET                 {16 (shipped), 12, 20}
    SHEEP_TARGET   portfolio._SHEEP_TARGET                {2 (shipped), 0, 4}
    HIRE_HANDS     portfolio._HIRE_HANDS                  {10 (shipped), 8, 6}
                   (only the DOWN direction is untested -- flat lifts above 10 are
                   `crew-ceiling.md`'s decisive, catastrophic NO-GO and are not re-run)

**Method: coordinate descent, not full grid.** 3^5 = 243 combinations at 8-seed/2-arm
would be ~4,000 episodes -- not affordable in a session. Coordinate descent starts at the
shipped point, tries each axis's two alternatives holding everything else at the current
best, keeps whichever setting wins on a CHEAP N-seed mirror-only screen (health-gate
filtered), and repeats for a second full pass to catch order-dependence. This is
EXPLORATION, not a verdict -- every one of today's reversals (S-2's 3-seed-vs-8-seed flip)
says a screening result must be reverified before it means anything. `main()`'s final step
re-measures the converged point at full rule-7 rigour: 8 seeds, both arms, health gate,
W2g distribution clause.

**Explicitly not the rejected Layer C planner** (`main.py`'s `_PLANNER_ENABLED` comment):
that searched IN-GAME, per turn, over day-plans, and lost because a short rollout horizon
cannot see an investment pay back. This searches OFFLINE, over CONSTANTS, scored on
COMPLETE seasons -- different object, different cost, different failure mode.

    uv run python docs/research/sim_search_layer_a.py            # full coordinate descent
    uv run python docs/research/sim_search_layer_a.py verify      # re-verify a specific point at 8 seeds/2 arms
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}
SCREEN_SEEDS = (1, 2, 3, 4, 5)     # cheap per-step screen during descent
FULL_SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)

AXES = {
    "WHEAT_TILES":  (16, 12, 20),
    "MELON_TILES":  (15, 10, 20),
    "COW_TARGET":   (16, 12, 20),
    "SHEEP_TARGET": (2, 0, 4),
    "HIRE_HANDS":   (10, 8, 6),
}
SHIPPED_POINT = {axis: values[0] for axis, values in AXES.items()}

_ORIG_MELON_POSTURE = portfolio._MELON_POSTURE
_ORIG_WHEAT_TILES = portfolio._WHEAT_TILES
_ORIG_COW_TARGET = portfolio._COW_TARGET
_ORIG_SHEEP_TARGET = portfolio._SHEEP_TARGET
_ORIG_HIRE_HANDS = portfolio._HIRE_HANDS


def _melon_posture_for(hold_tiles: int) -> tuple:
    """Rebuilds `_MELON_POSTURE` with a different hold-tier tile count, keeping the
    thresholds and floors -- and the high-commitment panic-sell tier -- exactly as
    shipped."""
    return (
        (5, hold_tiles, _ORIG_MELON_POSTURE[0][2]),
        (15, hold_tiles, _ORIG_MELON_POSTURE[1][2]),
        _ORIG_MELON_POSTURE[2],
    )


def apply_point(point: dict) -> None:
    portfolio._WHEAT_TILES = point["WHEAT_TILES"]
    portfolio._MELON_POSTURE = _melon_posture_for(point["MELON_TILES"])
    portfolio._COW_TARGET = point["COW_TARGET"]
    portfolio._SHEEP_TARGET = point["SHEEP_TARGET"]
    portfolio._HIRE_HANDS = point["HIRE_HANDS"]


def revert() -> None:
    portfolio._WHEAT_TILES = _ORIG_WHEAT_TILES
    portfolio._MELON_POSTURE = _ORIG_MELON_POSTURE
    portfolio._COW_TARGET = _ORIG_COW_TARGET
    portfolio._SHEEP_TARGET = _ORIG_SHEEP_TARGET
    portfolio._HIRE_HANDS = _ORIG_HIRE_HANDS


def run_one(seed: int, mirror: bool) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": 30 * 24, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    rs = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="search", opponent="x", player_index=i) for i in (0, 1)}
    while not env.done:
        payloads = {}
        for i in (0, 1):
            if i == 1 and not mirror:
                payloads[i] = _PASS_ACTION
                continue
            parsed = state.parse_observation(env.state[i].observation)
            action, rs[i] = routing.route_turn(parsed, portfolio.decide(parsed), metrics[i], rs[i])
            payloads[i] = action
        env.step([payloads[0], payloads[1]])
    collected = telemetry.collect_episode_metrics(env, 0, "search", "x")
    return {
        "money": env.state[0].reward,
        "plost": collected.plants_lost_unwatered,
        "alost": collected.animals_lost_unfed,
    }


def evaluate(point: dict, seeds: tuple[int, ...], both_arms: bool = False) -> dict:
    """Screen (mirror-only, health-filtered) or full (both arms) evaluation of one point."""
    apply_point(point)
    try:
        arms = (("mirror", True), ("pass", False)) if both_arms else (("mirror", True),)
        result = {}
        for arm_name, mirror in arms:
            rows = [run_one(s, mirror) for s in seeds]
            money = [r["money"] for r in rows]
            plost = sum(r["plost"] for r in rows)
            alost = sum(r["alost"] for r in rows)
            result[arm_name] = {
                "mean": statistics.mean(money), "sd": statistics.pstdev(money),
                "worst": min(money), "plost": plost, "alost": alost,
                "health": plost == 0 and alost == 0,
            }
        return result
    finally:
        revert()


def score(result: dict) -> float:
    """Mirror mean, disqualified (very negative) if the health gate fails.
    A screen-stage disqualification is provisional -- health can still shift between
    5-seed and 8-seed samples, per S-2/S-3b's lesson -- so any promising point is
    re-verified in full before being trusted regardless of this score."""
    m = result["mirror"]
    return m["mean"] if m["health"] else m["mean"] - 1_000_000


def fmt_point(point: dict) -> str:
    return " ".join(f"{k}={v}" for k, v in point.items())


def coordinate_descent() -> dict:
    current = dict(SHIPPED_POINT)
    baseline_result = evaluate(current, SCREEN_SEEDS)
    best_score = score(baseline_result)
    print(f"START  {fmt_point(current)}  mirror(5-seed)=${baseline_result['mirror']['mean']:,.0f} "
          f"health={baseline_result['mirror']['health']}", flush=True)

    for pass_num in (1, 2):
        print(f"\n--- pass {pass_num} ---", flush=True)
        improved_this_pass = False
        for axis in AXES:
            for candidate_value in AXES[axis]:
                if candidate_value == current[axis]:
                    continue
                trial = dict(current)
                trial[axis] = candidate_value
                result = evaluate(trial, SCREEN_SEEDS)
                s = score(result)
                flag = ""
                if s > best_score:
                    current = trial
                    best_score = s
                    improved_this_pass = True
                    flag = "  <- ACCEPTED"
                print(f"  {axis}={candidate_value:<4d} mirror(5-seed)=${result['mirror']['mean']:>8,.0f} "
                      f"health={result['mirror']['health']}{flag}", flush=True)
        print(f"  end of pass {pass_num}: {fmt_point(current)}", flush=True)
        if not improved_this_pass:
            print("  no improvement this pass -- converged", flush=True)
            break

    return current


def verify_full(point: dict, label: str) -> None:
    print(f"\n=== FULL VERIFICATION (8 seeds, both arms): {label} ===")
    print(f"  point: {fmt_point(point)}")
    result = evaluate(point, FULL_SEEDS, both_arms=True)
    for arm in ("mirror", "pass"):
        r = result[arm]
        health = "CLEAN" if r["health"] else f"VIOLATION plost={r['plost']} alost={r['alost']}"
        print(f"  {arm:6s} mean=${r['mean']:>8,.0f} sd=${r['sd']:>7,.0f} worst=${r['worst']:>8,.0f}  {health}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "verify":
        verify_full(SHIPPED_POINT, "shipped (control)")
    else:
        print("Layer A coordinate-descent search. Screen = 5-seed mirror-only, health-filtered.")
        print("Shipped reference (8 seeds, from prior sessions): "
              "mirror $49,834 (sd $3,311, worst $43,898); pass $68,221 (sd $4,874, worst $61,852)\n")
        verify_full(SHIPPED_POINT, "shipped (control) -- harness validity check")
        winner = coordinate_descent()
        print(f"\n=== CONVERGED POINT ===\n  {fmt_point(winner)}")
        verify_full(SHIPPED_POINT, "shipped (control)")
        verify_full(winner, "coordinate-descent winner")
