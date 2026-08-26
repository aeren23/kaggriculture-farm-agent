#!/usr/bin/env python3
"""Profile the LOCAL benchmark opponents the way live replays profile the real field.

Purpose: the live post-mortem of submission 55784274 found our win rate against
melon-heavy opponents fell 62.0% -> 41.0%, while the local bench said the same build
beat every opponent it was tested against. Before trusting either number, the two
opponent POPULATIONS have to be compared on the same axis. If the local ladder contains
no opponent resembling the 72% of the live field that plants melon >= 19, then the local
bench was structurally unable to see this failure -- which is a benchmark-validity
problem (CLAUDE.md rule 6), not a surprise.
"""
import os
import sys
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "docs", "research"))

from kaggle_environments import make  # noqa: E402
from bench_strategy_1327 import SHIPPED, OPPONENT_PATHS  # noqa: E402

CROPS = ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY")
SEEDS = (7000, 7001, 7002)


def profile(agent_path, opponent_path, seed):
    """Return per-seat (plantings by crop, peak tiles by crop, final bank)."""
    env = make("kaggriculture", configuration={"seed": seed}, debug=False)
    env.run([agent_path, opponent_path])
    steps = env.steps
    out = []
    for seat in (0, 1):
        planted = Counter()
        peak = Counter()
        for step in steps:
            action = step[seat].get("action") or {}
            units = [action.get("farmer") or []] + list(action.get("hands") or [])
            for unit in units:
                if isinstance(unit, list) and len(unit) > 1 and unit[0] == "PLANT":
                    if unit[1] in CROPS:
                        planted[unit[1]] += 1
            farm = step[0]["observation"]["farms"][seat]
            live = Counter()
            for row in farm["tiles"]:
                for tile in row:
                    if isinstance(tile, dict) and tile.get("kind") == "PLANT":
                        crop = tile.get("crop") or tile.get("plant")
                        if crop:
                            live[str(crop)] += 1
            for crop, n in live.items():
                peak[crop] = max(peak[crop], n)
        bank = steps[-1][seat].get("reward")
        out.append((planted, peak, bank))
    return out


def main():
    # SHIPPED already carries the upgraded route tables (applied 2026-08-26),
    # so it is the same build submission 55784274 ran.
    ours = SHIPPED
    print(f"{'opponent':16s} {'seed':>6s} | {'their melon planted':>20s} {'peak':>6s} "
          f"{'straw planted':>14s} {'their bank':>11s}")
    totals = {}
    for name, path in OPPONENT_PATHS.items():
        mel, stw, banks = [], [], []
        for seed in SEEDS:
            rows = profile(ours, path, seed)
            _, _, _ = rows[0]
            p, k, b = rows[1]
            mel.append(p.get("MELON", 0))
            stw.append(p.get("STRAWBERRY", 0))
            banks.append(b or 0)
            print(f"{name:16s} {seed:>6d} | {p.get('MELON',0):>20d} {k.get('MELON',0):>6d} "
                  f"{p.get('STRAWBERRY',0):>14d} {b or 0:>11,.0f}")
        totals[name] = (sum(mel) / len(mel), sum(stw) / len(stw), sum(banks) / len(banks))
    print("\n=== MEANS ===")
    print(f"{'opponent':16s} {'melon planted':>14s} {'straw planted':>14s} {'bank':>11s}  bucket")
    for name, (m, s, b) in totals.items():
        bucket = "<=12 (light)" if m <= 12 else "13-18" if m < 19 else ">=19 (HEAVY)"
        print(f"{name:16s} {m:>14.1f} {s:>14.1f} {b:>11,.0f}  {bucket}")
    print("\nLive field for comparison: melon planted 17.4 mean; 39/54 opponents (72%) "
          "plant >= 19; 12/54 (22%) plant <= 12.")


if __name__ == "__main__":
    main()
