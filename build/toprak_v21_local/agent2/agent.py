"""Agent v2 (TOPRAK) entry point: observation -> {farmer, hands, market}.

Memory is keyed by player index, because two seats of a mirror game load this package into one
process, and reset at step 0 so consecutive episodes in one process never share state.
"""
from __future__ import annotations

from . import crew, forecast, guard, market, plan, state

_MEMORY: dict = {}
TELEMETRY: dict = {}
SAFE = {"farmer": ["PASS"], "hands": [], "market": []}


def _memory(player: int, step: int) -> dict:
    mem = _MEMORY.get(player)
    if mem is None or step == 0 or step < mem["last_step"]:
        mem = {"crew": crew.CrewMemory(), "last_step": step}
        _MEMORY[player] = mem
        TELEMETRY[player] = {}
        forecast.reset(player)            # a new episode in the same process must not reuse old forecasts
    mem["last_step"] = step
    return mem


def agent(observation, configuration=None):
    try:
        world = state.parse(observation)
    except Exception:
        return dict(SAFE)
    mem = _memory(world.player, world.step)
    tel = TELEMETRY.setdefault(world.player, {})
    try:
        lay = plan.layout(world)
        units = crew.plan_units(world, lay, mem["crew"], tel)
        units, shed_after = guard.validate(world, units, tel)
    except Exception:
        tel["errors_units"] = tel.get("errors_units", 0) + 1
        units, shed_after, lay = [["PASS"]] * len(world.units), dict(world.shed), plan.Layout()
    try:
        orders = market.orders(world, lay, shed_after, tel)
    except Exception:
        tel["errors_market"] = tel.get("errors_market", 0) + 1
        orders = []
    return {"farmer": units[0], "hands": units[1:], "market": orders}
