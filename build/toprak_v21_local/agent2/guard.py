"""L6 — engine-exact action guard (CLAUDE.md rule 3).

Every unit action is applied, in the engine's own order (farmer, then hands), to a deep copy of our
farm with the engine's own `_apply_unit_action`. An action that changes nothing would be a silent
no-op in the real game; it is replaced by PASS and counted, so a zero count is a real measurement.
The engine's atomic PLANT rule (a turn's PLANT requests for a crop above the seed stock cancel ALL of
them) is enforced first by passing only the excess.

Side product: the simulated shed after all unit actions -- exactly what the market phase of this
turn will sell from.
"""
from __future__ import annotations

import copy

from . import engine as E


def _unit_pos(farm, idx):
    if idx == 0:
        return farm["farmer"]
    hands = farm.get("hands") or []
    return hands[idx - 1] if idx - 1 < len(hands) else None


def _signature(farm, private, idx):
    pos = _unit_pos(farm, idx)
    if pos is None:
        return None
    x, y = int(pos[0]), int(pos[1])
    invs = private.get("inventories") or []
    inv = invs[idx] if idx < len(invs) else {}
    return (x, y, repr(farm["tiles"][y][x]), repr(sorted(inv.items())),
            repr(sorted(private["shed"].items())), repr(sorted(private["seeds"].items())))


def validate(world, actions: list, telemetry: dict):
    """Return (actions with no-ops replaced by PASS, simulated shed after unit actions)."""
    actions = [a if isinstance(a, list) and a else ["PASS"] for a in actions]
    seeds = {c: int(world.seeds.get(c, 0)) for c in E.CROPS}
    used = {}
    for i, a in enumerate(actions):                      # atomic PLANT: pass the excess only
        if a[0] == "PLANT" and len(a) >= 2:
            used[a[1]] = used.get(a[1], 0) + 1
            if used[a[1]] > seeds.get(a[1], 0):
                actions[i] = ["PASS"]
                telemetry["plant_trimmed"] = telemetry.get("plant_trimmed", 0) + 1

    if E.ENGINE is None:
        return actions, dict(world.shed)
    farm = copy.deepcopy(world.farm)
    private = copy.deepcopy(world.private)
    while len(private["inventories"]) < len(world.units):
        private["inventories"].append({})
    fixed = []
    for idx, a in enumerate(actions):
        if a[0] == "PASS":
            fixed.append(a)
            continue
        before = _signature(farm, private, idx)
        try:
            E.ENGINE._apply_unit_action(farm, private, idx, a, E.BOARD, world.day, E.TURNS_PER_DAY,
                                        E.SHED_CAPACITY)
        except Exception:
            before = None
        after = _signature(farm, private, idx)
        if before is None or before == after:
            fixed.append(["PASS"])
            noop = telemetry.setdefault("noop", {})
            noop[a[0]] = noop.get(a[0], 0) + 1
        else:
            fixed.append(a)
    return fixed, dict(private["shed"])
