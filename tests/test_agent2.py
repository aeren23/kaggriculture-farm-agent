"""Agent v2 (TOPRAK, `agent2/`) must agree with the real engine where it models it.

Run with `./.venv/Scripts/python.exe -m pytest tests/test_agent2.py -q` from the repository root.
Each test builds its state from a real `env.reset()` observation, so a field the engine renames or
adds shows up here first.
"""

import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg

import agent2.agent as A
from agent2 import engine as E
from agent2 import forecast as F
from agent2 import guard, market, plan, state


def _obs(seed: int = 4000):
    env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed})
    env.reset(2)
    return env, env.state


def _world(st, player: int = 0):
    obs = copy.deepcopy(st[player].observation)
    obs.step = 0
    return state.parse(obs)


# ---- prices ------------------------------------------------------------------------------------
@pytest.mark.parametrize("item", E.PRODUCTS)
def test_price_matches_engine(item):
    for offset in (-600, -250, -100, -30, 0, 30, 100, 250, 600):
        inv = E.MARKET_I0 + offset
        assert E.price(item, inv) == kg.market_price(item, inv), (item, inv)


# ---- guard -------------------------------------------------------------------------------------
def test_guard_trims_plant_orders_beyond_seed_stock():
    """Engine rule: PLANT requests above the seed stock cancel all of a turn's PLANTs of that crop."""
    _, st = _obs()
    w = _world(st)
    w.seeds["WHEAT"] = 1
    tel = {}
    fixed, _ = guard.validate(w, [["PLANT", "WHEAT"], ["PLANT", "WHEAT"]], tel)
    assert sum(1 for a in fixed if a[0] == "PLANT") <= 1
    assert tel.get("plant_trimmed", 0) >= 1


def test_guard_replaces_a_silent_noop_with_pass_and_counts_it():
    _, st = _obs()
    w = _world(st)
    tel = {}
    fixed, _ = guard.validate(w, [["WATER"]], tel)      # the farmer stands on an empty tile
    assert fixed == [["PASS"]]
    assert tel["noop"]["WATER"] == 1


def test_guard_keeps_a_real_action():
    _, st = _obs()
    w = _world(st)
    tel = {}
    fixed, _ = guard.validate(w, [["NORTH"]], tel)
    assert fixed == [["NORTH"]]
    assert not tel.get("noop")


# ---- market ------------------------------------------------------------------------------------
def test_wheat_dead_band_neither_buys_nor_sells():
    """Between herd x WHEAT_BUY_BELOW and herd x WHEAT_SELL_ABOVE wheat is neither bought nor sold."""
    _, st = _obs()
    w = _world(st)
    w.step, w.day, w.hour = 24 * 12 + 5, 12, 5
    for x, y in ((4, 4), (3, 4), (4, 3), (3, 3)):
        w.tiles[y][x] = {"kind": "PASTURE", "animal": "COW", "placed_day": 2, "fed_today": True,
                         "cared_today": True, "consecutive_unfed": 0, "yield_units": 0,
                         "fertilizer_available": False}
    herd = sum(w.herd().values())
    w.shed = {"WHEAT": int(herd * 2)}
    lay = plan.Layout()
    orders = market.orders(w, lay, dict(w.shed), {})
    assert not any(o[0] in ("BUY_PRODUCT", "SELL") and len(o) > 1 and o[1] == "WHEAT" for o in orders)


# ---- memory ------------------------------------------------------------------------------------
def test_memory_resets_at_step_zero():
    _, st = _obs()
    obs = copy.deepcopy(st[0].observation)
    obs.step = 0
    A.agent(obs, None)
    A._MEMORY[0]["crew"].jobs[5] = ("WATER", (1, 1))
    A.agent(obs, None)                                    # a new episode in the same process
    assert 5 not in A._MEMORY[0]["crew"].jobs


# ---- forecast ----------------------------------------------------------------------------------
@pytest.mark.parametrize("species", list(E.ANIMALS))
def test_animal_output_matches_engine_refresh(species):
    """forecast.animal_output == the engine's _daily_refresh_animals for a fed-and-cared animal."""
    ad = E.ANIMALS[species]
    farm = {"tiles": [[None] * E.BOARD for _ in range(E.BOARD)]}
    placed = 3
    farm["tiles"][0][0] = kg._new_animal(species, placed)
    farm["tiles"][0][0].update({"kind": ad["structure"], "animal": species})
    got = []
    for day in range(placed, E.LAST_DAY + 1):
        tile = farm["tiles"][0][0]
        before = tile["yield_units"]
        tile["fed_today"] = True
        tile["cared_today"] = True
        kg._daily_refresh_animals(farm, day)
        got.append(farm["tiles"][0][0]["yield_units"] - before)
        farm["tiles"][0][0]["yield_units"] = 0            # harvested every day
    want = F.animal_output(species, placed, E.LAST_DAY)[placed:]
    assert got == want


def test_demand_matches_town_consume():
    """forecast.demand_now == one day of the engine's _town_consume for a given shop list."""
    env, st = _obs()
    shops = ["ICE_CREAM_SHOP", "YARN_STORE", "PET_CAFE", "ICE_CREAM_SHOP"]
    st[0].observation.town["unlocked_shops"] = list(shops)
    inv0 = dict(st[0].observation.market["inventory"])
    for step in range(1, E.TURNS_PER_DAY + 1):
        kg._town_consume(env, st, step)
    inv1 = st[0].observation.market["inventory"]
    for item in E.PRODUCTS:
        assert inv0[item] - inv1[item] == pytest.approx(F.demand_now(shops, item)), item


def test_strawberry_bed_output_matches_engine_refresh():
    """forecast.bed_output == the engine's _daily_refresh_plants for a watered, fertilized bed."""
    farm = {"tiles": [[None] * E.BOARD for _ in range(E.BOARD)]}
    planted = 5
    farm["tiles"][0][0] = kg._new_plant("STRAWBERRY", planted, E.TURNS_PER_DAY)
    got = []
    for day in range(planted, E.LAST_DAY + 1):
        tile = farm["tiles"][0][0]
        if not (isinstance(tile, dict) and tile.get("kind") == "PLANT"):
            got.append(0)
            continue
        before = tile["yield_units"]
        tile["watered_today"] = True
        tile["fertilized_until_day"] = day
        kg._daily_refresh_plants(farm, day, E.TURNS_PER_DAY)
        tile = farm["tiles"][0][0]
        got.append((tile["yield_units"] - before) if isinstance(tile, dict) and tile.get("kind") == "PLANT" else 0)
        if isinstance(tile, dict) and tile.get("kind") == "PLANT":
            tile["yield_units"] = 0                         # harvested every day
    want = F.bed_output(planted, E.LAST_DAY)[planted:]
    assert got == want
