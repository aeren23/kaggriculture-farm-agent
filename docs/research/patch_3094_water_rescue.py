"""W-1 fix (docs/plans/step3-adopt-public-agent.md): a generic "abandoned tile rescue"
guard for the decoded 3094 agent, closing the `plants_lost_unwatered=1` defect found by
`trace_3094_plost2.py`.

Root cause (found, not guessed): the recorded field-plan trace plants and waters tile
(3, 9) once (turns 307-308) and never revisits it. The chosen fix is the GENERAL one over
the specific one (per the plan's own recorded preference): rather than patch that one
tile/turn in the frozen trace -- which fixes only this exact instance and leaves any other
undiscovered forgotten tile unprotected -- this adds a guard layered the same way the
decoded agent's own `_v17_feed_guard` already is, using an (almost) identical structure so
it fits the file's existing idioms rather than introducing a foreign style:

  * fires only late in the day (hour >= 18, matching `_v17_feed_guard`'s own threshold --
    plants and animals compete for the same crew, so both life-support guards share a
    "last safe moment" philosophy rather than seizing a worker early)
  * finds every PLANT tile not yet watered today (the actual death precondition -- see
    `agent/telemetry.py::_count_plants_lost`, and CLAUDE.md rule 3: "consecutive_unwatered
    starts at 1 on the planting day itself... no recovery")
  * picks the nearest available unit for each unclaimed threat, `remaining_actions`-gated
    exactly like the feed guard, and does NOT seize a unit already given a `["FEED"]`
    order this turn by the feed guard (checked, not merely assumed to be safe)

Applied as a post-processing wrapper around the decoded agent's own `agent()` callable --
the original file is never edited in place, preserving its SHA-256 provenance chain.

    uv run python docs/research/patch_3094_water_rescue.py 1 2 3 7000   # before/after check
"""
from __future__ import annotations

import importlib.util
import os
import sys

DECODED_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                            "scratch", "ext", "decoded", "main_3094.py")

_WATER_RESCUE_HOUR = 18   # matches _V17_FEED_GUARD's own late-day threshold exactly
_RESCUE_STATE: dict[int, dict] = {0: {}, 1: {}}


def _move_toward(position, target):
    x, y = int(position[0]), int(position[1])
    tx, ty = int(target[0]), int(target[1])
    if x < tx:
        return ["EAST"]
    if x > tx:
        return ["WEST"]
    if y < ty:
        return ["SOUTH"]
    if y > ty:
        return ["NORTH"]
    return ["PASS"]


def _water_rescue_guard(obs, action, step, get, seat_fn, farm_fn):
    hour = int(get(obs, "hour", 0) or 0)
    day = int(get(obs, "day", step // 24) or 0)
    if hour < _WATER_RESCUE_HOUR:
        return action
    seat = seat_fn(obs)
    state = _RESCUE_STATE.setdefault(seat, {})
    if step == 0 or step < int(state.get("last_step", -1)) or day != int(state.get("day", -1)):
        state = {"last_step": step, "day": day, "active": {}}
        _RESCUE_STATE[seat] = state
    state["last_step"] = step

    farm = farm_fn(obs, seat)
    positions = [get(farm, "farmer", [4, 4]), *list(get(farm, "hands", []) or [])]
    orders = [action.get("farmer", ["PASS"]), *list(action.get("hands") or [])]

    threats = []
    for y, row in enumerate(list(get(farm, "tiles", []) or [])):
        for x, tile in enumerate(list(row or [])):
            if (
                isinstance(tile, dict)
                and tile.get("kind") == "PLANT"
                and not tile.get("watered_today", False)
            ):
                threats.append((x, y))
    threat_set = set(threats)
    if os.environ.get("RESCUE_DEBUG"):
        print(f"    [rescue debug] step={step} day={day} hour={hour} "
              f"threats={len(threats)} claimed_before={len(active)}")
    active = state.setdefault("active", {})
    for actor, target in list(active.items()):
        actor = int(actor)
        if actor >= len(positions) or tuple(target) not in threat_set:
            active.pop(actor, None)
            continue
        if tuple(positions[actor]) == tuple(target):
            orders[actor] = ["WATER"]
        else:
            orders[actor] = _move_toward(positions[actor], target)

    claimed = {tuple(target) for target in active.values()}
    remaining_actions = max(1, 24 - hour)
    for target in threats:
        if target in claimed:
            continue
        if any(
            tuple(position) == target and actor < len(orders)
            and orders[actor] and orders[actor][0] in ("WATER", "FEED")
            for actor, position in enumerate(positions)
        ):
            continue
        candidates = []
        for actor, position in enumerate(positions):
            if actor in active:
                continue
            # Do not seize a unit the feed guard already committed to a starving animal --
            # a hard-gate violation on either side is equally bad, so first-claimed wins
            # rather than one guard blindly overwriting the other's rescue.
            if actor < len(orders) and orders[actor] and orders[actor][0] == "FEED":
                continue
            distance = abs(int(position[0]) - target[0]) + abs(int(position[1]) - target[1])
            if distance + 1 <= remaining_actions:
                candidates.append((distance, actor))
        if not candidates:
            continue
        distance, actor = min(candidates)
        if distance + 1 < remaining_actions:
            continue  # last safe moment only, same discipline as the feed guard
        active[actor] = list(target)
        claimed.add(target)
        orders[actor] = ["WATER"] if distance == 0 else _move_toward(positions[actor], target)

    action["farmer"] = orders[0] if orders else ["PASS"]
    action["hands"] = orders[1:]
    return action


def wrap(main_3094_module):
    """Returns a callable with the same 1-arg contract as the decoded agent's own
    `agent = kaggriculture_e283_agent` entry point, running the original pipeline first
    and this guard as a final post-processing pass."""
    original_agent = main_3094_module.agent
    get = main_3094_module._get
    seat_fn = main_3094_module._seat
    farm_fn = main_3094_module._farm

    def hardened(obs):
        try:
            action = original_agent(obs)
        except Exception:
            import traceback
            print("ORIGINAL AGENT RAISED:", flush=True)
            traceback.print_exc()
            raise
        step = min(max(0, int(get(obs, "step", 0) or 0)), 719)
        if os.environ.get("RESCUE_NOCATCH"):
            action = _water_rescue_guard(obs, action, step, get, seat_fn, farm_fn)
        else:
            try:
                action = _water_rescue_guard(obs, action, step, get, seat_fn, farm_fn)
            except Exception:  # noqa: BLE001 -- the guard must never be able to break a turn
                import traceback
                print("RESCUE GUARD RAISED:", flush=True)
                traceback.print_exc()
        return action

    return hardened


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from kaggle_environments import make  # noqa: E402
    from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402
    assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter (use .venv)"
    from agent import telemetry  # noqa: E402

    seeds = [int(s) for s in sys.argv[1:]] or [1, 2, 3, 7000]
    for seed in seeds:
        spec = importlib.util.spec_from_file_location(f"m3094_{seed}", DECODED_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        hardened = wrap(module)

        env = make("kaggriculture", configuration={
            "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        }, debug=False)
        # `starter`, matching health_check_3094.py's own benchmark exactly, so the
        # before/after final-money comparison is apples to apples.
        env.run([hardened, "starter"])
        m = telemetry.collect_episode_metrics(env, 0, "3094-hardened", "starter")
        print(f"seed={seed} final=${env.state[0].reward:,.0f} "
              f"plost={m.plants_lost_unwatered} alost={m.animals_lost_unfed}")
