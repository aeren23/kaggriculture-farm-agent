"""W-1 (docs/plans/step3-adopt-public-agent.md): trace the decoded 3094-agent's
`plants_lost_unwatered = 1` violation to its exact turn, tile, and cause.

Measured constant across all 4 tested seeds -- rule 6's "impossibly clean" signal in its
informative direction: one specific, repeatable trigger, not scattered bad luck.
Hypothesis to verify, not assume: the step-168 (day 7) mixture-of-experts switch
(`_e279_selected_expert` in the decoded agent) changes which recorded trace is played
underneath a plant that is mid-watering-cycle, and the new trace does not "know" about a
tile the old trace was tending.

Method: step the engine turn-by-turn (not `env.run`, so we can inspect farm state after
every single turn), diff consecutive board snapshots for any tile that flips from PLANT to
WEED, and print the tile's own `consecutive_unwatered` history plus the agent's issued
action for every unit in the turns immediately before the flip.

    uv run python docs/research/trace_3094_plost.py 1 2 3 7000
"""
from __future__ import annotations

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"

DECODED_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                            "scratch", "ext", "decoded", "main_3094.py")


def fresh_agent_module():
    """Re-execs the decoded file into a brand-new module object, matching how
    `kaggle_environments` re-execs a local file path for every independent episode
    (`main.py`'s own docstring documents this exact mechanism) -- so this trace cannot
    leak module-level state (`_WEED_STATE`, `_E279_STATE`, etc.) across seeds in a way
    that would not occur in a real submission."""
    spec = importlib.util.spec_from_file_location(f"main_3094_{id(object())}", DECODED_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def snapshot(farm):
    return {
        (x, y): dict(tile) if isinstance(tile, dict) else tile
        for y, row in enumerate(farm["tiles"]) for x, tile in enumerate(row)
    }


def trace(seed: int) -> None:
    print(f"\n{'='*70}\nSEED {seed}\n{'='*70}")
    main_3094 = fresh_agent_module()
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
    }, debug=False)
    env.reset(2)

    history: list[dict] = []   # per-turn: {"step", "action", "prev_board", "board", "farmer_pos", "hands_pos"}
    prev_board = None
    step = 0
    while not env.done:
        obs0 = env.state[0].observation
        farm0 = obs0.farms[0]
        # The decoded file's REAL entry point is `agent = kaggriculture_e283_agent`
        # (its last top-level statement), a 1-arg wrapper -- `kaggle_environments`
        # truncates args to the callable's own co_argcount, which is how `env.run()`
        # calls it successfully; called directly here it must be given exactly 1 arg.
        action0 = main_3094.agent(dict(obs0))
        # opponent: pass, so this player's plant losses are attributable to its own play only
        action1 = {"farmer": ["PASS"], "hands": [], "market": []}
        board = snapshot(farm0)
        positions = [tuple(farm0["farmer"])] + [tuple(h) for h in farm0.get("hands", [])]
        history.append({
            "step": step, "day": obs0.day, "hour": obs0.hour,
            "action": action0, "board": board, "positions": positions,
        })
        if prev_board is not None:
            for pos, kind in board.items():
                was = prev_board.get(pos)
                if isinstance(was, dict) and was.get("kind") == "PLANT" and \
                   isinstance(kind, dict) and kind.get("kind") == "WEED":
                    print(f"\n  *** WEED at {pos}, step={step} (day {obs0.day} hour {obs0.hour}) ***")
                    print(f"      tile before death: crop={was.get('crop')} "
                          f"consecutive_unwatered={was.get('consecutive_unwatered')} "
                          f"planted_day={was.get('planted_day')}")
                    # Print the last 6 turns' worth of context for this tile.
                    for h in history[-7:]:
                        tile_then = h["board"].get(pos)
                        cu = tile_then.get("consecutive_unwatered") if isinstance(tile_then, dict) else None
                        units_here = [i for i, p in enumerate(h["positions"]) if p == pos]
                        acts = [h["action"]["farmer"] if i == 0 else h["action"]["hands"][i - 1]
                                for i in range(len(h["positions"]))]
                        acts_here = [acts[i] for i in units_here]
                        print(f"      step={h['step']:>3} day={h['day']:>2} hour={h['hour']:>2} "
                              f"tile_cu={cu}  units_on_tile={units_here} actions_there={acts_here}")
        prev_board = board
        env.step([action0, action1])
        step += 1

    print(f"\n  final=${env.state[0].reward:,.0f}")


if __name__ == "__main__":
    seeds = [int(s) for s in sys.argv[1:]] or [1, 2, 3, 7000]
    for s in seeds:
        trace(s)
