"""S-1: Step 1 of `docs/analyzes/local-optimum-analysis-2026-08-20.md` s6 -- unpin the
plumbing, measured **jointly with the portfolio**, never one factor at a time.

The analysis's central measured claim is that at a local optimum the interaction term
exceeds both main effects (-$19,221 on a $47,128 baseline), so a one-factor result cannot
predict a joint one. Applying that lesson to Step 1 means the plumbing fixes must be
crossed with a portfolio that actually wants the freedom they create -- a plumbing fix
measured on the shipped portfolio alone would be expected to read neutral-or-negative
(it only enables spending) and would be the same error again.

Factors:
  plumbing in {none, B, B+C, B+C+Q}   -- see `sim_s1_plumbing.py` for what each releases
  portfolio in {shipped, shifted}     -- shifted = wheat tiles 16->8, strawberry 0->8
                                         (8-9 tiles is what J-1 actually realized even when
                                         asking 16, so 8 is the honest ask)

Reports mean / sd / worst seed (W2g's distribution clause), the hard gate
(`plants_lost_unwatered`, `animals_lost_unfed`), and the mechanism columns -- peak herd,
realized strawberry tiles, idle rate, and `guard_trips` (which counts market-queue
truncations, so substrate Q's relevance is visible rather than assumed).

    uv run python docs/research/sim_s1_plumbing_factorial.py            # 3-seed scoping
    uv run python docs/research/sim_s1_plumbing_factorial.py 1,2,3,4,5,6,7,8
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402
import sim_s1_plumbing as plumb  # noqa: E402

SEEDS = tuple(int(s) for s in sys.argv[1].split(",")) if len(sys.argv) > 1 else (1, 2, 3)
_PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

PLUMBING = (
    ("none",  dict(bootstrap=False, caps=False, queue=False)),
    ("B",     dict(bootstrap=True,  caps=False, queue=False)),
    ("B+C",   dict(bootstrap=True,  caps=True,  queue=False)),
    ("B+C+Q", dict(bootstrap=True,  caps=True,  queue=True)),
)
PORTFOLIOS = (
    ("shipped", 16, 0),
    ("shifted",  8, 8),
)

_orig_crop_targets = portfolio._crop_targets
STRAW_TARGET = [0]


def _crop_targets_with_strawberry(day, opponent_farm):
    targets = _orig_crop_targets(day, opponent_farm)
    n = STRAW_TARGET[0]
    if n > 0 and not routing.planting_cutoff_passed("STRAWBERRY", day):
        targets["STRAWBERRY"] = n
    return targets


def run_one(seed: int, mirror: bool) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": 30 * 24, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)
    rs = {0: RouterState(), 1: RouterState()}
    metrics = {i: EpisodeMetrics(strategy_tag="s1", opponent="x", player_index=i) for i in (0, 1)}

    peak_herd = peak_straw = 0
    unit_actions = idle = 0
    while not env.done:
        payloads = {}
        for i in (0, 1):
            if i == 1 and not mirror:
                payloads[i] = _PASS_ACTION
                continue
            parsed = state.parse_observation(env.state[i].observation)
            action, rs[i] = routing.route_turn(parsed, portfolio.decide(parsed), metrics[i], rs[i])
            payloads[i] = action
            if i == 0:
                acts = [action.get("farmer", ["PASS"]), *action.get("hands", [])]
                unit_actions += len(acts)
                idle += sum(1 for a in acts if a and a[0] == "PASS")
        farm = env.state[0].observation["farms"][0]
        tiles = [t for row in farm["tiles"] for t in row]
        peak_herd = max(peak_herd, sum(1 for t in tiles if routing._is_animal(t)))
        peak_straw = max(peak_straw, sum(
            1 for t in tiles if routing._is_plant(t) and t.get("crop") == "STRAWBERRY"))
        env.step([payloads[0], payloads[1]])

    collected = telemetry.collect_episode_metrics(env, 0, "s1", "x")
    return {
        "money": env.state[0].reward,
        "plost": collected.plants_lost_unwatered,
        "alost": collected.animals_lost_unfed,
        "peak_herd": peak_herd,
        "peak_straw": peak_straw,
        "idle_pct": 100.0 * idle / max(unit_actions, 1),
        "queue_drops": metrics[0].guard_trips,
    }


def report(label: str, rows: list[dict]) -> float:
    money = [r["money"] for r in rows]
    mean, sd, worst = statistics.mean(money), statistics.pstdev(money), min(money)
    plost, alost = sum(r["plost"] for r in rows), sum(r["alost"] for r in rows)
    health = "CLEAN" if (plost == 0 and alost == 0) else f"VIOLATION p={plost} a={alost}"
    print(f"    {label:24s} mean=${mean:>7.0f} sd=${sd:>6.0f} worst=${worst:>7.0f} "
          f"herd={statistics.mean(r['peak_herd'] for r in rows):>4.1f} "
          f"straw={statistics.mean(r['peak_straw'] for r in rows):>4.1f} "
          f"idle={statistics.mean(r['idle_pct'] for r in rows):>4.1f}% "
          f"qdrop={statistics.mean(r['queue_drops'] for r in rows):>5.0f}  {health}", flush=True)
    return mean


def main() -> None:
    orig_wheat = portfolio._WHEAT_TILES
    assert orig_wheat == 16, f"shipped _WHEAT_TILES moved to {orig_wheat}; re-baseline first"
    portfolio._crop_targets = _crop_targets_with_strawberry
    results: dict[tuple[str, str, str], float] = {}
    try:
        for arm, mirror in (("mirror", True), ("pass", False)):
            print(f"\n=== ARM: {arm} {'(DECISIVE)' if mirror else '(reported)'} ===")
            for pname, flags in PLUMBING:
                print(f"  -- plumbing: {pname}")
                for fname, wheat, straw in PORTFOLIOS:
                    plumb.apply(**flags)
                    portfolio._WHEAT_TILES = wheat
                    STRAW_TARGET[0] = straw
                    rows = [run_one(s, mirror) for s in SEEDS]
                    tag = " (SHIPPED)" if (pname == "none" and fname == "shipped") else ""
                    results[(arm, pname, fname)] = report(f"{fname}{tag}", rows)
    finally:
        portfolio._WHEAT_TILES = orig_wheat
        portfolio._crop_targets = _orig_crop_targets
        STRAW_TARGET[0] = 0
        plumb.revert_all()

    print("\n=== INTERACTION: does plumbing pay only when the portfolio moves? (mirror) ===")
    base = results[("mirror", "none", "shipped")]
    print(f"  baseline (none/shipped) = ${base:,.0f}")
    for pname, _ in PLUMBING:
        if pname == "none":
            continue
        plumb_alone = results[("mirror", pname, "shipped")] - base
        port_alone = results[("mirror", "none", "shifted")] - base
        joint = results[("mirror", pname, "shifted")] - base
        print(f"  {pname:6s}: plumbing_alone={plumb_alone:+8.0f}  portfolio_alone={port_alone:+8.0f}  "
              f"additive={plumb_alone + port_alone:+8.0f}  JOINT={joint:+8.0f}  "
              f"interaction={joint - (plumb_alone + port_alone):+8.0f}")


if __name__ == "__main__":
    print("S-1: plumbing x portfolio factorial. Control = plumbing 'none', portfolio 'shipped'.")
    print("Reference (shipped, 8 seeds): mirror $49,834 (sd $3,311, worst $43,898); "
          "pass $68,221 (sd $4,874, worst $61,852)")
    print("HARD GATE: plants_lost_unwatered == 0 AND animals_lost_unfed == 0.\n")
    main()
