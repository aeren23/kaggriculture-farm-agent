"""Path C of `docs/analyzes/top10-strategy-decision-2026-08-20.md`: score candidates on
HEAD-TO-HEAD WIN RATE against the reference ladder, not on mirror-arm mean bank.

**Why this replaces the metric every prior GO/NO-GO in this project used.** The reference
ladder's tiers 6-9 share an identical field plan and differ only in their SELL layer.
Their standalone banks and their head-to-head records are *inverted*:

    ledger_lena    $164,540 (highest bank)   loses 1-5 to closer_cleo
    broker_bea     $164,265                  loses to all three (1-5, 0-6, 0-6)
    slotter_silas  $162,999                  loses 0-6 to closer_cleo
    closer_cleo    $148,546 (LOWEST bank)    beats all three (6-0, 6-0, 5-1)

A metric of "mean bank" ranks `ledger_lena` first and `closer_cleo` last. The ladder ranks
them in the opposite order. The competition's rating is Elo-like over wins, so **bank is a
proxy that this project has now measured to be actively misleading at the top.**

Reports, per opponent: wins / losses / ties over all seeds x both seats, plus mean margin.
Aggregate win rate is the headline number a candidate should be judged on.

Prerequisite (~150 KB): see `bench_reference_ladder.py`'s docstring for the dataset
download.

    uv run python docs/research/bench_h2h_winrate.py                      # default opponent set
    uv run python docs/research/bench_h2h_winrate.py rancher_rita,broker_bea 1,2,3,4
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

REF = "data/external/reference-agents"

# The routine pair adopted in `docs/plans/contested-market-benchmark.md` W-0, plus the two
# meta-line agents that bracket the head-to-head question (`closer_cleo` beats every other
# meta agent despite the lowest bank; `broker_bea` loses to every other despite nearly the
# highest).
DEFAULT_OPPONENTS = ("rancher_rita", "broker_bea", "closer_cleo")
DEFAULT_SEEDS = (7000, 7001, 7002, 7003)


def play(agent_path: str, opponent_slug: str, seed: int, seat: int) -> tuple[float, float]:
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    pair = [agent_path, f"{REF}/{opponent_slug}.py"]
    if seat == 1:
        pair.reverse()
    env.run(pair)
    return env.state[seat].reward, env.state[1 - seat].reward


def main() -> None:
    opponents = tuple(sys.argv[1].split(",")) if len(sys.argv) > 1 else DEFAULT_OPPONENTS
    seeds = tuple(int(s) for s in sys.argv[2].split(",")) if len(sys.argv) > 2 else DEFAULT_SEEDS
    agent_path = sys.argv[3] if len(sys.argv) > 3 else "main.py"

    print(f"HEAD-TO-HEAD WIN RATE -- {agent_path} vs the reference ladder")
    print(f"seeds={seeds}, both seats, engine 1.32.6, townCenterSellInterval=24\n")
    total_w = total_l = total_t = 0
    for opponent in opponents:
        wins = losses = ties = 0
        margins: list[float] = []
        for seed in seeds:
            for seat in (0, 1):
                ours, theirs = play(agent_path, opponent, seed, seat)
                margins.append(ours - theirs)
                if ours > theirs:
                    wins += 1
                elif ours < theirs:
                    losses += 1
                else:
                    ties += 1
        total_w += wins
        total_l += losses
        total_t += ties
        n = wins + losses + ties
        print(f"  vs {opponent:16s} {wins}W-{losses}L-{ties}T  "
              f"win_rate={100 * wins / max(n, 1):5.1f}%  mean_margin={statistics.mean(margins):+9,.0f}",
              flush=True)

    n = total_w + total_l + total_t
    print(f"\n  TOTAL  {total_w}W-{total_l}L-{total_t}T   "
          f"**win rate = {100 * total_w / max(n, 1):.1f}%**  <- judge candidates on THIS")


if __name__ == "__main__":
    main()
