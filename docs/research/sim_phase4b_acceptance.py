"""Phase 4b acceptance run: >=20 episodes vs `starter` and `random`, cow-centric portfolio.

**Research tooling**, but it drives the real submission path -- `env.run(["main.py", ...])`
-- so it measures what would actually be submitted, wiring and all, rather than calling
`route_turn` directly the way the design experiments did.

This supersedes `sim_phase4_acceptance.py`'s baseline for two reasons, both corrections
rather than new scope:

  1. **Section 1.6's portfolio changed** from geese-centric to cow-centric
     (`docs/research/simulation-results-cow-portfolio.md`) after the Phase 4 baseline was
     recorded. That baseline now describes a policy that no longer ships.
  2. **`townCenterSellInterval: 24`** is the live value (`agent-design.md` section 6.8);
     the original Phase 4 run left it unset and so measured the package default of 12.
     CLAUDE.md rule 7 -- state the configuration.

Also fixes a known measurement bug rather than re-running it: the original
`_sold_units` inferred a sale from the shed *delta* on turns carrying a `SELL` order, but
section 2.2's design does same-turn `HARVEST -> PLACE -> SELL`, so a same-turn delivery
cancels part of the delta and understates volume by roughly a quarter (Phase 4 review
finding R3). This version counts units actually **harvested** instead, which is what R3's
own correction used and what `docs/research/sim_town_interval_melon.py`'s
`melon_harvested` already established as the right measure -- confirmed there against a
season where zero units of any harvested product were left unsold at episode end, so
harvested == sold.

Checks Phase 4's Done Means, re-verified for the new portfolio: the >=$25,000 gate vs
`starter`, clean runs vs `random`, per-turn wall-clock against `actTimeout`, the health
gate (silent no-ops, plant/animal losses, shed discards), and egg/milk/melon/fertilizer
volumes for the section 1.9 rewrite.

    uv run python docs/research/sim_phase4b_acceptance.py               # 20 vs starter
    uv run python docs/research/sim_phase4b_acceptance.py --episodes 4  # quick
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402

from agent import constants, telemetry  # noqa: E402

ACT_TIMEOUT_SECONDS = 1.0
# agent-design.md section 6.8 -- the live value, not the package default of 12.
LIVE_TOWN_CENTER_SELL_INTERVAL = 24


def _harvested_units(env, player: int, item: str) -> int:
    """Units of `item` actually harvested (plant yield or animal product) across the
    episode. See the module docstring for why this replaces a shed-delta count.

    A harvested tile is either an animal structure (its `product`, e.g. GOOSE -> EGG)
    or a plant (the crop name is itself the sellable item, e.g. MELON -> MELON) --
    never both, so no explicit disambiguation is needed between the two lookups.
    """
    total = 0
    for turn in range(1, len(env.steps)):
        action = env.steps[turn][player]["action"]
        if not isinstance(action, dict):
            continue
        prev = env.steps[turn - 1][player].observation.farms[player]
        positions = [prev["farmer"], *prev["hands"]]
        for i, act in enumerate([action.get("farmer", ["PASS"]), *(action.get("hands") or [])]):
            if not (act and act[0] == "HARVEST" and i < len(positions)):
                continue
            x, y = positions[i][0], positions[i][1]
            tile = prev["tiles"][y][x] if isinstance(prev["tiles"][y][x], dict) else None
            if tile is None:
                continue
            product = constants.ANIMALS[tile["animal"]]["product"] if tile.get("animal") else tile.get("crop")
            if product == item:
                total += tile.get("yield_units", 0)
    return total


def _fertilizer_capture_rate(env, player: int) -> tuple[int, int]:
    """`(units collected, units the herd made available)` across the episode.

    Section 1.6a: `_daily_refresh_animals` sets `fertilizer_available = True` for every
    surviving animal every day, regardless of species, so the *supply* is one unit per
    animal per day. The honest question is what share of that supply we banked -- not
    "did a unit collect on this particular visit", which is not a defect signal at all: a
    unit acts once per turn, so one that is feeding an animal is doing the
    higher-priority job, not missing the fertilizer.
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
        env = make("kaggriculture", configuration={
            "seed": i + 1, "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL,
        }, debug=False)
        env.run(["main.py", opponent])
        metrics = telemetry.collect_episode_metrics(env, 0, "v1-phase4b-cow", opponent)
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
    print(f"  herd (final)   cows {sum(r['cows'] for r in rows)/n:.1f} | "
          f"geese {sum(r['geese'] for r in rows)/n:.1f}   (mean, per episode)")
    print(f"  units harvested  egg {sum(r['egg'] for r in rows)/n:.0f} | "
          f"milk {sum(r['milk'] for r in rows)/n:.0f} | "
          f"melon {sum(r['melon'] for r in rows)/n:.0f} | "
          f"fertilizer collected {got/n:.0f} | "
          f"wool {sum(r['wool'] for r in rows)/n:.0f}   (per episode)")


def main() -> None:
    episodes = 20
    if "--episodes" in sys.argv:
        episodes = int(sys.argv[sys.argv.index("--episodes") + 1])
    print("=" * 96)
    print("Phase 4b acceptance -- real submission path, env.run([\"main.py\", opponent])")
    print("CLAUDE.md rule 7 -- configuration: agent/portfolio.py as shipped (cow-centric,")
    print(f"section 1.6 corrected 2026-08-11), driving agent/routing.py; seeds 1..{episodes};")
    print(f"opponents starter and random; townCenterSellInterval {LIVE_TOWN_CENTER_SELL_INTERVAL} (LIVE).")
    print("=" * 96)
    for opponent in ("starter", "random"):
        rows = run_batch(opponent, episodes)
        summarise(f"vs {opponent}", rows)
    print(f"\nrun_log.jsonl: {telemetry.RUN_LOG_PATH.resolve()}")


if __name__ == "__main__":
    main()
