"""Phase 4 acceptance run: >=20 episodes vs `starter` and `random`, written to run_log.jsonl.

**Research tooling**, but it drives the real submission path -- `env.run(["main.py", ...])`
-- so it measures what would actually be submitted, wiring and all, rather than calling
`route_turn` directly the way the design experiments did.

Checks Phase 4's Done Means: the >=$25,000 gate vs `starter`, clean runs vs `random`,
per-turn wall-clock against `actTimeout`, the health gate (silent no-ops, plant/animal
losses, shed discards), and fertilizer/egg/melon volumes for the section 1.9 rewrite.

    uv run python docs/research/sim_phase4_acceptance.py               # 20 vs starter
    uv run python docs/research/sim_phase4_acceptance.py --episodes 4  # quick
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402

from agent import telemetry  # noqa: E402

ACT_TIMEOUT_SECONDS = 1.0


def _sold_units(env, player: int, item: str) -> int:
    total = 0
    for turn in range(1, len(env.steps)):
        action = env.steps[turn][player]["action"]
        if not isinstance(action, dict):
            continue
        for order in action.get("market", []) or []:
            if order and order[0] == "SELL" and len(order) >= 3 and order[1] == item:
                before = env.steps[turn - 1][player].observation.private["shed"].get(item, 0)
                after = env.steps[turn][player].observation.private["shed"].get(item, 0)
                total += max(0, before - after)
    return total


def _fertilizer_capture_rate(env, player: int) -> tuple[int, int]:
    """`(units collected, units the herd made available)` across the episode.

    Section 1.6a: `_daily_refresh_animals` sets `fertilizer_available = True` for every
    surviving animal every day, so the *supply* is one unit per animal per day. The
    honest question is what share of that supply we banked -- not "did a unit collect on
    this particular visit", which an earlier version of this function measured and which
    is not a defect signal at all: a unit acts once per turn, so one that is feeding an
    animal is doing the higher-priority job, not missing the fertilizer.
    """
    collected = 0
    for turn in range(1, len(env.steps)):
        action = env.steps[turn][player]["action"]
        if not isinstance(action, dict):
            continue
        for act in [action.get("farmer", ["PASS"]), *action.get("hands", [])]:
            if act and act[0] == "COLLECT_FERTILIZER":
                collected += 1
    available = 0
    for turn in range(0, len(env.steps), 24):
        farm = env.steps[turn][player].observation.farms[player]
        available += sum(1 for row in farm["tiles"] for t in row
                         if isinstance(t, dict) and t.get("fertilizer_available"))
    return collected, available


def run_batch(opponent: str, episodes: int) -> list[dict]:
    results = []
    for i in range(episodes):
        env = make("kaggriculture", configuration={"seed": i + 1}, debug=False)
        env.run(["main.py", opponent])
        metrics = telemetry.collect_episode_metrics(env, 0, "v1-phase4", opponent)
        metrics.write_row()
        durations = metrics.turn_durations_seconds or [0.0]
        fert_got, fert_avail = _fertilizer_capture_rate(env, 0)
        results.append(dict(
            seed=i + 1, money=metrics.final_money["player0"], opp=metrics.final_money["player1"],
            result=metrics.result, no_ops=metrics.silent_no_ops,
            plants=metrics.plants_lost_unwatered, animals=metrics.animals_lost_unfed,
            discards=metrics.shed_discard_events,
            # Both keys are named `_ms` on purpose. `turn_ms_percentile` already returns
            # milliseconds; `turn_durations_seconds` does not. Conflating the two printed
            # a 934 ms p95 next to a 98 ms worst turn -- arithmetically impossible, which
            # is what surfaced it -- and the correction was applied to `summarise()` but
            # missed here, so the progress line went on reporting `p95=548.00ms` against a
            # 1,000 ms budget while the summary correctly said 0.55 ms (Phase 4 review
            # finding R5). Multiply exactly once, at the point the unit is established.
            p95_ms=metrics.turn_ms_percentile(95),
            worst_ms=max(durations) * 1000.0,
            egg=_sold_units(env, 0, "EGG"), melon=_sold_units(env, 0, "MELON"),
            fert=_sold_units(env, 0, "FERTILIZER"), wool=_sold_units(env, 0, "WOOL"),
            fert_got=fert_got, fert_avail=fert_avail,
        ))
        print(f"  {opponent:<8} seed {i+1:>2}: ${results[-1]['money']:>9,.0f} "
              f"vs ${results[-1]['opp']:>8,.0f}  {results[-1]['result']:<5} "
              f"no_ops={results[-1]['no_ops']:>3} losses={results[-1]['plants']}p/"
              f"{results[-1]['animals']}a  p95={results[-1]['p95_ms']:.2f}ms")
    return results


def summarise(label: str, rows: list[dict]) -> None:
    n = len(rows)
    mean = sum(r["money"] for r in rows) / n
    monies = sorted(r["money"] for r in rows)
    worst_p95 = max(r["p95_ms"] for r in rows)
    worst_turn = max(r["worst_ms"] for r in rows)
    print(f"\n### {label} -- {n} episodes")
    print(f"  final money    mean ${mean:,.0f}   min ${monies[0]:,.0f}   max ${monies[-1]:,.0f}")
    print(f"  >= $25,000     {sum(1 for m in monies if m >= 25_000)}/{n} episodes"
          f"   (gate: mean must clear it)")
    print(f"  record         {sum(1 for r in rows if r['result']=='win')}W-"
          f"{sum(1 for r in rows if r['result']=='loss')}L-"
          f"{sum(1 for r in rows if r['result']=='tie')}T")
    print(f"  health         silent_no_ops {sum(r['no_ops'] for r in rows)} total | "
          f"plants lost {sum(r['plants'] for r in rows)} | "
          f"animals lost {sum(r['animals'] for r in rows)} | "
          f"shed discards {sum(r['discards'] for r in rows)}")
    print(f"  wall-clock     worst p95 {worst_p95:.2f} ms | worst single turn "
          f"{worst_turn:.1f} ms | actTimeout {ACT_TIMEOUT_SECONDS*1000:.0f} ms"
          f"  -> {'OK' if worst_turn < ACT_TIMEOUT_SECONDS*1000 else 'VIOLATION'}")
    got = sum(r["fert_got"] for r in rows); avail = sum(r["fert_avail"] for r in rows)
    print(f"  fertilizer     collected {got/n:.0f} units/episode of ~{avail/n:.0f} made "
          f"available by the herd ({100*got/avail if avail else 0:.0f}% capture)")
    print(f"  units sold     egg {sum(r['egg'] for r in rows)/n:.0f} | "
          f"melon {sum(r['melon'] for r in rows)/n:.0f} | "
          f"fertilizer {sum(r['fert'] for r in rows)/n:.0f} | "
          f"wool {sum(r['wool'] for r in rows)/n:.0f}   (per episode)")


def main() -> None:
    episodes = 20
    if "--episodes" in sys.argv:
        episodes = int(sys.argv[sys.argv.index("--episodes") + 1])
    print("=" * 92)
    print("Phase 4 acceptance -- real submission path, env.run([\"main.py\", opponent])")
    print("CLAUDE.md rule 7 -- configuration: agent/portfolio.py as shipped in Phase 4,")
    print(f"driving agent/routing.py; seeds 1..{episodes}; opponents starter and random.")
    print("=" * 92)
    for opponent in ("starter", "random"):
        rows = run_batch(opponent, episodes)
        summarise(f"vs {opponent}", rows)
    print(f"\nrun_log.jsonl: {telemetry.RUN_LOG_PATH.resolve()}")


if __name__ == "__main__":
    main()
