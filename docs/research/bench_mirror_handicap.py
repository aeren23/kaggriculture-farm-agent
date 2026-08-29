#!/usr/bin/env python3
"""A mirror bench that resolves at the $1,000 scale, and the rule-6 check it was built for.

WHY THIS EXISTS
---------------
`docs/analyzes/loss-anatomy-2026-08-28.md` §4 measured what a fix has to be worth: in the
MIRROR bucket (17% of live games, our own planting profile, mean gap **$991**) a flat
+$1,000 moves us 34.8% -> 58.7% and +$2,000 -> 73.9%. That is the highest-leverage target
we have.

It is also invisible to every bench we own. `bench_field.py` reports win rate, and against
a mirror opponent win rate pegs -- 8W-0L, 10W-0L -- so a $1,000 candidate and a $0
candidate score identically. §5.4 of that doc named this the blocker.

THE FIX: A HANDICAP CURVE, NOT A WIN RATE
-----------------------------------------
Margin against a deterministic mirror is exact and paired: RNG-matched, same seed, same
seat, the ONLY difference between two runs is the candidate, so a $50 delta is signal, not
noise. What does not resolve is the win/loss verdict on top of it.

So this bench reports, instead of one win rate, the whole curve

    win_rate(h) = fraction of episodes with margin > h,   h in {0, 1k, 2k, 5k, 10k}

and -- the part that makes it an instrument rather than a table -- it CALIBRATES h against
the live population. The live MIRROR bucket is 34.8% over 46 episodes. The handicap h*
whose local win rate matches that is the effective head start the live mirror population
carries over our local clone. Ranking future candidates at h* asks the question live asks,
instead of the one a saturated bench answers.

WHAT ELSE THIS RESOLVES (the rule-6 halt)
-----------------------------------------
`agent_route/README.md` records `_PREEMPT_ENABLED = True` taking the clone matchup from
**16.7% to 87.5%**. Live, the same-profile bucket runs at **34.8%** with the preemption
gate open 94-100% of the time (`probe_clone_distance.py`). CLAUDE.md rule 6 halts work on a
>2x deviation until it is explained. The `preempt_off` candidate here measures preemption's
marginal value against a clone *on today's build*, which is the number the README's claim
should reproduce -- note the README's own text says the 87.5% is preemption COMBINED with
removing the rescue-hire cost, measured against a different baseline, so the two numbers may
never have been comparable.

OPPONENTS. Two, deliberately:
  * `clone`   -- the raw public notebook, i.e. the pristine build ours was adopted from.
  * `heavy_legacy_10c4s` -- melon 20 / strawberry 34, OUR profile carried by a DIFFERENT
    table (route-dna 2026-08-26: same profile, different bytes). This is the closest local
    stand-in for the live MIRROR bucket, which is defined by planting profile, not by table.

RNG-matched weeds and a shop-draw integrity line, per CLAUDE.md rule 10's measurement
corollary. Both seats every seed.

    ./.venv/Scripts/python.exe docs/research/bench_mirror_handicap.py
    ./.venv/Scripts/python.exe docs/research/bench_mirror_handicap.py --seeds 7000,1,2 \
        --opponents clone --cands shipped,preempt_off
"""
from __future__ import annotations

import argparse
import os
import shutil
import statistics
import sys
import tempfile
import warnings
from collections import defaultdict

warnings.filterwarnings("ignore")

REPO = os.environ.get("KAGG_REPO") or os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "docs", "research"))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- use .venv/Scripts/python.exe")


def _spawn_weeds_rng_matched(farm, board_size, weed_chance, rng):
    """Constant draw count regardless of occupancy -- see bench_rng_matched.py."""
    for y in range(board_size):
        for x in range(board_size):
            roll = rng.random()
            if farm["tiles"][y][x] is None and roll < weed_chance:
                farm["tiles"][y][x] = {"kind": "WEED"}


kg._spawn_weeds = _spawn_weeds_rng_matched

import bench_field as BF  # noqa: E402
from agent import telemetry  # noqa: E402

SHIPPED = os.path.join(REPO, "agent_route", "main.py")

# The live MIRROR bucket, from loss-anatomy-2026-08-28.md §2: 46 episodes, our own
# planting profile (20, 34, 127), 34.8% win rate on a $991 mean gap.
LIVE_MIRROR_WIN_RATE = 0.348
LIVE_MIRROR_N = 46

# The melon-HEAVY bucket saturates for a different reason: every local heavy opponent
# loses 12W-0L by $17k-$38k, so win rate ranks nothing there either. Live we win that
# bucket 74.7% on a mean margin of +$594 -- the local heavy ladder is roughly $20k weaker
# than the population it stands in for. Calibrating to the live rate turns "everybody
# loses to us" back into a ranking.
LIVE_HEAVY_WIN_RATE = 0.747

HANDICAPS = (0, 1_000, 2_000, 5_000, 10_000, 20_000, 30_000)

# Overrides rebind EXISTING module-level names only, so `get_last_callable` still lands on
# `kaggriculture_e283_agent` (verify_entry_point asserts it). Introducing ANY new top-level
# callable would append a key to the exec namespace and silently hijack the entry point,
# which is why the guard below is written inline with no helper function.
#
# `_IDLE_FREE` -- the only strictly additive use of an idle unit that survived measurement
# (`probe_idle_standing.py`). Per mirror episode our seat leaves 668 idle unit-turns, of
# which the unit is standing on a tile where a FREE, POSITION-PRESERVING action would work:
#   WATER   37   -- costs nothing (and NOT a yield lever: `_daily_refresh_plants` returns
#                   at `if not cd["ongoing"]: continue` before any yield code, so watering
#                   a one-time crop only keeps it alive -- CLAUDE.md corrected 2026-08-29)
#   CARE    21   -- costs nothing, sets a flag the day-end refresh turns into +1 production
#   HARVEST 291  -- REJECTED. On a one-time crop it banks `yield_units` early and forfeits
#                   everything watering would still have added, and the endgame shed is
#                   already at the 100 cap, so the product can be discarded outright.
#   COLLECT_FERTILIZER 21 -- REJECTED. Fertilizer realises ~$3 by the endgame and consumes
#                   shed room that milk and strawberry want.
# Movement is off-limits entirely: a recorded route's next action for a unit assumes where
# that unit is standing, so walking an idle hand anywhere breaks the recording one turn later.
_IDLE_FREE = '''
def kaggriculture_e283_agent(obs):
    action = _E283_LOGIC_AGENT(obs)
    try:
        farm = _farm(obs, _seat(obs))
        tiles = _get(farm, "tiles", []) or []
        positions = [list(_get(farm, "farmer", []) or [])]
        positions += [list(p) for p in (_get(farm, "hands", []) or [])]
        hands = list(action.get("hands") or [])
        while len(hands) < len(positions) - 1:
            hands.append(["PASS"])
        for index, position in enumerate(positions):
            current = action.get("farmer") if index == 0 else hands[index - 1]
            op = str(current[0]).upper() if isinstance(current, list) and current else ""
            if op not in ("", "PASS") or len(position) < 2:
                continue
            x, y = int(position[0]), int(position[1])
            if not (0 <= y < len(tiles)) or not (0 <= x < len(tiles[y])):
                continue
            tile = tiles[y][x]
            if not isinstance(tile, dict):
                continue
            if tile.get("kind") == "PLANT" and not tile.get("watered_today"):
                replacement = ["WATER"]
            elif "animal" in tile and not tile.get("cared_today"):
                replacement = ["CARE"]
            else:
                continue
            if index == 0:
                action["farmer"] = replacement
            else:
                hands[index - 1] = replacement
        if hands:
            action["hands"] = hands
    except Exception:
        import sys as _sysIF, traceback as _tbIF
        print("[idle_free] SWALLOWED EXCEPTION, returning the route action unchanged:",
              file=_sysIF.stderr, flush=True)
        _tbIF.print_exc(file=_sysIF.stderr)
    return action

agent = kaggriculture_e283_agent
'''

_IDLE_WATER = _IDLE_FREE.replace(
    '            elif "animal" in tile and not tile.get("cared_today"):\n'
    '                replacement = ["CARE"]\n', "")
_IDLE_CARE = _IDLE_FREE.replace(
    '            if tile.get("kind") == "PLANT" and not tile.get("watered_today"):\n'
    '                replacement = ["WATER"]\n'
    '            elif "animal" in tile and not tile.get("cared_today"):\n',
    '            if "animal" in tile and not tile.get("cared_today"):\n')

CANDIDATES = {
    "shipped": None,
    "preempt_off": "\n_PREEMPT_ENABLED = False\n",
    "idle_free": _IDLE_FREE,
    "idle_water": _IDLE_WATER,
    "idle_care": _IDLE_CARE,
    # Whole-package swaps, shared with bench_field so both benches score the same builds.
    # Added 2026-08-29 to get a ranking out of the melon-HEAVY bucket, where every local
    # opponent loses 12W-0L and win rate therefore ranks nothing: the handicap curve is
    # the only instrument we have that resolves a saturated bucket.
    "frontier_v156": BF.CANDIDATES["frontier_v156"],
    "boatlee_v14_mel24": BF.CANDIDATES["boatlee_v14_mel24"],
    "v48": BF.CANDIDATES["v48"],
}

DEFAULT_SEEDS = (7000, 7001, 7002, 7003, 1, 2, 3, 5, 7, 11, 16, 19)
DEFAULT_OPPONENTS = ("clone", "heavy_legacy_10c4s")


def build(name, override, workdir):
    if override and override.startswith("file:"):
        path = override[len("file:"):]          # whole foreign agent, used verbatim
        BF.verify_entry_point(path, name)
        return path
    path = os.path.join(workdir, f"{name}.py")
    shutil.copyfile(SHIPPED, path)
    if override:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"\n\n# --- bench_mirror_handicap build: {name} ---\n{override}")
    BF.verify_entry_point(path, name)
    return path


def play(agent_path, opponent_path, seed, seat):
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000,
    }, debug=False)
    agents = ([agent_path, opponent_path] if seat == 0
              else [opponent_path, agent_path])
    env.run(agents)
    m = telemetry.collect_episode_metrics(env, seat, strategy_tag="mirror_handicap",
                                          opponent=os.path.basename(opponent_path))
    ours = m.final_money[f"player{seat}"]
    theirs = m.final_money[f"player{1 - seat}"]
    town = env.steps[-1][0]["observation"].get("town") or {}
    return {
        "seed": seed, "seat": seat, "ours": ours, "theirs": theirs,
        "margin": ours - theirs,
        "plost": m.plants_lost_unwatered, "alost": m.animals_lost_unfed,
        "shops": tuple(town.get("unlocked_shops") or ()),
    }


def win_rate_at(records, handicap):
    """Share of episodes we still win if the opponent is spotted `handicap` dollars."""
    return sum(1 for r in records if r["margin"] > handicap) / len(records)


def calibrated_handicap(records, target=LIVE_MIRROR_WIN_RATE):
    """Smallest handicap whose local win rate drops to or below the live rate.

    Returns None if even the largest probed handicap leaves us above the live rate -- which
    is itself the finding: the local mirror is easier than the live one by more than the
    probe range, so no handicap in range reproduces it.
    """
    margins = sorted((r["margin"] for r in records), reverse=True)
    keep = int(round(target * len(margins)))
    if keep <= 0:
        return margins[0]
    if keep >= len(margins):
        return None
    return margins[keep - 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default=",".join(str(s) for s in DEFAULT_SEEDS))
    ap.add_argument("--opponents", default=",".join(DEFAULT_OPPONENTS))
    ap.add_argument("--cands", default=",".join(CANDIDATES))
    ap.add_argument("--target-rate", type=float, default=LIVE_MIRROR_WIN_RATE,
                    help="live win rate to calibrate h* against; pass "
                         "0.747 for the melon-heavy bucket")
    args = ap.parse_args()

    seeds = [int(s) for s in args.seeds.split(",")]
    opponents = args.opponents.split(",")
    cands = [c for c in args.cands.split(",")]
    for c in cands:
        if c not in CANDIDATES:
            raise SystemExit(f"unknown candidate {c!r}; have {sorted(CANDIDATES)}")

    workdir = tempfile.mkdtemp(prefix="mirror_handicap_")
    paths = {c: build(c, CANDIDATES[c], workdir) for c in cands}
    opp_paths = {}
    for name in opponents:
        bucket, override = BF.LADDER[name]
        if override is None:
            opp_paths[name] = BF.OPPONENT_PATHS[name]
        elif override.startswith("file:"):
            opp_paths[name] = override[len("file:"):]
        else:
            opp_paths[name] = build(f"opp_{name}", override, workdir)

    results = defaultdict(list)
    shop_sigs = defaultdict(set)
    total = len(cands) * len(opponents) * len(seeds) * 2
    done = 0
    for cand in cands:
        for opp in opponents:
            for seed in seeds:
                for seat in (0, 1):
                    rec = play(paths[cand], opp_paths[opp], seed, seat)
                    results[(cand, opp)].append(rec)
                    shop_sigs[(opp, seed, seat)].add(rec["shops"])
                    done += 1
                    if done % 8 == 0:
                        print(f"  {done}/{total}", flush=True)

    intact = sum(1 for v in shop_sigs.values() if len(v) == 1)
    ok = intact == len(shop_sigs)
    print(f"\nshop-draw integrity: {intact}/{len(shop_sigs)} "
          f"({'OK' if ok else 'BROKEN -- this is not a measurement (rule 10)'})")

    print("\n=== HANDICAP CURVE: share of episodes we still win if spotted $h ===")
    head = f"{'opponent':<22}{'candidate':<14}{'n':>4}{'margin':>11}"
    head += "".join(f"{('h=$'+format(h, ',')):>10}" for h in HANDICAPS)
    print(head)
    for opp in opponents:
        for cand in cands:
            rs = results[(cand, opp)]
            row = (f"{opp:<22}{cand:<14}{len(rs):>4}"
                   f"{statistics.mean(r['margin'] for r in rs):>11,.0f}")
            row += "".join(f"{100 * win_rate_at(rs, h):>9.1f}%" for h in HANDICAPS)
            print(row)

    print(f"\n=== CALIBRATION against a live win rate of "
          f"{100 * args.target_rate:.1f}% ===")
    for opp in opponents:
        rs = results[("shipped", opp)] if "shipped" in cands else results[(cands[0], opp)]
        h = calibrated_handicap(rs, args.target_rate)
        if h is None:
            print(f"  {opp:<22} no handicap in range reproduces the live rate "
                  f"(worst local margin {min(r['margin'] for r in rs):,.0f})")
        else:
            print(f"  {opp:<22} h* = ${h:,.0f}  -- spot the local mirror this much and our "
                  f"win rate matches live")

    print("\n=== PREEMPTION'S MARGINAL VALUE (the rule-6 check) ===")
    if "shipped" in cands and "preempt_off" in cands:
        for opp in opponents:
            on = results[("shipped", opp)]
            off = results[("preempt_off", opp)]
            d = (statistics.mean(r["margin"] for r in on)
                 - statistics.mean(r["margin"] for r in off))
            won = sum(1 for r in on if r["margin"] > 0)
            woff = sum(1 for r in off if r["margin"] > 0)
            print(f"  {opp:<22} margin delta {d:>+11,.0f}   "
                  f"win rate {100 * won / len(on):.1f}% ON vs {100 * woff / len(off):.1f}% OFF")
        print("  README claims 16.7% -> 87.5% for this switch (combined with the "
              "rescue-hire removal).")
    else:
        print("  (needs both `shipped` and `preempt_off`)")

    print("\n=== PER-SEED MARGINS (paired: the only difference is the candidate) ===")
    for opp in opponents:
        print(f"  {opp}")
        print(f"    {'seed/seat':<12}" + "".join(f"{c:>14}" for c in cands)
              + f"{'delta':>12}")
        keys = [(r["seed"], r["seat"]) for r in results[(cands[0], opp)]]
        for key in keys:
            vals = []
            for cand in cands:
                rec = next(r for r in results[(cand, opp)]
                           if (r["seed"], r["seat"]) == key)
                vals.append(rec["margin"])
            delta = vals[0] - vals[-1] if len(vals) > 1 else 0
            print(f"    {f'{key[0]}/{key[1]}':<12}"
                  + "".join(f"{v:>14,.0f}" for v in vals)
                  + f"{delta:>12,.0f}")

    print("\n=== HEALTH ===")
    for opp in opponents:
        for cand in cands:
            rs = results[(cand, opp)]
            print(f"  {opp:<22}{cand:<14}plost {sum(r['plost'] for r in rs):>5}"
                  f"   alost {sum(r['alost'] for r in rs):>4}")

    BF.warn_if_could_not_vary(results, cands, opponents)


if __name__ == "__main__":
    main()
