#!/usr/bin/env python3
"""W-1 of step 10: a ladder that can actually see the melon RPS cycle.

WHY THIS EXISTS. The route-table upgrade shipped on 16W-0L self-play and a 100% win rate
against every ladder opponent, then scored 1279.7 live. That measurement was not
mis-run -- it was structurally unable to detect the failure, for two reasons this bench
fixes directly:

  1. SATURATION. We beat four ladder opponents by $18k-21k, so win rate pegged at 100%
     and the -$2,132..-$2,965 margin regressions that WERE recorded got dismissed as
     "margin buys nothing once the game is won". The live melon-heavy population sits at
     +$594 mean margin -- a coin flip -- where that same -$2,500 flips about a fifth of
     the games. FIX: a PARITY GATE. Any opponent whose mean margin exceeds +/-$10k is
     reported UNINFORMATIVE and excluded from the headline.

  2. ONE CELL OF AN RPS MATRIX. `clone` and `baseline` are our own route family, so
     self-play measured "does the new build beat the old one" -- rock beats scissors --
     and shipped it into a field that is 72% paper. FIX: opponents are TAGGED by melon
     bucket and every row reports per-bucket win rate; the headline is a
     COMPOSITION-WEIGHTED average at the live field mix, never a pooled number. Section
     2 of the post-mortem shows the pooled number inverts the correct conclusion.

VALIDATION GATE (CLAUDE.md rule 6). `--validate` runs both shipped generations and
compares per-bucket win rates against the live measurements. A bench that cannot
reproduce a KNOWN result must not be trusted on an unknown one.

    ./.venv/Scripts/python.exe docs/research/bench_field.py --validate --seeds 6
    ./.venv/Scripts/python.exe docs/research/bench_field.py --candidates gen_old,gen_new

RNG NOTE: every table swap changes tile occupancy, so this bench ALWAYS runs RNG-matched
(`bench_rng_matched.py`) and always prints the shop-draw integrity line. A run whose
integrity is below 100% is not a measurement (CLAUDE.md rule 10's measurement corollary).
"""
from __future__ import annotations

import argparse
import os
import shutil
import statistics
import sys
import tempfile
from collections import Counter, defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "docs", "research"))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- use .venv/Scripts/python.exe")

from bench_strategy_1327 import SHIPPED, OPPONENT_PATHS, DEFAULT_SEEDS  # noqa: E402
from agent import telemetry  # noqa: E402

TABLE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "route_tables")

# Live field composition, from docs/analyzes/rps-cycle-and-the-55784274-drop-2026-08-26.md.
# Two arms because composition tracks our own rating: melon-heavy is the low band we are
# in now, melon-light is the top band a revert would climb back into.
FIELD_MIX = {
    "current band (rating ~1280-1700)": {"heavy": 0.722, "light": 0.222},
    "top band (rating ~1700+)": {"heavy": 0.375, "light": 0.625},
}

# Live per-bucket win rates, for the --validate gate.
LIVE_RATES = {
    "gen_old": {"heavy": 0.620, "light": 0.379},   # 55727292, the largest clean sample
    "gen_new": {"heavy": 0.410, "light": 0.500},   # 55784274
}

PARITY_LIMIT = 10_000     # |mean margin| above this makes an opponent uninformative

# A margin gate alone is NOT enough, measured 2026-08-26: the first validation run had
# `gen_old` beating `heavy_legacy_10c4s` 8W-0L on a mean margin of +$1,685 and `clone`
# 8W-0L on +$1,735 -- both comfortably inside PARITY_LIMIT, both carrying zero
# information. Low MARGIN is not low VARIANCE: two deterministic route executors on the
# same seed produce a small, utterly reliable gap. An opponent is only informative if
# somebody actually loses to it sometimes.
WIN_RATE_BAND = (0.15, 0.85)

_ORIGINAL_SPAWN_WEEDS = kg._spawn_weeds


def _spawn_weeds_rng_matched(farm, board_size, weed_chance, rng):
    """Constant draw count regardless of occupancy -- see bench_rng_matched.py."""
    for y in range(board_size):
        for x in range(board_size):
            roll = rng.random()
            if farm["tiles"][y][x] is None and roll < weed_chance:
                farm["tiles"][y][x] = {"kind": "WEED"}


def _blob(name):
    """Raw b85 payload for a table, verbatim -- never decoded and re-encoded."""
    with open(os.path.join(TABLE_DIR, f"{name}.b85"), encoding="utf-8") as fh:
        return fh.read().strip()


def _override(low_expr, high_expr):
    """Text appended to a copy of the agent to swap its two action tables.

    Assigns ONLY to names that already exist at module level. `get_last_callable` picks
    the LAST callable in the exec namespace, and introducing any new top-level name
    appends a key -- if its value were callable it would silently hijack the entry
    point. Rebinding an existing key does not move it. No temporaries, for that reason.
    """
    return (f"_E279_LOW_ACTIONS = {low_expr}\n"
            f"_E279_HIGH_ACTIONS = {high_expr}\n")


def _decode(name):
    return (f"json.loads(zlib.decompress(base64.b85decode('{_blob(name)}')))")


# --- candidate builds we are choosing between -------------------------------------
# gen_old is the EXACT pair shipped before 2026-08-26: LOW was the 3094 notebook's own
# `_ACTIONS` (verified byte-identical in the current file, so it is referenced directly
# rather than re-embedded), HIGH was the Kawashigi table recovered from git.
# NOTE: the route-DNA doc called our old LOW `_LEGACY_ACTIONS_10C4S_3Q`; hashing shows
# they are DIFFERENT tables that merely share a profile (melon 20 / strawberry 34).
CANDIDATES = {
    "gen_new": "",                                    # currently shipped, melon-12
    "gen_old": _override("_ACTIONS", _decode("prev_shipped_high")),
    # Mixed pairs, so the LOW and HIGH decisions can be separated rather than assumed
    # to move together.
    "old_low_new_high": _override("_ACTIONS", _decode("_ACTIONS_6C12S_4Q_FIRST_YARN")),
    "new_low_old_high": _override(_decode("_ACTIONS_10C4S_3Q"),
                                  _decode("prev_shipped_high")),
    # A current-generation HIGH that is still melon-20 -- the only table in the family
    # that is both current-build and melon-heavy.
    "new_low_second_yarn": _override(_decode("_ACTIONS_10C4S_3Q"),
                                     _decode("_ACTIONS_6C12S_4Q_SECOND_YARN")),
    # A fully coherent all-LEGACY pair from one notebook generation, melon-20 in both
    # arms. `gen_old` is itself cross-source (3094-base LOW + Kawashigi HIGH) and merely
    # happens to work; this is the internally-derived alternative to it.
    "legacy_pair": _override(_decode("_LEGACY_ACTIONS_10C4S_3Q"),
                             _decode("_LEGACY_ACTIONS_6C12S_4Q_SECOND_YARN")),
    # boatlee V16-RC5, melon 19 / strawberry 37 / wheat 143 -- the profile the live
    # melon-HEAVY population actually runs (identified 2026-08-27 by matching the
    # recorded field opponents' profile against every table on disk). A SINGLE route,
    # so it is run in both arms: the field opponents carrying it are single-route too,
    # and splitting it across a LOW/HIGH pair it was not derived for is precisely the
    # handoff-joint failure that measured -$49,900 (CLAUDE.md rule 10).
    "boatlee_v16rc5": _override(_decode("BOATLEE_V16RC5"), _decode("BOATLEE_V16RC5")),
    # --- 2026-08-29 batch. `scan_all_routes.py` over a refreshed corpus found 12 distinct
    # tables where the 2026-08-27 sweep had called the inventory closed at 9; that verdict
    # described what had been downloaded, not what exists.
    #
    # `boatlee_v14_mel24` is the package `loss-anatomy-2026-08-28.md` §3/§7 specified and
    # said no table of ours carried: **melon 24 (a flood) AND strawberry 42** in one route.
    # From boatlee's V14, also published verbatim by anasriaz and romanrozen. A SINGLE
    # route with no LOW/HIGH companion, so it runs in BOTH arms -- splitting it across a
    # pair it was not derived for is the handoff-joint failure that measured -$49,900
    # (CLAUDE.md rule 10, and the reason `boatlee_v16rc5` above is arranged the same way).
    "boatlee_v14_mel24": _override(_decode("BOATLEE_V14_MEL24_STR42"),
                                   _decode("BOATLEE_V14_MEL24_STR42")),
    # evelyn3976's Frontier V156: a genuine coherent LOW+HIGH pair from one notebook
    # (`_ACTIONS` + `_YARN_SECOND_ACTIONS`), melon 11 / strawberry 41 / carrot 20 -- the
    # only family in the whole inventory that plants carrot at scale.
    "frontier_v156": _override(_decode("FRONTIER_V156_LOW"),
                               _decode("FRONTIER_V156_HIGH")),
    # kaitofukami v48, adopted WHOLE: six routes behind `v48.fast_route_router`, which is
    # part of the package and therefore comes with it (rule 10). Pristine -- byte-identical
    # to the notebook's own asserted sha256 dadee25a9840...; see agent_v48/README.md.
    "v48": "file:" + os.path.join(REPO, "agent_v48", "main.py"),
}

# --- the ladder: coherent LOW+HIGH pairs, tagged by melon bucket -------------------
# Every opponent is a whole package from the same route family (CLAUDE.md rule 10) --
# no hand-mixed acreage. Buckets use the live boundary: >=19 melon plantings is HEAVY,
# <=12 is light. Table acreages verified by docs/research/profile_route_tables.py.
LADDER = {
    "heavy_legacy_10c4s": ("heavy", _override(
        _decode("_LEGACY_ACTIONS_10C4S_3Q"),
        _decode("_LEGACY_ACTIONS_6C12S_4Q_SECOND_YARN"))),
    "heavy_legacy_8c6s": ("heavy", _override(
        _decode("_LEGACY_ACTIONS_8C6S_3Q"),
        _decode("_LEGACY_ACTIONS_6C12S_4Q_SECOND_YARN"))),
    "heavy_legacy_6c8s": ("heavy", _override(
        _decode("_LEGACY_ACTIONS_6C8S_3Q"),
        _decode("_LEGACY_ACTIONS_6C12S_4Q_SECOND_YARN"))),
    "light_current_10c4s": ("light", _override(
        _decode("_ACTIONS_10C4S_3Q"), _decode("_ACTIONS_6C12S_4Q_FIRST_YARN"))),
    "light_current_8c6s": ("light", _override(
        _decode("_ACTIONS_8C6S_3Q"), _decode("_ACTIONS_6C12S_4Q_FIRST_YARN"))),
    "light_current_6c8s": ("light", _override(
        _decode("_ACTIONS_6C8S_3Q"), _decode("_ACTIONS_6C12S_4Q_FIRST_YARN"))),
    # The raw public notebook, melon-20: a real third-party build rather than one we
    # assembled, kept as an external check on the assembled heavy opponents.
    "clone": ("heavy", None),
    # The reference-agents dataset, used ONLY as benchmark opponents and never as a
    # source of shipped behaviour (agent_route/README.md "Rules basis"). Profiled at
    # melon 21-26 by profile_local_opponents.py, so they belong in the heavy bucket --
    # they are here to test whether ANY melon-heavy opponent available to us can
    # discriminate between our candidates, since the family's own legacy tables cannot.
    # `rancher_rita` is deliberately absent: 0 melon, $11.7k bank, coupling 0.16.
    "broker_bea": ("heavy", None),
    "closer_cleo": ("heavy", None),
    "ledger_lena": ("heavy", None),
    "slotter_silas": ("heavy", None),
}

# Recorded live opponents, replayed verbatim (docs/research/build_field_opponents.py).
# Added because NOTHING above discriminates in the melon-heavy bucket: the family's own
# legacy tables lose 8W-0L to both candidates and the four reference agents lose at
# $20k-26k. These are the actual field population -- melon 19 / strawberry 37 / wheat
# 143, a route none of our tables carry. Benchmark opponents only, never shipped.
FIELD_OPPONENT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                  "field_opponents")
for _name in sorted(os.listdir(FIELD_OPPONENT_DIR)) if os.path.isdir(FIELD_OPPONENT_DIR) else []:
    if _name.startswith("field_") and _name.endswith(".py"):
        LADDER[_name[:-3]] = ("heavy", f"file:{os.path.join(FIELD_OPPONENT_DIR, _name)}")


def build(name, override, workdir):
    """Write a build of the shipped agent with its tables swapped; return its path.

    A `file:` override is a WHOLE FOREIGN AGENT rather than a table swap -- used for
    adopted packages that carry their own router (v48), where rule 10 says the package is
    replaced entire, selector included. Such a build is used verbatim: copying it would
    only create a chance to modify it.
    """
    if override and override.startswith("file:"):
        return override[len("file:"):]
    path = os.path.join(workdir, f"{name}.py")
    shutil.copyfile(SHIPPED, path)
    if override:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"\n\n# --- bench_field build: {name} ---\n{override}")
    return path


# Foreign adopted packages have their own entry-point name; the check still has to run,
# it just cannot assume ours. Anything not listed here is expected to be a build of
# `agent_route/main.py` and must still resolve to its entry point.
FOREIGN_ENTRY_POINTS = {"v48": "_kaggle_submission_entrypoint"}


def verify_entry_point(path, name):
    """Fail loudly if a build's entry point moved -- a silent hijack reads as a result."""
    from kaggle_environments.agent import get_last_callable
    with open(path, encoding="utf-8") as fh:
        source = fh.read()
    fn = get_last_callable(source)
    expected = FOREIGN_ENTRY_POINTS.get(name, "kaggriculture_e283_agent")
    if getattr(fn, "__name__", "") != expected:
        raise SystemExit(f"{name}: entry point is {getattr(fn,'__name__','?')!r}, "
                         f"expected {expected}")


def play(agent_path, opponent_path, seed, seat):
    """One episode; returns our bank, theirs, margin, health, and the shop signature."""
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000,
    }, debug=False)
    agents = ([agent_path, opponent_path] if seat == 0
              else [opponent_path, agent_path])
    env.run(agents)
    m = telemetry.collect_episode_metrics(env, seat, strategy_tag="field",
                                          opponent=os.path.basename(opponent_path))
    ours = m.final_money[f"player{seat}"]
    theirs = m.final_money[f"player{1 - seat}"]
    town = env.steps[-1][0]["observation"].get("town") or {}
    return {
        "ours": ours, "theirs": theirs, "margin": ours - theirs,
        "plost": m.plants_lost_unwatered, "alost": m.animals_lost_unfed,
        "shops": tuple(town.get("unlocked_shops") or ()),
    }


def run(candidates, opponents, seeds, workdir):
    """-> results[(candidate, opponent)] = [record...], plus shop signatures per (seed, seat)."""
    paths = {}
    for name in candidates:
        paths[name] = build(name, CANDIDATES[name], workdir)
        verify_entry_point(paths[name], name)
    opp_paths = {}
    for name in opponents:
        bucket, override = LADDER[name]
        if override is None:
            opp_paths[name] = OPPONENT_PATHS[name]
        elif override.startswith("file:"):
            opp_paths[name] = override[len("file:"):]     # recorded field opponent
        else:
            opp_paths[name] = build(f"opp_{name}", override, workdir)
            verify_entry_point(opp_paths[name], f"opp_{name}")

    results = defaultdict(list)
    shop_sigs = defaultdict(set)
    total = len(candidates) * len(opponents) * len(seeds) * 2
    done = 0
    for cand in candidates:
        for opp in opponents:
            for seed in seeds:
                for seat in (0, 1):
                    rec = play(paths[cand], opp_paths[opp], seed, seat)
                    results[(cand, opp)].append(rec)
                    shop_sigs[(opp, seed, seat)].add(rec["shops"])
                    done += 1
                    if done % 10 == 0:
                        print(f"  {done}/{total}", flush=True)
    return results, shop_sigs


def summarise(records):
    n = len(records)
    return {
        "n": n,
        "W": sum(1 for r in records if r["margin"] > 0),
        "L": sum(1 for r in records if r["margin"] < 0),
        "T": sum(1 for r in records if r["margin"] == 0),
        "margin": statistics.mean(r["margin"] for r in records),
        "ours": statistics.mean(r["ours"] for r in records),
        "theirs": statistics.mean(r["theirs"] for r in records),
        "plost": sum(r["plost"] for r in records),
        "alost": sum(r["alost"] for r in records),
    }


def is_family(opponent):
    """True if this opponent is built from OUR OWN route family.

    The distinction is not cosmetic. Measured 2026-08-26 on the melon-heavy bucket:
    against our own family `gen_new` shows the better margin 4/4; against nine external
    opponents `gen_old` shows the better margin 9/9 -- and live, `gen_old` wins that
    bucket 62.0% to 41.0%. **Opponent provenance decides the SIGN of the answer.** This
    is precisely how 55784274 shipped: the decision rested on self-play plus `clone`
    (both family), while four external reference agents all pointed the other way and
    were dismissed as "margin buys nothing once the game is won".
    """
    override = LADDER[opponent][1]
    if opponent == "clone":
        return True                      # the notebook our own agent was adopted from
    return bool(override) and not override.startswith("file:")


def warn_if_could_not_vary(results, candidates, opponents):
    """Flag candidate pairs whose episodes came out byte-identical.

    CLAUDE.md rule 6: a measurement that COULD NOT have varied is not a measurement of
    the question asked. This caught a real one on 2026-08-26 -- a five-candidate run
    carrying three different HIGH tables produced results in exactly two groups, split
    purely by LOW table, because seeds 7000/7001/7002 all latch the LOW expert and the
    HIGH tables were never read. Reported here so the next such run cannot be mistaken
    for evidence about HIGH.
    """
    signature = {}
    for cand in candidates:
        signature[cand] = tuple(round(r["margin"], 2)
                                for opp in opponents for r in results[(cand, opp)])
    groups = {}
    for cand, sig in signature.items():
        groups.setdefault(sig, []).append(cand)
    collisions = [g for g in groups.values() if len(g) > 1]
    if not collisions:
        return
    print("\n*** WARNING -- these candidates produced IDENTICAL episodes: ***")
    for group in collisions:
        print(f"    {', '.join(group)}")
    print("    Whatever differs between them was never exercised on these seeds, so")
    print("    this run says NOTHING about it (rule 6). If they differ only in the HIGH")
    print("    table, re-run on seeds that latch HIGH: 7003, 11, 16.")


def rank_by_margin(results, candidates, opponents):
    """Rank candidates on mean margin, reported separately by opponent provenance."""
    family = [o for o in opponents if is_family(o)]
    external = [o for o in opponents if not is_family(o)]
    for label, group in (("OUR OWN FAMILY (not predictive -- see is_family)", family),
                         ("EXTERNAL opponents (the signal that matches live)", external)):
        if not group:
            continue
        print(f"\n=== mean margin vs {label} ===")
        print(f"{'candidate':22s} {'mean margin':>13s} {'worst':>13s} {'n':>5s}")
        ranked = []
        for cand in candidates:
            recs = [r for o in group for r in results[(cand, o)]]
            mean = statistics.mean(r["margin"] for r in recs)
            ranked.append((mean, cand, min(r["margin"] for r in recs), len(recs)))
        for mean, cand, worst, n in sorted(ranked, reverse=True):
            print(f"{cand:22s} {mean:>+13,.0f} {worst:>+13,.0f} {n:>5d}")
        if group is external and len(candidates) > 1:
            best = max(ranked)[1]
            print(f"  -> best against external opponents: {best}")
    if family and external:
        print("\n  If these two orderings disagree, the EXTERNAL one is the one that has")
        print("  ever matched a live result. Do not average them.")


def report(results, candidates, opponents, shop_sigs, seeds):
    # Integrity first -- an un-matched RNG stream invalidates every number below it.
    warn_if_could_not_vary(results, candidates, opponents)

    identical = sum(1 for v in shop_sigs.values() if len(v) == 1)
    print(f"\nshop-draw integrity: {identical}/{len(shop_sigs)} "
          f"({100*identical/max(1,len(shop_sigs)):.0f}%) "
          f"{'OK' if identical == len(shop_sigs) else '*** NOT A MEASUREMENT ***'}")

    lo, hi = WIN_RATE_BAND
    print(f"\n=== per-opponent (gates: |margin| <= ${PARITY_LIMIT:,}, "
          f"win rate inside {100*lo:.0f}-{100*hi:.0f}%) ===")
    print(f"{'candidate':22s} {'opponent':22s} {'bucket':7s} {'record':>10s} "
          f"{'winrate':>8s} {'margin':>11s}  gate")
    margin_ok = {}
    win_rates = {}
    for cand in candidates:
        for opp in opponents:
            s = summarise(results[(cand, opp)])
            wr = s["W"] / s["n"]
            margin_ok.setdefault(opp, []).append(abs(s["margin"]) <= PARITY_LIMIT)
            win_rates.setdefault(opp, []).append(wr)
            flag = ("ok" if abs(s["margin"]) <= PARITY_LIMIT else "margin")
            record = f"{s['W']}W-{s['L']}L-{s['T']}T"
            print(f"{cand:22s} {opp:22s} {LADDER[opp][0]:7s} {record:>10s} "
                  f"{100*wr:>7.1f}% {s['margin']:>+11,.0f}  {flag}")

    # An opponent is informative only if it is inside BOTH gates. The win-rate gate is
    # the one that matters most here: an opponent every candidate beats 100% of the time
    # ranks nothing, however small the margin.
    informative, dropped = [], {}
    for opp in opponents:
        if not all(margin_ok[opp]):
            dropped[opp] = "saturated by margin"
        elif all(w >= hi for w in win_rates[opp]):
            dropped[opp] = f"every candidate wins >= {100*hi:.0f}% -- ranks nothing"
        elif all(w <= lo for w in win_rates[opp]):
            dropped[opp] = f"every candidate wins <= {100*lo:.0f}% -- ranks nothing"
        else:
            informative.append(opp)
    for opp, why in dropped.items():
        print(f"  dropped: {opp:24s} ({why})")

    # Win rate saturates against EVERY opponent available to us -- measured 2026-08-26
    # across three independent families (our legacy tables, the four reference agents,
    # five recorded live opponents). Rather than bail out, fall back to margin ranking,
    # which IS informative -- but only against EXTERNAL opponents. See rank_by_margin.
    if not informative:
        print("\n*** win rate is saturated against every opponent: it ranks nothing. ***")
        print("    Falling back to margin ranking (weaker signal -- read the caveat).")
        rank_by_margin(results, candidates, opponents)
        return



    print(f"\n=== per-bucket win rate, informative opponents only ({len(informative)}) ===")
    per_bucket = {}
    print(f"{'candidate':22s} {'vs HEAVY':>16s} {'vs light':>16s}")
    for cand in candidates:
        cells = {}
        for bucket in ("heavy", "light"):
            recs = [r for o in informative if LADDER[o][0] == bucket
                    for r in results[(cand, o)]]
            if recs:
                cells[bucket] = (sum(1 for r in recs if r["margin"] > 0) / len(recs),
                                 len(recs))
        per_bucket[cand] = cells
        def fmt(b):
            if b not in cells:
                return "-"
            return f"{100*cells[b][0]:>5.1f}% (n={cells[b][1]:>3d})"
        print(f"{cand:22s} {fmt('heavy'):>16s} {fmt('light'):>16s}")

    # A composition-weighted headline is only meaningful if BOTH buckets discriminate.
    # If one bucket ranks every candidate identically, the headline is decided entirely
    # by the other bucket while looking like it accounts for the field -- which is a
    # dressed-up version of the exact error that shipped 55784274.
    missing = [b for b in ("heavy", "light")
               if not any(b == LADDER[o][0] for o in informative)]
    flat = [b for b in ("heavy", "light")
            if b not in missing
            and len({round(per_bucket[c][b][0], 3) for c in candidates
                     if b in per_bucket.get(c, {})}) == 1]
    if missing or flat:
        print("\n=== composition-weighted headline: SUPPRESSED ===")
        for b in missing:
            print(f"  no informative opponent in the '{b}' bucket")
        for b in flat:
            print(f"  the '{b}' bucket ranks every candidate identically "
                  f"-- it discriminates nothing")
        print("  A weighted number here would be set by the other bucket alone while")
        print("  appearing to account for the whole field. Not reported.")
    else:
        print("\n=== composition-weighted headline (the number a submission actually asks) ===")
        for label, mix in FIELD_MIX.items():
            line = f"{label:34s}"
            for cand in candidates:
                cells = per_bucket[cand]
                ev = (mix["heavy"] * cells["heavy"][0] + mix["light"] * cells["light"][0])
                ev /= (mix["heavy"] + mix["light"])
                line += f"  {cand}: {100*ev:>5.1f}%"
            print(line)
    return per_bucket


def validate(per_bucket):
    """Rule 6 gate: can this bench reproduce the two live results we already know?"""
    print("\n=== VALIDATION vs live per-bucket rates (CLAUDE.md rule 6) ===")
    print(f"{'build':12s} {'bucket':8s} {'bench':>8s} {'live':>8s} {'delta':>8s}  verdict")
    worst = 0.0
    for cand, live in LIVE_RATES.items():
        cells = per_bucket.get(cand, {})
        for bucket, live_rate in live.items():
            if bucket not in cells:
                print(f"{cand:12s} {bucket:8s} {'-':>8s} {100*live_rate:>7.1f}%  no data")
                continue
            bench_rate = cells[bucket][0]
            delta = bench_rate - live_rate
            worst = max(worst, abs(delta))
            print(f"{cand:12s} {bucket:8s} {100*bench_rate:>7.1f}% {100*live_rate:>7.1f}% "
                  f"{100*delta:>+7.1f}pp  {'ok' if abs(delta) <= 0.10 else 'OUT OF BAND'}")
    print(f"\nworst deviation {100*worst:.1f}pp -- gate is 10pp.")
    if worst > 0.10:
        print("*** BENCH NOT VALIDATED. It does not reproduce a result we already know,")
        print("    so it must not be used to decide an unknown one. Do not ship on it. ***")
    else:
        print("Bench reproduces both known live results within the gate.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--candidates", default="gen_old,gen_new")
    p.add_argument("--opponents", default=",".join(LADDER))
    p.add_argument("--seeds", type=int, default=4)
    p.add_argument("--seed-list", default=None,
                   help="explicit comma-separated seeds. Seeds 7003,11,16 latch the "
                        "HIGH expert; 7000,7001,7002 all latch LOW, so a HIGH-table "
                        "comparison run on the defaults measures nothing.")
    p.add_argument("--validate", action="store_true",
                   help="run both shipped generations and check against live rates")
    args = p.parse_args()

    candidates = (["gen_old", "gen_new"] if args.validate
                  else [c.strip() for c in args.candidates.split(",") if c.strip()])
    opponents = [o.strip() for o in args.opponents.split(",") if o.strip()]
    for c in candidates:
        if c not in CANDIDATES:
            raise SystemExit(f"unknown candidate {c!r}; have {sorted(CANDIDATES)}")
    for o in opponents:
        if o not in LADDER:
            raise SystemExit(f"unknown opponent {o!r}; have {sorted(LADDER)}")
    seeds = (tuple(int(x) for x in args.seed_list.split(",") if x.strip())
             if args.seed_list else DEFAULT_SEEDS[:args.seeds])

    print(f"candidates: {candidates}")
    print(f"opponents:  {opponents}")
    print(f"seeds:      {seeds}  (x2 seats)")
    print(f"episodes:   {len(candidates)*len(opponents)*len(seeds)*2}")

    kg._spawn_weeds = _spawn_weeds_rng_matched      # always: table swaps move occupancy
    workdir = tempfile.mkdtemp(prefix="bench_field_")
    try:
        results, shop_sigs = run(candidates, opponents, seeds, workdir)
        per_bucket = report(results, candidates, opponents, shop_sigs, seeds)
        if args.validate and per_bucket:
            validate(per_bucket)
    finally:
        kg._spawn_weeds = _ORIGINAL_SPAWN_WEEDS
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
