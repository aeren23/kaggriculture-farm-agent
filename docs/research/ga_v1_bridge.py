#!/usr/bin/env python3
"""Execute a searched GA schedule with v1's routing layer instead of the stock one.

WHY. Measured 2026-08-27, all against `pass`, with each schedule's own engine-exact
bound:

    executor                          efficiency      bank     schedule ceiling
    adopted route (agent_route)          86.9%    $167,582        $192,785
    v1 routing layer (agent/)            74.2%    $ 65,597        $ 88,442
    islandga reference executor          28.6%    $ 56,546        $197,884

The three banks are NOT ranked by executor quality. v1's routing is decent (74.2%); it
banks little because the portfolio it chooses for itself has a ceiling of only $88,442 --
it grows wheat, melon and carrot, and **zero strawberry**, which is the single largest
line in the bound ($95,542). The GA's schedule has nearly twice that ceiling and is
executed at 28.6%.

So the two halves are mismatched in opposite directions, and this bridges them: the GA's
schedule, executed by v1's router.

WHAT IS AND IS NOT TOUCHED. `agent/routing.py` is not modified. The seam is `DayIntent`,
the dataclass Layer A (`portfolio.decide`) produces and Layer B (`routing.route_turn`)
consumes. This module supplies a Layer A that reads a GA blueprint instead of
`portfolio.py`'s hard-coded targets -- which is also why it is rule-10-safe: the
blueprint is a jointly-derived spec, and nothing here edits individual terms of it.

PREDICTION, recorded before the run so it cannot be adjusted afterwards: the GA schedule
has a ceiling of $197,884; at v1's 74.2% efficiency that is about **$147,000**. Below our
shipped $167,582, so this alone is not a submission -- it is the measurement that says
whether searching WITH a competent executor in the loop is worth doing.
"""
from __future__ import annotations

import json
import os
import statistics
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
GA_DIR = os.path.join(REPO, "scratch", "ext", "kaggliculture-island-ga")
for _p in (HERE, REPO, GA_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from agent import constants, routing, state                     # noqa: E402
from agent.routing import DayIntent                             # noqa: E402
from agent.telemetry import EpisodeMetrics                      # noqa: E402

QUADRANT_ORDER = ("NW", "NE", "SW", "SE")


def schedule_from_genome(genome):
    """-> (per-day crop tile targets, herd targets, land schedule) from a GA genome.

    The genome states, per quadrant, how many tiles of each crop it wants, plus the day
    each quadrant is unlocked. v1's `DayIntent` wants a flat crop -> tile-count mapping
    for *today*, so a crop's target only counts the quadrants unlocked by now.
    """
    windows = {"NW": 0, "NE": genome.get("ne"), "SW": genome.get("sw"),
               "SE": genome.get("se")}
    prog = genome.get("prog") or {}

    def targets_on(day):
        wanted = Counter()
        for quadrant, table in prog.items():
            unlock = windows.get(quadrant)
            if unlock is None or day < int(unlock):
                continue
            for crop, tiles in (table or {}).items():
                if crop in constants.CROPS:
                    wanted[crop] += int(tiles)
        # Wheat first: it is feed, and a herd outrunning its feed is the failure v1's
        # own gate exists to prevent. Order is only a tie-break for routing, but the
        # tie-break matters on the days the crew is saturated.
        ordered = {}
        for crop in ("WHEAT",) + tuple(c for c in wanted if c != "WHEAT"):
            if wanted.get(crop):
                ordered[crop] = wanted[crop]
        return ordered

    # Herd entries are cumulative waves, and the genome does NOT list them in day
    # order -- e.g. [[2,'GOOSE',4],[0,'COW',5],...]. Accumulating in list order and
    # keying by day makes the day-5 snapshot read {GOOSE:4}, silently dropping the cows
    # bought on day 0. Sort by day first.
    herd_by_day = {}
    running = Counter()
    entries = sorted((e for e in (genome.get("herd") or [])
                      if isinstance(e, list) and len(e) >= 3),
                     key=lambda e: int(e[0]))
    for start, species, count in ((int(e[0]), str(e[1]), int(e[2])) for e in entries):
        running[species] += count
        herd_by_day[start] = dict(running)

    def herd_on(day):
        best = {}
        for start in sorted(herd_by_day):
            if start <= day:
                best = herd_by_day[start]
        return best

    def land_on(day):
        return sum(1 for q in QUADRANT_ORDER
                   if windows.get(q) is not None and day >= int(windows[q]))

    return targets_on, herd_on, land_on


def make_layer_a(genome):
    """A drop-in replacement for `portfolio.decide`, driven by the genome."""
    targets_on, herd_on, land_on = schedule_from_genome(genome)

    def decide(parsed):
        day = parsed.day
        crop_targets = {
            crop: n for crop, n in targets_on(day).items()
            if not routing.planting_cutoff_passed(crop, day)
        }
        herd = herd_on(day)
        return DayIntent(
            hire_hands=int(genome.get("plateau", 10)),
            land_target=max(1, land_on(day)),
            geese_target=int(herd.get("GOOSE", 0)),
            cow_target=int(herd.get("COW", 0)),
            sheep_target=int(herd.get("SHEEP", 0)),
            crop_targets=crop_targets,
            # v1's own floors: the genome's sell policy is expressed for the stock
            # executor's market channel, which v1 does not use.
            sell_floor=dict(constants.SELL_PRICE_FLOORS),
        )

    return decide


def build_agent(genome):
    """A one-argument agent callable: v1's router executing the genome's schedule."""
    decide = make_layer_a(genome)
    box = {"router": routing.RouterState(),
           "metrics": EpisodeMetrics(strategy_tag="ga_v1_bridge",
                                     opponent="pass", player_index=0)}

    def agent(obs, config=None):
        parsed = state.parse_observation(obs)
        intent = decide(parsed)
        action, box["router"] = routing.route_turn(
            parsed, intent, box["metrics"], box["router"])
        return action

    return agent


def main():
    from kaggle_environments import make

    state_path = os.path.join(GA_DIR, "results", "margin1_final_state.json")
    genome = json.load(open(state_path, encoding="utf-8"))["best_genome"]
    targets_on, herd_on, land_on = schedule_from_genome(genome)
    print("=== the schedule v1 will be asked to execute ===")
    for day in (0, 5, 10, 15, 20):
        print(f"  day {day:>2d}: land {land_on(day)}q  herd {herd_on(day)}  "
              f"crops {targets_on(day)}")

    print("\n=== running (4 seeds vs pass) ===")
    fn = build_agent(genome)
    banks, plantings = [], Counter()
    for seed in (5, 13, 61, 83):
        env = make("kaggriculture", configuration={
            "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
            "runTimeout": 100000}, debug=False)
        env.reset(2)
        agent_fn = build_agent(genome)
        while not env.done:
            obs = dict(env.state[0].observation)
            for key, value in env.state[0].observation.items():
                obs.setdefault(key, value)
            try:
                ours = agent_fn(obs, env.configuration)
            except Exception as exc:                    # surfaced, never swallowed
                print(f"    seed {seed}: agent raised {exc!r}")
                ours = {"farmer": ["PASS"], "hands": [], "market": []}
            env.step([ours, {"farmer": ["PASS"], "hands": [], "market": []}])
        banks.append(env.state[0].reward or 0)
        for step in env.steps:
            action = step[0].get("action") or {}
            for unit in [action.get("farmer")] + list(action.get("hands") or []):
                if isinstance(unit, list) and len(unit) > 1 and unit[0] == "PLANT":
                    plantings[unit[1]] += 1
        print(f"    seed {seed}: ${banks[-1]:,.0f}")

    print(f"\n  mean ${statistics.mean(banks):,.0f}   min ${min(banks):,.0f}")
    print(f"  plantings/episode { {k: round(v/len(banks), 1) for k, v in plantings.items()} }")
    print(f"\n  PREDICTED (ceiling $197,884 x v1's 74.2%): ~$147,000")
    print(f"  reference executor on this same schedule:    $ 56,546")
    print(f"  our shipped route:                           $167,582")


if __name__ == "__main__":
    main()
