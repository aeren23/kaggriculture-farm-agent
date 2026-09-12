#!/usr/bin/env python3
"""Put the fourth quadrant to the use the current winners put it to: more sheep.

**What the replays say.** In live episode 107939475, butterchicken and our build planted the
*identical* crop board -- 160 wheat, 24 carrot, 12 melon, 32 strawberry, 57 standing plants on
day 15, 20 and 25 alike -- and bought the same four cows. The whole structural difference was
six pasture tiles: they unlocked SE and ran **20 sheep to our 14**, leaving 20 of the new
quadrant's 25 tiles empty. The exact money ledger (`tools/replay/money_ledger.py`, partition
residual $0) prices that difference at **$66,547 of wool against our $42,432** -- a $24,115 gap
in a match we lost by $10,304. Against Tariq Alyami the same column reads -$17,261 in a loss of
$13,769. Wool is the single biggest line in two of our three worst recent losses.

**Why our own fourth-quadrant program does not cover this.** The package already carries one
(`_V219` in `router.py`): it buys SE on day 18 and plants tomato. It is good when it runs --
live episode 107880717 took $14,052 of tomato revenue against the opponent's $3,223 -- but
`v219_gate_probe.py` measures it qualifying in **0 of 8 local seeds**, blocked every time by its
"3+ tomato shops open" town-draw gate. So we own a fourth-quadrant program pointed at the wrong
product and gated on a draw that rarely arrives.

**Rule 10 standing.** This adds; it never substitutes. Market orders are only appended into
spare room in the 10-order queue. Unit actions are only written to worker slots the recorded
route does not address -- hands hired beyond the route's own list, and failing that, hands whose
recorded action is already PASS. No recorded order is removed, rewritten or reordered.

**The one thing it does cost, stated up front.** `_v219_qualifies` requires SE to still be
LOCKED at day 18, so buying SE earlier *disqualifies* the tomato program. That is a real trade,
not a free addition -- and it is also the mechanism behind `expand_guard.py`'s `ex_land12`
losing 0-16, which was previously misread as "the route has nothing scheduled on the new land".
The bench decides whether a sheep program that fires every game beats a tomato program that
fires in 0 of 8.

**Falsifiable prediction, written before the measurement.** If wool is supply-limited at these
volumes -- which the cross-seat evidence suggests, since butterchicken realized *more* revenue
per sheep than we did while selling more into the same shared market -- then six more sheep
should add wool revenue roughly in proportion and the arm should win. If instead the extra wool
lands into a floor, or the feed draw starves the existing herd, the damage will show up in milk
and wheat, which this guard never touches.

    python sheep_guard.py <base main.py> <out dir> [land_day] [sheep] [hires/day] [require_yarn]
"""
import os
import re
import shutil
import sys

GUARD = '''

# ---------------------------------------------------------------------------
# Additive SE sheep program -- appended by tools/candidates/sheep_guard.py.
# ADD-ONLY: market orders go into spare queue room; unit actions go only to
# worker slots the recorded route leaves unaddressed or already PASSes.
# ---------------------------------------------------------------------------
_SH_BASE_ENTRY = %(base)s

_SH_MAX_ORDERS = 10
_SH_LAND_DAY = %(land_day)d        # day to buy SE (the third expansion, $4,000)
_SH_LAND_COST = 4000
_SH_LAND_FLOOR = 4000              # working capital kept after the purchase
_SH_SHEEP = %(sheep)d              # extra sheep to place in SE
_SH_SHEEP_COST = 500
_SH_SHEEP_FLOOR = 2000
_SH_HIRES = %(hires)d              # extra hands per day, to staff the new pasture
_SH_HIRE_HOUR = 2
_SH_SHED_CAP = 100
_SH_FEED_STOCK = 8                 # top up shed wheat below this once sheep exist
_SH_HARVEST_AT = 3                 # shear at this many held units (max_held is 6)
_SH_REQUIRE_YARN = %(yarn)d        # only commit when wool actually has a buyer

#: Pasture tiles, all within three steps of the shed-access tile (5,5), which sits in
#: SE's own corner -- so a worker can PICKUP wheat and reach the herd the same turn or
#: the next. (5,5) itself is left alone: hands spawn there.
_SH_TILES = [(6, 5), (7, 5), (8, 5), (6, 6), (7, 6), (8, 6)]
_SH_SHED = [(4, 4), (5, 4), (4, 5), (5, 5)]
_SH_STATE = {}


def _sh_tile(farm, x, y):
    try:
        return farm["tiles"][y][x]
    except Exception:
        return "LOCKED"


def _sh_walk(pos, target):
    """One step toward target, or None when already there."""
    x, y = int(pos[0]), int(pos[1])
    tx, ty = target
    if x == tx and y == ty:
        return None
    if x != tx:
        return ["EAST"] if tx > x else ["WEST"]
    return ["SOUTH"] if ty > y else ["NORTH"]


def _sh_nearest(pos, options):
    if not options:
        return None
    return min(options, key=lambda t: abs(t[0] - pos[0]) + abs(t[1] - pos[1]))


def _sh_worker(farm, inv, pos, built, free_pasture, animals, shed):
    """One worker's action this turn, highest priority first."""
    # 1. carrying a sheep -> place it
    if inv.get("SHEEP", 0):
        target = _sh_nearest(pos, free_pasture)
        if target:
            return _sh_walk(pos, target) or ["PLACE", "SHEEP"]

    # 2. build the pasture out
    if len(built) < _SH_SHEEP:
        buildable = [t for t in _SH_TILES
                     if _sh_tile(farm, t[0], t[1]) is None]
        target = _sh_nearest(pos, buildable)
        if target:
            return _sh_walk(pos, target) or ["BUILD_PASTURE"]

    # 3. fetch a bought sheep from the shed
    if shed.get("SHEEP", 0) and free_pasture:
        target = _sh_nearest(pos, _SH_SHED)
        return _sh_walk(pos, target) or ["PICKUP", "SHEEP"]

    # 4. service the herd: feed first (two unfed days loses the animal), then shear,
    #    then care -- the care bonus only pays on a fed production day anyway
    unfed = [t for t, tile in animals if not tile.get("fed_today")]
    if unfed:
        if not inv.get("WHEAT", 0):
            target = _sh_nearest(pos, _SH_SHED)
            return _sh_walk(pos, target) or ["PICKUP", "WHEAT", 6]
        target = _sh_nearest(pos, unfed)
        return _sh_walk(pos, target) or ["FEED"]

    ripe = [t for t, tile in animals if int(tile.get("yield_units", 0) or 0) >= _SH_HARVEST_AT]
    if ripe:
        target = _sh_nearest(pos, ripe)
        return _sh_walk(pos, target) or ["HARVEST"]

    uncared = [t for t, tile in animals if not tile.get("cared_today")]
    if uncared:
        target = _sh_nearest(pos, uncared)
        return _sh_walk(pos, target) or ["CARE"]

    # 5. nothing to do with a full pack -> take it to the shed
    if any(v for v in inv.values()):
        target = _sh_nearest(pos, _SH_SHED)
        return _sh_walk(pos, target) or ["DROP"]
    return ["PASS"]


def _sh_augment(obs, action):
    if not isinstance(action, dict):
        return action
    day = int(obs.get("day", 0) or 0)
    hour = int(obs.get("hour", 0) or 0)
    seat = int(obs.get("player", 0) or 0)
    step = int(obs.get("step", 0) or 0)
    farm = (obs.get("farms") or [])[seat]
    private = obs.get("private") or {}
    shed = private.get("shed") or {}
    money = float(farm.get("money", 0) or 0)

    state = _SH_STATE.get(seat)
    if state is None or step <= state["last_step"]:
        state = {"last_step": step, "bought_land": False, "sheep_ordered": 0,
                 "committed": False}
        _SH_STATE[seat] = state
    state["last_step"] = step

    if day < _SH_LAND_DAY:
        return action

    quads = list(farm.get("unlocked_quadrants") or [])
    have_se = "SE" in quads

    # YARN_STORE is wool's ONLY buyer, and whether the town opens one is a draw. Measured
    # 2026-09-12 on seed 4002, where it never opened: the program ran perfectly -- six
    # pastures, six sheep alive to day 29 -- and still booked LESS wool revenue than the
    # unguarded base ($4,502 against $6,232), because there was nobody to sell to. Without
    # this gate the arm spends ~$16,000 on land, stock and wages for a product with no sink.
    if _SH_REQUIRE_YARN and not state.get("committed"):
        shops = (obs.get("town") or {}).get("unlocked_shops") or []
        if "YARN_STORE" not in shops:
            return action
        state["committed"] = True

    # ---- market side: only ever appended into spare room -------------------
    orders = list(action.get("market") or [])
    room = _SH_MAX_ORDERS - len(orders)

    if room > 0 and not have_se and len(quads) == 3 and money >= _SH_LAND_COST + _SH_LAND_FLOOR:
        orders.append(["BUY_LAND"])
        state["bought_land"] = True
        room -= 1

    shed_used = sum(int(v or 0) for v in shed.values())
    if (room > 0 and have_se and state["sheep_ordered"] < _SH_SHEEP
            and money >= _SH_SHEEP_COST + _SH_SHEEP_FLOOR and shed_used < _SH_SHED_CAP - 4):
        orders.append(["BUY_ANIMAL", "SHEEP", 1])
        state["sheep_ordered"] += 1
        room -= 1

    animals = [((x, y), _sh_tile(farm, x, y)) for (x, y) in _SH_TILES
               if isinstance(_sh_tile(farm, x, y), dict)
               and "animal" in _sh_tile(farm, x, y)]

    if room > 0 and animals and int(shed.get("WHEAT", 0) or 0) < _SH_FEED_STOCK:
        orders.append(["BUY_PRODUCT", "WHEAT", 6])
        room -= 1

    if room > 0 and have_se and hour == _SH_HIRE_HOUR and _SH_HIRES:
        for _ in range(min(_SH_HIRES, room)):
            orders.append(["HIRE"])

    # ---- unit side: only slots the route does not use ----------------------
    hands = list(farm.get("hands") or [])
    base_hands = list(action.get("hands") or [])
    commands = list(base_hands) + [None] * max(0, len(hands) - len(base_hands))

    # ONLY slots the recorded route does not address at all. A recorded PASS is not spare
    # capacity: the route is open-loop and positional, so a hand that passes this turn is
    # usually standing where its next recorded action needs it. Measured 2026-09-12 --
    # taking PASS slots as well cost $41,260 on seed 4002 (85,443 against the base's
    # 126,703), an order of magnitude more than the program's own $9,000 of land, sheep
    # and wages. That is rule 10's signature: the damage lands where the edit never
    # touched, because the edited term was the hand's position, not its action.
    free = [i for i in range(len(base_hands), len(hands))]

    if have_se and free:
        built = [t for t in _SH_TILES
                 if isinstance(_sh_tile(farm, t[0], t[1]), dict)
                 and _sh_tile(farm, t[0], t[1]).get("kind") == "PASTURE"]
        free_pasture = [t for t in built
                        if "animal" not in (_sh_tile(farm, t[0], t[1]) or {})]
        inventories = private.get("inventories") or []
        for i in free:
            inv = inventories[i + 1] if len(inventories) > i + 1 else {}
            cmd = _sh_worker(farm, inv or {}, hands[i], built, free_pasture, animals, shed)
            if cmd:
                commands[i] = cmd

    commands = [c if c else ["PASS"] for c in commands]
    if commands == base_hands and orders == list(action.get("market") or []):
        return action
    new = dict(action)
    new["hands"] = commands
    new["market"] = orders
    return new


def _sh_entry(obs, configuration=None):
    """The submitted entry point: the package, plus the additive SE sheep program."""
    try:
        action = _SH_BASE_ENTRY(obs)
    except TypeError:
        action = _SH_BASE_ENTRY(obs, configuration)
    try:
        return _sh_augment(obs, action)
    except Exception:
        return action                      # a guard must never lose a turn
'''


def find_entry(source):
    names = re.findall(r"^def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", source, re.M)
    if not names:
        raise SystemExit("no top-level def found in the base agent")
    return names[-1]


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    base_path, out_dir = sys.argv[1], sys.argv[2]
    land_day = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    sheep = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    hires = int(sys.argv[5]) if len(sys.argv) > 5 else 2
    yarn = int(sys.argv[6]) if len(sys.argv) > 6 else 1

    source = open(base_path, encoding="utf-8").read()
    entry = find_entry(source)
    os.makedirs(out_dir, exist_ok=True)

    src_dir = os.path.dirname(os.path.abspath(base_path))
    for name in os.listdir(src_dir):
        if name == "main.py" or name.startswith("__"):
            continue
        item = os.path.join(src_dir, name)
        if os.path.isfile(item):
            shutil.copy2(item, os.path.join(out_dir, name))
        elif os.path.isdir(item):
            shutil.copytree(item, os.path.join(out_dir, name), dirs_exist_ok=True)

    out = os.path.join(out_dir, "main.py")
    with open(out, "w", encoding="utf-8", newline="") as fh:
        fh.write(source)
        fh.write(GUARD % {"base": entry, "land_day": land_day,
                          "sheep": sheep, "hires": hires, "yarn": yarn})

    if find_entry(open(out, encoding="utf-8").read()) != "_sh_entry":
        raise SystemExit("last callable is not _sh_entry -- the wrapper would be bypassed")
    print("written: %s   land_day=%d sheep=%d hires/day=%d require_yarn=%d"
          % (out, land_day, sheep, hires, yarn))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
