"""CLAUDE.md rule 3's health metric, measured on `agent_route/` for the first time.

"Every illegal action in `_apply_unit_action` is a bare `return` -- no error, no log, turn
consumed... the realistic way to lose is leaking production to silent no-ops."  That metric
has been tracked for `main.py` + `agent/` and never for the adopted route executor, whose
actions come from a recording made on a different board and can therefore address tiles
that this game's RNG has since turned into weeds.

METHOD. The engine's own `_apply_unit_action` is wrapped, and an action counts as a no-op
if the farm and private state are byte-identical before and after. Deliberately NOT a
hand-rolled precondition checker: this project has already been burned once by a
hand-rolled predicate disagreeing with the real function (`extract_features.py` header), and
a wrapper cannot drift from the engine because it IS the engine.

PASS is excluded -- it is a legal no-op, not a leak.
"""
import os, sys, copy, warnings, collections
warnings.filterwarnings("ignore")
REPO = os.environ["KAGG_REPO"]
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "docs", "research"))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg

def _rng_matched(farm, board_size, weed_chance, rng):
    for y in range(board_size):
        for x in range(board_size):
            roll = rng.random()
            if farm["tiles"][y][x] is None and roll < weed_chance:
                farm["tiles"][y][x] = {"kind": "WEED"}
kg._spawn_weeds = _rng_matched

SHIPPED = os.path.join(REPO, "agent_route", "main.py")
_ORIG = kg._apply_unit_action
STATS = {}

def counting_apply(farm, private, idx, action, *a, **kw):
    op = str(action[0]).upper() if isinstance(action, (list, tuple)) and action else ""
    if op in ("", "PASS"):
        return _ORIG(farm, private, idx, action, *a, **kw)
    before_farm = copy.deepcopy(farm)
    before_priv = copy.deepcopy(private)
    out = _ORIG(farm, private, idx, action, *a, **kw)
    changed = (farm != before_farm or private != before_priv)
    key = (op, "ok" if changed else "NOOP")
    STATS[key] = STATS.get(key, 0) + 1
    if not changed:
        # what was standing on the target tile, for the diagnosis
        try:
            pos = kg._farmer_position(farm, idx)
            tile = farm["tiles"][pos[1]][pos[0]]
        except Exception:
            tile = "?"
        kind = (tile.get("kind") if isinstance(tile, dict) else ("None" if tile is None else str(tile)))
        STATS[(op, "on:" + str(kind))] = STATS.get((op, "on:" + str(kind)), 0) + 1
    return out

kg._apply_unit_action = counting_apply

for seed in [int(a) for a in (sys.argv[1:] or ["7000", "1", "5"])]:
    STATS.clear()
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000}, debug=False)
    env.run([SHIPPED, SHIPPED])
    ops = sorted({k[0] for k in STATS})
    tot_ok = sum(v for k, v in STATS.items() if k[1] == "ok")
    tot_no = sum(v for k, v in STATS.items() if k[1] == "NOOP")
    print(f"seed {seed}   bank ${env.state[0].reward:,.0f}  "
          f"(counts cover BOTH seats -- same build, so halve for per-agent)")
    print(f"   {'op':<20}{'effective':>11}{'NO-OP':>9}{'no-op %':>10}   target tile when it no-opped")
    for op in ops:
        ok = STATS.get((op, "ok"), 0)
        no = STATS.get((op, "NOOP"), 0)
        if ok + no == 0:
            continue
        why = ", ".join(f"{k[1][3:]}={v}" for k, v in sorted(STATS.items())
                        if k[0] == op and k[1].startswith("on:"))
        print(f"   {op:<20}{ok:>11,}{no:>9,}{100*no/(ok+no):>9.1f}%   {why}")
    print(f"   {'TOTAL':<20}{tot_ok:>11,}{tot_no:>9,}{100*tot_no/max(1,tot_ok+tot_no):>9.1f}%",
          flush=True)
