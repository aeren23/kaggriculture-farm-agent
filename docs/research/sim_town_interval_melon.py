"""Re-validate the section 1.7 melon decisions under the LIVE `townCenterSellInterval: 24`.

**Research tooling, not production code.** Nothing in `agent/` imports it; pytest does
not collect it (`sim_*.py` does not match `test_*.py`).

Why this exists: every prior simulation in this project -- the 256-episode pacing x melon
factorial, the second-cycle experiment that produced section 1.7, and the $40,065 v1
acceptance runs -- called `make("kaggriculture", ...)` without setting
`townCenterSellInterval`, so they all ran at the pip package's default of **12**. The
live competition runs it at **24** (confirmed identical across all three downloaded live
episodes). Melon is the only product whose *sole* market sink is the town centre, so its
season-long absorption is exactly halved live: 140 units -> 70.

Design, following this project's established validity controls:

  * **Drives the real shipped Layer A and Layer B.** The base intent is
    `agent.portfolio.decide` as shipped; only the MELON entry of `crop_targets` is
    overridden per candidate. Everything else -- wheat, carrot, geese, sheep, land,
    hires, sell floors -- is byte-identical across candidates, so any difference is
    attributable to the melon policy alone.
  * **The interval is a measured factor, not an assumption.** Every cell runs at both
    12 (what all prior work used) and 24 (live). The 12 arm doubles as a reproduction
    control: it should recover section 1.7's original ranking, and if it does not, the
    harness is wrong rather than the finding.
  * **Both opponents.** `pass` and mirror self-play, because melon headroom is *shared*
    -- a passive opponent consumes none of it and a mirror consumes half, and section
    1.7's original trap (the headroom pre-check) was invisible without self-play.
  * **Same seeds** (1-8) across every cell, and a health gate on every episode.

Run:
    uv run python docs/research/sim_town_interval_melon.py            # both grids
    uv run python docs/research/sim_town_interval_melon.py --quick    # 3 seeds
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402

from agent import portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import DayIntent, RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
SEASON_DAYS = 30
PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

# Melon is a one-time crop with first_yield_day 10, so the first cycle clears its tiles
# in a single harvest around day 11. Anything planted from here is second-cycle. Derived
# from the crop table, not a transient tile count -- the exact bug that silently made the
# original melon dimension vacuous (see sim_phase4_portfolio.py's recorded harness bug).
SECOND_CYCLE_FROM_DAY = 11


# --------------------------------------------------------------------------
# Melon candidates. Each returns the MELON tile target for a given day, taking
# the shipped posture-table target as its baseline so posture still applies.
# --------------------------------------------------------------------------

def m_always(day: int, shipped_target: int) -> int:
    """SHIPPED behaviour: the standing target never drops, so Layer B replants
    whenever the first cycle frees its tiles (section 1.7's resolved decision)."""
    return shipped_target


def m_never(day: int, shipped_target: int) -> int:
    return 0 if day >= SECOND_CYCLE_FROM_DAY else shipped_target


def m_half(day: int, shipped_target: int) -> int:
    return shipped_target // 2 if day >= SECOND_CYCLE_FROM_DAY else shipped_target


def sized(first_cycle_tiles: int):
    """First-cycle sizing variant: cap the target at `first_cycle_tiles`, always replant."""
    def policy(day: int, shipped_target: int) -> int:
        return min(shipped_target, first_cycle_tiles)
    policy.__name__ = f"size{first_cycle_tiles}"
    return policy


def make_decide(melon_policy):
    """Wrap the shipped `portfolio.decide`, overriding only the MELON crop target."""
    def decide(parsed) -> DayIntent:
        intent = portfolio.decide(parsed)
        targets = dict(intent.crop_targets)
        if "MELON" in targets:
            new = melon_policy(parsed.day, targets["MELON"])
            if new > 0:
                targets["MELON"] = new
            else:
                targets.pop("MELON")
        return DayIntent(
            hire_hands=intent.hire_hands, land_target=intent.land_target,
            geese_target=intent.geese_target, sheep_target=intent.sheep_target,
            crop_targets=targets, sell_floor=intent.sell_floor,
        )
    return decide


def melon_harvested(env, player: int) -> int:
    """Units of melon actually harvested. Used instead of a shed-delta count because
    same-turn HARVEST -> PLACE -> SELL makes shed deltas understate sales by ~25%
    (finding R3, Phase 4 review). The endgame liquidation empties the shed, so harvested
    is the right measure of units delivered to market."""
    total = 0
    steps = env.steps
    for turn in range(1, len(steps)):
        act = steps[turn][player]["action"]
        if not isinstance(act, dict):
            continue
        prev = steps[turn - 1][player].observation.farms[player]
        positions = [prev["farmer"], *prev["hands"]]
        for i, a in enumerate([act.get("farmer", ["PASS"]), *(act.get("hands") or [])]):
            if a and a[0] == "HARVEST" and i < len(positions):
                x, y = positions[i][0], positions[i][1]
                t = prev["tiles"][y][x]
                if isinstance(t, dict) and t.get("crop") == "MELON":
                    total += t.get("yield_units", 0)
    return total


def run(seed: int, opponent: str, decide, center_interval: int) -> dict:
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * 24,
        "seed": seed,
        "townCenterSellInterval": center_interval,
    }, debug=False)
    env.reset(2)
    rs0, rs1 = RouterState(), RouterState()
    m0 = EpisodeMetrics(strategy_tag="melon-interval", opponent=opponent, player_index=0)
    m1 = EpisodeMetrics(strategy_tag="melon-interval", opponent="mirror", player_index=1)

    while not env.done:
        p0 = state.parse_observation(env.state[0].observation)
        a0, rs0 = routing.route_turn(p0, decide(p0), m0, rs0)
        if opponent == "mirror":
            p1 = state.parse_observation(env.state[1].observation)
            a1, rs1 = routing.route_turn(p1, decide(p1), m1, rs1)
        else:
            a1 = PASS_ACTION
        env.step([a0, a1])

    collected = telemetry.collect_episode_metrics(env, 0, "melon-interval", opponent)
    final_market = env.steps[-1][0].observation.market
    return dict(
        money=env.state[0].reward,
        melon=melon_harvested(env, 0),
        melon_price_end=final_market["prices"]["MELON"],
        melon_glut_end=final_market["inventory"]["MELON"] - 10000,
        animals=collected.animals_lost_unfed,
        plants=collected.plants_lost_unwatered,
        postcond=collected.postcondition_failures,
        discards=collected.shed_discard_events,
    )


def grid(title, candidates, intervals, seeds, opponents=("pass", "mirror")):
    print("\n" + "=" * 104)
    print(title)
    print("=" * 104)
    for opponent in opponents:
        for interval in intervals:
            tag = "LIVE" if interval == 24 else "prior-work default"
            print(f"\n### opponent={opponent}   townCenterSellInterval={interval} ({tag})   seeds={seeds}")
            print(f"{'melon policy':<22}{'money':>10}{'sd':>8}{'melon units':>13}"
                  f"{'end price':>11}{'end glut':>10}{'animals':>9}{'plants':>8}{'health':>9}")
            best = None
            for label, policy in candidates:
                rows = [run(s, opponent, make_decide(policy), interval) for s in seeds]
                n = len(rows)
                monies = [r["money"] for r in rows]
                mean = sum(monies) / n
                sd = (sum((m - mean) ** 2 for m in monies) / (n - 1)) ** 0.5 if n > 1 else 0.0
                health = "clean" if all(r["postcond"] == 0 and r["discards"] == 0 for r in rows) else "DIRTY"
                print(f"{label:<22}{mean:>10,.0f}{sd:>8,.0f}"
                      f"{sum(r['melon'] for r in rows)/n:>13.1f}"
                      f"{sum(r['melon_price_end'] for r in rows)/n:>11.0f}"
                      f"{sum(r['melon_glut_end'] for r in rows)/n:>10.0f}"
                      f"{sum(r['animals'] for r in rows)/n:>9.2f}"
                      f"{sum(r['plants'] for r in rows)/n:>8.2f}{health:>9}")
                if best is None or mean > best[1]:
                    best = (label, mean)
            print(f"  -> winner: {best[0]} (${best[1]:,.0f})")


def main() -> None:
    quick = "--quick" in sys.argv
    seeds = SEEDS[:3] if quick else SEEDS
    intervals = (12, 24)

    print("=" * 104)
    print("Melon decisions re-validated under the live townCenterSellInterval")
    print("CLAUDE.md rule 7 -- configuration: agent/portfolio.py as shipped (Phase 4) as the")
    print("base Layer A, driving agent/routing.py; only crop_targets['MELON'] varies per")
    print(f"candidate; seeds {seeds}; opponents pass and mirror; townCenterSellInterval in {intervals}.")
    print("The interval-12 arms are a reproduction control for section 1.7's original finding.")
    print("=" * 104)

    grid("GRID 1 -- second-cycle policy (section 1.7's resolved 'always replant')",
         [("always (SHIPPED)", m_always), ("never", m_never), ("half-size", m_half)],
         intervals, seeds)

    grid("GRID 2 -- first-cycle sizing (section 1.7's resolved ~15 tiles), always-replant",
         [("15 tiles (SHIPPED)", sized(15)), ("10 tiles", sized(10)), ("6 tiles", sized(6))],
         intervals, seeds)


if __name__ == "__main__":
    main()
