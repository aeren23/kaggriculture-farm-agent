"""L1 — the only module that reads the raw observation (CLAUDE.md rule 2)."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import engine as E


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


@dataclass
class World:
    player: int
    step: int
    day: int
    hour: int
    money: float
    tiles: list                 # tiles[y][x]
    units: list                 # [(x, y)] farmer first, then hands
    inventories: list           # per unit: {item: n}
    shed: dict
    seeds: dict
    unlocked: list
    hires_today: int
    market_inv: dict
    prices: dict
    shops: list
    opp_tiles: list
    opp_money: float
    farm: dict = field(repr=False, default=None)      # raw own farm (for exact simulation)
    private: dict = field(repr=False, default=None)   # raw private block

    # ---- tile helpers ------------------------------------------------------------------------
    def tile(self, x: int, y: int):
        return self.tiles[y][x]

    def owned(self, x: int, y: int) -> bool:
        return self.tiles[y][x] != "LOCKED"

    def all_xy(self):
        for y in range(E.BOARD):
            for x in range(E.BOARD):
                yield x, y

    def herd(self) -> dict:
        count = {a: 0 for a in E.ANIMALS}
        for x, y in self.all_xy():
            t = self.tiles[y][x]
            if isinstance(t, dict) and "animal" in t:
                count[t["animal"]] += 1
        for a in E.ANIMALS:                       # bought, not yet placed
            count[a] += int(self.shed.get(a, 0))
            for inv in self.inventories:
                count[a] += int(inv.get(a, 0))
        return count

    def placed_animals(self) -> int:
        return sum(1 for x, y in self.all_xy()
                   if isinstance(self.tiles[y][x], dict) and "animal" in self.tiles[y][x])

    def structures(self, kind: str) -> list:
        return [(x, y) for x, y in self.all_xy()
                if isinstance(self.tiles[y][x], dict) and self.tiles[y][x].get("kind") == kind]

    def empty_structures(self, kind: str) -> list:
        return [(x, y) for (x, y) in self.structures(kind) if "animal" not in self.tiles[y][x]]

    def plants(self, crop: str | None = None) -> list:
        out = []
        for x, y in self.all_xy():
            t = self.tiles[y][x]
            if isinstance(t, dict) and t.get("kind") == "PLANT" and (crop is None or t.get("crop") == crop):
                out.append((x, y))
        return out


def parse(obs) -> World:
    player = int(_get(obs, "player", 0))
    step = int(_get(obs, "step", 0))
    farms = _get(obs, "farms")
    me, opp = farms[player], farms[1 - player]
    private = _get(obs, "private") or {}
    market = _get(obs, "market") or {}
    town = _get(obs, "town") or {}
    units = [tuple(me["farmer"])] + [tuple(h) for h in (me.get("hands") or [])]
    invs = list(private.get("inventories") or [{}])
    while len(invs) < len(units):
        invs.append({})
    return World(
        player=player, step=step, day=step // E.TURNS_PER_DAY, hour=step % E.TURNS_PER_DAY,
        money=float(me["money"]), tiles=me["tiles"], units=units, inventories=invs,
        shed=dict(private.get("shed") or {}), seeds=dict(private.get("seeds") or {}),
        unlocked=list(me.get("unlocked_quadrants") or ["NW"]), hires_today=int(me.get("hires_today", 0)),
        market_inv=dict(market.get("inventory") or {}), prices=dict(market.get("prices") or {}),
        shops=list(town.get("unlocked_shops") or []), opp_tiles=opp["tiles"], opp_money=float(opp["money"]),
        farm=me, private=private,
    )
