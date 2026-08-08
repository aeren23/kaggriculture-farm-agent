"""Experiment 1 -- which Day 0-14 opening build order wins? (agent-design.md section 6.5)

Five candidate openings, each run to day 30 on a fixed seed set, against both a
`pass` opponent (zero market contention) and a mirror of itself (realistic
contention on melon/wool/fertilizer, whose headroom is shared).

From day 15 onward every candidate runs an **identical** steady-state policy, so
any difference in final banked money is attributable to the opening alone.

Run:  uv run python docs/research/sim_opening_build_order.py
"""

from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import sim_harness as H

SEEDS = [1, 2, 3, 4, 5]
OPPONENTS = ["pass", "mirror"]
GROWER_SHARES = [0.0, 0.20]  # ranking must survive this harness knob to be trusted


def _run_grid(share: float) -> dict[tuple[str, str], list[H.EpisodeResult]]:
    H._GROWER_SHARE = share
    results: dict[tuple[str, str], list[H.EpisodeResult]] = {}
    for key, plan in H.OPENING_CANDIDATES.items():
        for opponent in OPPONENTS:
            runs = [
                H.run_episode(
                    lambda p=plan: H.SimPolicy(p, router="greedy"),
                    seed=seed, opponent=opponent, days=30, label=key,
                )
                for seed in SEEDS
            ]
            results[(key, opponent)] = runs
    return results


def _mean(values: list[float]) -> float:
    return statistics.mean(values) if values else 0.0


def _report(share: float, results: dict[tuple[str, str], list[H.EpisodeResult]]) -> None:
    print(f"\n{'=' * 100}")
    print(f"GROWER SHARE = {share:.2f}   (fraction of crew prioritising growth over animal chores)")
    print("=" * 100)
    header = (
        f"{'candidate':20s} {'opp':7s} {'final $':>10s} {'sd':>7s} "
        f"{'d10 $':>8s} {'d15 $':>8s} {'d15 geese':>9s} {'geese_end':>9s} "
        f"{'cov':>5s} {'walk':>5s} {'lost':>5s}"
    )
    print(header)
    print("-" * len(header))
    for key in H.OPENING_CANDIDATES:
        for opponent in OPPONENTS:
            runs = results[(key, opponent)]
            finals = [r.final_money for r in runs]
            print(
                f"{key:20s} {opponent:7s} {_mean(finals):>10,.0f} "
                f"{(statistics.stdev(finals) if len(finals) > 1 else 0):>7,.0f} "
                f"{_mean([r.day10_money for r in runs]):>8,.0f} "
                f"{_mean([r.day15_money for r in runs]):>8,.0f} "
                f"{_mean([r.day15_assets.get('geese', 0) for r in runs]):>9.1f} "
                f"{_mean([r.final_assets['geese'] for r in runs]):>9.1f} "
                f"{_mean([r.stats.mean_coverage() for r in runs]):>5.2f} "
                f"{_mean([r.stats.walk_fraction() for r in runs]):>5.2f} "
                f"{_mean([r.plants_lost + r.animals_lost for r in runs]):>5.1f}"
            )

    for opponent in OPPONENTS:
        ranked = sorted(
            H.OPENING_CANDIDATES,
            key=lambda k: _mean([r.final_money for r in results[(k, opponent)]]),
            reverse=True,
        )
        spread = _mean([
            statistics.stdev([r.final_money for r in results[(k, opponent)]])
            for k in H.OPENING_CANDIDATES
        ])
        top = _mean([r.final_money for r in results[(ranked[0], opponent)]])
        second = _mean([r.final_money for r in results[(ranked[1], opponent)]])
        gap = top - second
        verdict = "SEPARATED" if gap > spread else "INSIDE NOISE -- inconclusive"
        print(f"\n  vs {opponent}: ranking = {' > '.join(ranked)}")
        print(f"    top-vs-second gap ${gap:,.0f} against mean seed spread ${spread:,.0f}  ->  {verdict}")


def _health_gate(all_results: list[H.EpisodeResult]) -> None:
    invalid = [r for r in all_results if not r.comparison_valid()]
    at_bar = [r for r in all_results if r.meets_phase3_bar()]
    print(f"\n{'=' * 100}")
    print("HEALTH GATE (validity control 2)")
    print("=" * 100)
    print(f"  episodes run                       : {len(all_results)}")
    print(f"  comparison-invalid (losses dominate): {len(invalid)}")
    print(f"  meeting Phase 3's zero-loss bar     : {len(at_bar)}  "
          f"(the prototype router is not expected to -- that is Phase 3's job)")
    print(f"  mean plants lost / animals lost     : "
          f"{_mean([r.plants_lost for r in all_results]):.1f} / "
          f"{_mean([r.animals_lost for r in all_results]):.1f}")
    worst = sorted(all_results, key=lambda r: -(r.plants_lost + r.animals_lost))[:5]
    print("  worst runs:")
    for r in worst:
        print(f"    {r.label:20s} seed={r.seed} opp={r.opponent:7s} "
              f"plants_lost={r.plants_lost:3d} animals_lost={r.animals_lost:3d} "
              f"guard_trips={r.guard_trips}")


def main() -> None:
    if not H.self_check():
        raise SystemExit("harness self-check failed -- results would be meaningless")
    print()
    print("Experiment 1 -- opening build order")
    print(f"  candidates : {list(H.OPENING_CANDIDATES)}")
    print(f"  seeds      : {SEEDS}")
    print(f"  opponents  : {OPPONENTS}")
    print("  horizon    : full 30-day season; shared steady-state policy from day 15")
    print("  NOTE: HIRE is a market order capped at 10/turn, and the harness hires only")
    print("        at hour 0, so the crew is 10 hands + 1 farmer in every run.")

    everything: list[H.EpisodeResult] = []
    for share in GROWER_SHARES:
        results = _run_grid(share)
        _report(share, results)
        for runs in results.values():
            everything.extend(runs)
    _health_gate(everything)


if __name__ == "__main__":
    main()
