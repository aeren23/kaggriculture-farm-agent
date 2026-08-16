"""Does increasing ANIMAL_FETCHERS improve crew throughput and overall money?

**Research tooling, not production code.**

Why this exists: Priority 1 of strategic_gap_analysis.md. The farmer (unit 0) is the only
unit allowed to fetch purchased animals from the shed. This was a conservative safety belt
added in Phase 4. We suspect this bottlenecks animal placement and causes afternoon idle
time. This script sweeps ANIMAL_FETCHERS over 1 (control), 2, and 3.

Run:
    uv run python docs/research/sim_animal_fetchers.py --validate
    uv run python docs/research/sim_animal_fetchers.py
"""

from __future__ import annotations

import copy
import os
import statistics
import sys
from dataclasses import dataclass, field
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402

from agent import constants, telemetry  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
SEASON_DAYS = 30
TPD = constants.TURNS_PER_DAY
EPISODE_STEPS = SEASON_DAYS * TPD


@dataclass
class TrialResult:
    seed: int
    candidate: str
    opponent: str
    money: float
    guard_trips: int
    act_timeout_violations: int
    animal_losses: int
    plant_losses: int
    shed_discards: int
    peak_herd: int
    placement_backlog_turns: int

    @property
    def is_clean(self) -> bool:
        return (self.act_timeout_violations == 0 and
                self.animal_losses == 0 and
                self.plant_losses == 0 and
                self.shed_discards == 0)


def run_trial(seed: int, candidate: str, fetchers: int, opponent: str, validate: bool) -> TrialResult:
    # Set the candidate parameter
    original_fetchers = constants.ANIMAL_FETCHERS
    constants.ANIMAL_FETCHERS = fetchers

    try:
        env = make("kaggriculture", configuration={
            "episodeSteps": EPISODE_STEPS,
            "seed": seed,
            "townCenterSellInterval": 24,
        }, debug=False)

        # 0 is our agent ("main.py"), 1 is opponent
        agent_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "main.py")
        if opponent == "mirror":
            agents = [agent_path, agent_path]
        else:
            agents = [agent_path, "pass"]

        env.run(agents)
    finally:
        constants.ANIMAL_FETCHERS = original_fetchers

    state_0 = env.steps[-1][0]
    metrics = telemetry.collect_episode_metrics(env, 0, candidate, opponent)
    
    # Calculate peak herd
    peak_herd = 0
    placement_backlog_turns = 0
    
    for step in env.steps:
        obs = step[0].observation
        if "players" not in obs:
            continue
        p = obs["players"][0]
        herd = sum(t.get("animal", 0) > 0 for r in obs["tiles"] for t in r if isinstance(t, dict))
        peak_herd = max(peak_herd, herd)
        
        # Count turns with unplaced animal in shed AND empty structure available
        shed = p.get("private", {}).get("shed", {})
        has_unplaced = any(shed.get(a, 0) > 0 for a in ("GOOSE", "SHEEP", "COW"))
        
        if has_unplaced:
            # Check for empty structure
            has_empty = any(t.get("kind", "").startswith("BUILD_") and not t.get("animal") 
                            for r in obs["tiles"] for t in r if isinstance(t, dict))
            if has_empty:
                placement_backlog_turns += 1

    return TrialResult(
        seed=seed,
        candidate=candidate,
        opponent=opponent,
        money=state_0.reward,
        guard_trips=metrics.guard_trips,
        act_timeout_violations=metrics.act_timeout_violations,
        animal_losses=metrics.postcondition_failures.get("animal_loss", 0),
        plant_losses=metrics.postcondition_failures.get("plant_loss", 0),
        shed_discards=metrics.postcondition_failures.get("shed_discard", 0),
        peak_herd=peak_herd,
        placement_backlog_turns=placement_backlog_turns,
    )


def summarize(results: list[TrialResult]) -> None:
    by_candidate_opponent: dict[tuple[str, str], list[TrialResult]] = {}
    for r in results:
        by_candidate_opponent.setdefault((r.candidate, r.opponent), []).append(r)

    print("\n" + "="*80)
    print(f"ANIMAL FETCHERS EXPERIMENT ({len(results)} episodes)")
    print("="*80)

    for (cand, opp), trials in by_candidate_opponent.items():
        moneys = [t.money for t in trials]
        backlogs = [t.placement_backlog_turns for t in trials]
        herds = [t.peak_herd for t in trials]
        
        dirty = [t.seed for t in trials if not t.is_clean]
        
        print(f"\n{cand} vs {opp}:")
        print(f"  Money:   ${statistics.mean(moneys):,.0f} (sd ${statistics.stdev(moneys):,.0f})")
        print(f"  Backlog: {statistics.mean(backlogs):.1f} turns ({statistics.mean(backlogs)/EPISODE_STEPS*100:.1f}%)")
        print(f"  Herd:    {statistics.mean(herds):.2f} peak")
        if dirty:
            print(f"  WARNING: {len(dirty)} dirty seeds: {dirty}")
            for t in [t for t in trials if not t.is_clean]:
                print(f"    Seed {t.seed}: {t.animal_losses} AL, {t.plant_losses} PL, {t.shed_discards} SD, {t.act_timeout_violations} TO")
        else:
            print("  Health:  ALL CLEAN (0 AL, 0 PL, 0 SD, 0 TO)")


def main() -> None:
    validate = "--validate" in sys.argv
    seeds = (1, 2) if validate else SEEDS
    
    candidates = {
        "Control (1)": 1,
        "A (2)": 2,
        "B (3)": 3,
    }
    opponents = ("pass", "mirror")
    
    results = []
    total = len(seeds) * len(candidates) * len(opponents)
    done = 0
    
    print(f"Running {total} episodes...")
    for opp in opponents:
        for cand_name, fetchers in candidates.items():
            for seed in seeds:
                res = run_trial(seed, cand_name, fetchers, opp, validate)
                results.append(res)
                done += 1
                print(f"  [{done}/{total}] {cand_name} vs {opp} seed {seed}: ${res.money:,.0f} (Herd {res.peak_herd}, Backlog {res.placement_backlog_turns})")
                sys.stdout.flush()
                
    summarize(results)


if __name__ == "__main__":
    main()
