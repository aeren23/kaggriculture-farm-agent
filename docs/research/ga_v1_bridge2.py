#!/usr/bin/env python3
"""v1's dispatcher executing a GA schedule -- this time carrying its FINANCING too.

The first attempt (`ga_v1_bridge.py`) took the genome's crop/herd/land TARGETS and let
v1's own Layer B raise the money for them. It banked $6,096 against a predicted $147,000:
cash hit $12 on day 7 and $0 on day 8, the crew collapsed 10 -> 5, and the season ended
with four geese, two cows and zero standing crops.

The cause was mine. A compiled blueprint is not a list of targets -- the compiler derives
the whole market channel with them: 82 keyed steps carrying BUY_SEED, BUY_PRODUCT,
BUY_ANIMAL, BUY_LAND, HIRE and SELL. Taking the targets and leaving that behind is
taking half a jointly-derived spec, which `CLAUDE.md` rule 10 says is the same thing as
editing it. Rule 10 already had two demonstrations; that was the third.

So this splits the two systems along the seam that actually exists in the action payload:

    action = {"farmer": ..., "hands": ...,   <- v1's dispatcher (the part we want to test)
              "market": ...}                 <- the blueprint's financing (kept intact)

WHAT THIS MEASURES, and the pre-declared gate. v1's routing runs at 74.2% of its own
portfolio's ceiling, but that portfolio is wheat/melon/carrot with **no strawberry**. The
GA's is strawberry- and tomato-heavy, and `CLAUDE.md` records that strawberry allocations
have died before on exactly this: new plantings must be watered the same day, and the
crew is already ~96.4% utilised in the planting window. So the open question is whether
74.2% survives a portfolio that stresses the crew differently.

    >= 70%  -> the dispatcher generalises; a searched schedule plus a competent executor
               is worth building, and the executor investment is justified.
    <= 50%  -> the bottleneck is not the executor but this portfolio's executability.
               Do not spend weeks on the executor; the answer is elsewhere.

Stated before running so it cannot be adjusted afterwards.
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
from agent.telemetry import EpisodeMetrics                      # noqa: E402
from islandga.compiler import compile_spec                      # noqa: E402
from ga_v1_bridge import make_layer_a, schedule_from_genome     # noqa: E402
from ga_executor_gap import bound_for_allocation, genome_allocation, herd_of  # noqa: E402

PASS_ACT = {"farmer": ["PASS"], "hands": [], "market": []}
GATE_PASS, GATE_FAIL = 0.70, 0.50


def build_agent(genome):
    """v1's dispatcher for unit actions; the blueprint's own orders for the market."""
    blueprint = compile_spec(json.loads(json.dumps(genome)))
    # Keys arrive as strings from the compiler's JSON round-trip.
    market = {int(k): v for k, v in blueprint["market"].items()}
    decide = make_layer_a(genome)
    box = {"router": routing.RouterState(),
           "metrics": EpisodeMetrics(strategy_tag="ga_v1_bridge2",
                                     opponent="pass", player_index=0)}

    def agent(obs, config=None):
        parsed = state.parse_observation(obs)
        intent = decide(parsed)
        action, box["router"] = routing.route_turn(
            parsed, intent, box["metrics"], box["router"])
        step = int(obs.get("step") or 0)
        # The financing channel replaces v1's, wholesale. Not merged: the blueprint's
        # orders settle by list index and its sells fund the purchases behind them, so
        # interleaving v1's own orders would break the ordering the compiler derived.
        action = dict(action)
        action["market"] = [list(o) for o in market.get(step, [])]
        return action

    return agent


def run(genome, seeds=(5, 13, 61, 83)):
    from kaggle_environments import make

    banks, plantings, money_traces = [], Counter(), []
    for seed in seeds:
        env = make("kaggriculture", configuration={
            "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
            "runTimeout": 100000}, debug=False)
        env.reset(2)
        agent_fn = build_agent(genome)
        errors = 0
        while not env.done:
            obs = dict(env.state[0].observation)
            try:
                ours = agent_fn(obs, env.configuration)
            except Exception as exc:
                errors += 1
                if errors <= 2:
                    print(f"    seed {seed}: agent raised {exc!r}")
                ours = dict(PASS_ACT)
            env.step([ours, dict(PASS_ACT)])
        banks.append(env.state[0].reward or 0)
        money_traces.append([
            env.steps[min(d * 24, len(env.steps) - 1)][0]["observation"]["farms"][0]["money"]
            for d in range(30)])
        for step in env.steps:
            action = step[0].get("action") or {}
            for unit in [action.get("farmer")] + list(action.get("hands") or []):
                if isinstance(unit, list) and len(unit) > 1 and unit[0] == "PLANT":
                    plantings[unit[1]] += 1
        print(f"    seed {seed}: ${banks[-1]:,.0f}"
              f"{'  errors=' + str(errors) if errors else ''}", flush=True)
    return banks, plantings, money_traces


def main():
    state_path = os.path.join(GA_DIR, "results", "margin1_final_state.json")
    genome = json.load(open(state_path, encoding="utf-8"))["best_genome"]

    _rows, ceiling = bound_for_allocation(genome_allocation(genome), herd_of(genome))
    print(f"=== gate declared before the run ===")
    print(f"  this schedule's engine-exact ceiling: ${ceiling:,.0f}")
    print(f"  PASS  >= {100*GATE_PASS:.0f}%  = ${ceiling*GATE_PASS:,.0f}")
    print(f"  FAIL  <= {100*GATE_FAIL:.0f}%  = ${ceiling*GATE_FAIL:,.0f}")
    print(f"  for reference: v1 on its OWN portfolio 74.2%; the stock executor on THIS")
    print(f"  schedule 28.6% ($56,546); our shipped route $167,582\n")

    targets_on, herd_on, land_on = schedule_from_genome(genome)
    print("=== schedule being executed ===")
    for day in (0, 5, 10, 20):
        print(f"  day {day:>2d}: land {land_on(day)}q  herd {herd_on(day)}  "
              f"crops {targets_on(day)}")

    print("\n=== running (4 seeds vs pass) ===")
    banks, plantings, traces = run(genome)
    mean = statistics.mean(banks)
    efficiency = mean / ceiling if ceiling else 0.0

    print(f"\n  mean ${mean:,.0f}   min ${min(banks):,.0f}")
    print(f"  plantings/episode { {k: round(v/len(banks),1) for k,v in plantings.items()} }")
    print(f"\n  EFFICIENCY {100*efficiency:.1f}%  of this schedule's ${ceiling:,.0f} ceiling")

    worst = min(min(t) for t in traces)
    day0 = statistics.mean(t[0] for t in traces)
    print(f"  cash: day-0 mean ${day0:,.0f}, worst point across all seeds ${worst:,.0f}")
    if worst < 100:
        print("  *** cash still craters -- the financing channel is not sufficient on its")
        print("      own, which would mean v1's unit actions consume it differently than")
        print("      the compiler's own executor does ***")

    print()
    if efficiency >= GATE_PASS:
        print("  VERDICT: PASS. v1's dispatcher generalises to a strawberry/tomato")
        print("  portfolio. A searched schedule plus a competent executor is worth")
        print("  building, and the GA should be re-run with this executor in the loop.")
    elif efficiency <= GATE_FAIL:
        print("  VERDICT: FAIL. The bottleneck is this portfolio's executability, not the")
        print("  executor. Do not spend the remaining days building one.")
    else:
        print("  VERDICT: INCONCLUSIVE -- between the declared gates. Report the number,")
        print("  do not round it toward the answer that licenses more work.")


if __name__ == "__main__":
    main()
