"""Feed-topup acceptance run (section 6.9, Known Risk R1 resolved 2026-08-12):
>=20 episodes vs `starter` and `random`, the shipped cow-centric portfolio plus
`agent/routing.py`'s new `_wheat_topup_order`.

**Research tooling**, but it drives the real submission path -- `env.run(["main.py", ...])`
-- so it measures what would actually be submitted, wiring and all, the same discipline
`sim_phase4b_acceptance.py` established.

This supersedes `sim_phase4b_acceptance.py`'s baseline ($59,644 mean vs `starter`,
$59,386 vs `random`, 20/20 above gate, 0 animal losses across 40 episodes) for one
reason: `agent/routing.py` changed. `agent/portfolio.py` did not -- `cow_target` is
still 16 from day 4, `geese_target` still 0 -- so any delta here is attributable to the
feed top-up alone, not a portfolio re-tuning.

Reuses `sim_phase4b_acceptance.py`'s harvested-units accounting (counts units actually
harvested, not shed deltas -- Phase 4 review finding R3) rather than reimplementing it.

    uv run python docs/research/sim_feed_topup_acceptance.py               # 20 vs starter
    uv run python docs/research/sim_feed_topup_acceptance.py --episodes 4  # quick
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kaggle_environments import make  # noqa: E402

from agent import telemetry  # noqa: E402
from sim_phase4b_acceptance import (  # noqa: E402
    ACT_TIMEOUT_SECONDS,
    LIVE_TOWN_CENTER_SELL_INTERVAL,
    _fertilizer_capture_rate,
    _harvested_units,
    summarise,
)


def run_batch(opponent: str, episodes: int) -> list[dict]:
    results = []
    for i in range(episodes):
        env = make("kaggriculture", configuration={
            "seed": i + 1, "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL,
        }, debug=False)
        env.run(["main.py", opponent])
        metrics = telemetry.collect_episode_metrics(env, 0, "v1-feed-topup", opponent)
        metrics.write_row()
        durations = metrics.turn_durations_seconds or [0.0]
        fert_got, fert_avail = _fertilizer_capture_rate(env, 0)
        final_farm = env.steps[-1][0].observation.farms[0]
        results.append(dict(
            seed=i + 1, money=metrics.final_money["player0"], opp=metrics.final_money["player1"],
            result=metrics.result, no_ops=metrics.silent_no_ops,
            plants=metrics.plants_lost_unwatered, animals=metrics.animals_lost_unfed,
            discards=metrics.shed_discard_events,
            p95_ms=metrics.turn_ms_percentile(95),
            worst_ms=max(durations) * 1000.0,
            egg=_harvested_units(env, 0, "EGG"), milk=_harvested_units(env, 0, "MILK"),
            melon=_harvested_units(env, 0, "MELON"), wool=_harvested_units(env, 0, "WOOL"),
            fert_got=fert_got, fert_avail=fert_avail,
            cows=sum(1 for row in final_farm["tiles"] for t in row
                     if isinstance(t, dict) and t.get("animal") == "COW"),
            geese=sum(1 for row in final_farm["tiles"] for t in row
                      if isinstance(t, dict) and t.get("animal") == "GOOSE"),
        ))
        print(f"  {opponent:<8} seed {i+1:>2}: ${results[-1]['money']:>9,.0f} "
              f"vs ${results[-1]['opp']:>8,.0f}  {results[-1]['result']:<5} "
              f"no_ops={results[-1]['no_ops']:>3} losses={results[-1]['plants']}p/"
              f"{results[-1]['animals']}a  cows={results[-1]['cows']} "
              f"p95={results[-1]['p95_ms']:.2f}ms")
    return results


def main() -> None:
    episodes = 20
    if "--episodes" in sys.argv:
        episodes = int(sys.argv[sys.argv.index("--episodes") + 1])
    print("=" * 96)
    print("Feed-topup acceptance (section 6.9) -- real submission path, env.run([\"main.py\", opponent])")
    print("CLAUDE.md rule 7 -- configuration: agent/portfolio.py UNCHANGED from Phase 4b (cow-centric,")
    print("cow_target 16 from day 4), agent/routing.py WITH `_wheat_topup_order` (section 6.9);")
    print(f"seeds 1..{episodes}; opponents starter and random; "
          f"townCenterSellInterval {LIVE_TOWN_CENTER_SELL_INTERVAL} (LIVE).")
    print("=" * 96)
    for opponent in ("starter", "random"):
        rows = run_batch(opponent, episodes)
        summarise(f"vs {opponent}", rows)
    print(f"\nrun_log.jsonl: {telemetry.RUN_LOG_PATH.resolve()}")


if __name__ == "__main__":
    main()
