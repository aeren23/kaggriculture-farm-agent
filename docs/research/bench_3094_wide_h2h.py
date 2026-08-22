"""Phase 2c of the submission workup (docs/plans/step3-adopt-public-agent.md): widen
the head-to-head validation from 4 seeds to a sample big enough to trust.

Every h2h number this project has recorded for the adopted agent came from exactly 4
seeds (7000-7003) -- and rule 7's whole point, re-proven twice already in this very
investigation (4 seeds said LOW was clean; it was not), is that a small sample is a
hypothesis. This runs the full reference ladder over a wider seed set, both seats, and
reports per-seed outcomes so a single unlucky pairing cannot hide inside an aggregate.

Also reports the ladder tiers this project has NOT routinely benchmarked against
(`ledger_lena`, `slotter_silas`) -- tiers 6-9 share a field plan and differ only in
their SELL layer, which is where `top10-strategy-decision-2026-08-20.md` section 2
measured head-to-head edge actually living.

    uv run python docs/research/bench_3094_wide_h2h.py
    uv run python docs/research/bench_3094_wide_h2h.py <agent_path>
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

from agent import telemetry  # noqa: E402

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REF = os.path.join(REPO_ROOT, "data", "external", "reference-agents")
DEFAULT_AGENT = os.path.join(REPO_ROOT, "agent_route", "main.py")

# The three routinely-used opponents plus the two meta-line tiers this project has not
# benchmarked against directly -- `ledger_lena` banks highest and `slotter_silas` sits
# mid-pack, and both lose head-to-head to `closer_cleo` despite that.
OPPONENTS = ("rancher_rita", "broker_bea", "closer_cleo", "ledger_lena", "slotter_silas")
SEEDS = (7000, 7001, 7002, 7003, 1, 2, 3, 5, 7, 11, 16, 19)


def main():
    agent_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_AGENT
    print(f"WIDE HEAD-TO-HEAD -- {os.path.basename(agent_path)}")
    print(f"{len(SEEDS)} seeds x both seats x {len(OPPONENTS)} opponents "
          f"= {len(SEEDS) * 2 * len(OPPONENTS)} games\n")

    grand_w = grand_l = grand_t = 0
    worst_health = []
    for opponent in OPPONENTS:
        wins = losses = ties = 0
        margins = []
        losing_seeds = []
        for seed in SEEDS:
            for seat in (0, 1):
                env = make("kaggriculture", configuration={
                    "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
                }, debug=False)
                pair = [agent_path, os.path.join(REF, f"{opponent}.py")]
                if seat == 1:
                    pair.reverse()
                env.run(pair)
                ours, theirs = env.state[seat].reward, env.state[1 - seat].reward
                m = telemetry.collect_episode_metrics(env, seat, "cand", opponent)
                worst_health.append((m.plants_lost_unwatered, m.animals_lost_unfed))
                margins.append(ours - theirs)
                if ours > theirs:
                    wins += 1
                elif ours < theirs:
                    losses += 1
                    losing_seeds.append((seed, seat))
                else:
                    ties += 1
        grand_w += wins
        grand_l += losses
        grand_t += ties
        n = wins + losses + ties
        line = (f"  vs {opponent:16s} {wins:2d}W-{losses:2d}L-{ties:2d}T  "
                f"win_rate={100 * wins / max(n, 1):5.1f}%  "
                f"mean_margin={statistics.mean(margins):+9,.0f}  "
                f"worst_margin={min(margins):+9,.0f}")
        if losing_seeds:
            line += f"  LOST: {losing_seeds}"
        print(line, flush=True)

    n = grand_w + grand_l + grand_t
    print(f"\n  TOTAL  {grand_w}W-{grand_l}L-{grand_t}T   win rate = {100 * grand_w / max(n, 1):.1f}%")
    plost_games = sum(1 for p, _ in worst_health if p > 0)
    alost_games = sum(1 for _, a in worst_health if a > 0)
    print(f"  health across all {n} games: {plost_games} with plant loss, "
          f"{alost_games} with animal loss")


if __name__ == "__main__":
    main()
