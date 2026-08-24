#!/usr/bin/env python3
"""Score agent_route variants on head-to-head WIN RATE under the live engine, 1.32.7.

Two things make this different from every benchmark this project already has, and both
come from `docs/replay-analyze-55680246/findings.md`:

  1. **It runs on 1.32.7**, the engine the live games actually use. Every prior local
     number was taken on 1.32.6, whose market model prices CARROT/TOMATO/EGG on
     different curves (the `hinge` change). Point `PYTHONPATH` at a 1.32.7 tree; the
     script refuses to run otherwise rather than silently reporting a 1.32.6 result.

  2. **The clone is a first-class opponent.** Live replays show six teams submitting the
     byte-identical public notebook, and we go 0W-7L against them -- the single most
     completely attributed loss cause we have. The reference ladder cannot see that,
     because none of its tiers is a clone of us.

Variants are built by appending constant overrides to a copy of the shipped agent.
Python resolves module globals at call time, so an override at the end of the file
changes behaviour without touching the shipped logic -- and the shipped file is never
modified.

    PYTHONPATH=<1.32.7 tree> .venv/Scripts/python.exe docs/research/bench_strategy_1327.py
    ... --variants baseline,no_low_rescue --opponents clone,closer_cleo --seeds 8
"""
from __future__ import annotations

import argparse
import os
import shutil
import statistics
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit(
        "engine is NOT 1.32.7 (no HINGE_GAIN). This benchmark exists specifically to\n"
        "measure under the live engine -- running it on 1.32.6 would reproduce exactly\n"
        "the mismeasurement findings.md section 0.1 documents. Set PYTHONPATH to a\n"
        "1.32.7 kaggle_environments tree."
    )

from agent import telemetry  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHIPPED = os.path.join(REPO, "agent_route", "main.py")
REF = os.path.join(REPO, "data", "external", "reference-agents")
# The raw public notebook we derived from -- the live field's clone opponent.
CLONE = os.path.join(REPO, "scratch", "ext", "decoded", "main_3094.py")

# Each variant is a block of module-global overrides appended to a copy of the shipped
# agent. Keep them minimal and declarative: anything needing real logic belongs in a
# proper implementation, not in a benchmark harness.
VARIANTS = {
    "baseline": "",
    # findings.md section 2: the two LOW rescue hires cost exactly fib(9)+fib(13)=$267
    # and we lose 4 live games by <= that, 0W-7L against clones.
    "no_low_rescue": "_LOW_RESCUE_HIRES = {}\n_W1_RESCUES = ()\n",
    # The same question one tier up: HIGH carries a +20 hire gap.
    "no_high_rescue": ("_HIGH_RESCUE_HIRES = {}\n_HIGH_RESCUES = ()\n"
                       "_HIGH_FEED_RESCUES = ()\n_HIGH_RESCUE_EXTRA_ORDERS = {}\n"),
    "no_rescue_all": ("_LOW_RESCUE_HIRES = {}\n_W1_RESCUES = ()\n"
                      "_HIGH_RESCUE_HIRES = {}\n_HIGH_RESCUES = ()\n"
                      "_HIGH_FEED_RESCUES = ()\n_HIGH_RESCUE_EXTRA_ORDERS = {}\n"),
    # W-4 measured this as inert -- but only against opponents that were never clones.
    # The live field contains six.
    "preempt_on": "_PREEMPT_ENABLED = True\n",
    "preempt_on_no_low": ("_PREEMPT_ENABLED = True\n"
                          "_LOW_RESCUE_HIRES = {}\n_W1_RESCUES = ()\n"),
    # Cost removal only reaches a tie against a clone; preemption is the one measured
    # mechanism that produces a positive edge. This is the combination.
    "preempt_no_rescue": ("_PREEMPT_ENABLED = True\n"
                          "_LOW_RESCUE_HIRES = {}\n_W1_RESCUES = ()\n"
                          "_HIGH_RESCUE_HIRES = {}\n_HIGH_RESCUES = ()\n"
                          "_HIGH_FEED_RESCUES = ()\n_HIGH_RESCUE_EXTRA_ORDERS = {}\n"),
    # W-5 follow-up: `_v17_md_counter` already exists in the shipped file and already
    # front-runs STRAWBERRY/MILK/MELON/WOOL using real shed stock -- but it is gated on
    # a narrow "MD family" archetype (cow-heavy builds) and its targets come from a
    # STATIC recorded market table (`_V17_MD_MARKETS`), not the live opponent's actual
    # tile state. This redefines it in place: same shed-stock/order-budget mechanics,
    # but the archetype gate is removed and targets come from live-observed opponent
    # STRAWBERRY/SHEEP tile `yield_units` -- a same-position, same-product drop to
    # exactly 0 is an unambiguous HARVEST event (yield_units only ever rises via
    # production or resets to exactly 0 via HARVEST; never decays gradually -- verified
    # against kaggriculture.py's `_apply_unit_action`/`_daily_refresh_plants`). Scoped to
    # STRAWBERRY/WOOL specifically because W-5 measured we already lead MELON by +2.03
    # days and are ~even on MILK, but LAG strawberry (-0.72d) and wool (-0.77d) --
    # exactly the two products the field out-earns us on.
    "ripe_preempt": (
        "_PREEMPT_ENABLED = True\n"
        "_LOW_RESCUE_HIRES = {}\n_W1_RESCUES = ()\n"
        "_HIGH_RESCUE_HIRES = {}\n_HIGH_RESCUES = ()\n"
        "_HIGH_FEED_RESCUES = ()\n_HIGH_RESCUE_EXTRA_ORDERS = {}\n"
        + open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "w5_ripe_variant_override.txt"), encoding="utf-8").read()
    ),
    # Same mechanism, gated to skip when `_clone_distance` is already small (<=
    # `_PREEMPT_MAX_CLONE_DISTANCE`) -- against a real clone there is no timing
    # asymmetry to capture (their harvest fires at ~the same turn as ours), so the
    # ungated version above only adds noise on top of `_preempt_shift`'s own,
    # already-tuned, distance-gated mechanism there. Mutually exclusive by construction.
    # SUPERSEDED by "ripe_additive" below: the clone regression turned out to be caused
    # by fully replacing `_v17_md_counter`'s body (discarding its OLD static-table/
    # archetype-gated logic, which fires on 560/720 steps against the literal clone and
    # was doing real, previously-uncredited work there), not by gate/order-budget
    # collision with `_preempt_shift`. Kept only as a record of the ruled-out hypothesis.
    "ripe_preempt_gated": (
        "_PREEMPT_ENABLED = True\n"
        "_LOW_RESCUE_HIRES = {}\n_W1_RESCUES = ()\n"
        "_HIGH_RESCUE_HIRES = {}\n_HIGH_RESCUES = ()\n"
        "_HIGH_FEED_RESCUES = ()\n_HIGH_RESCUE_EXTRA_ORDERS = {}\n"
        + open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "w5_ripe_variant_override_gated.txt"), encoding="utf-8").read()
    ),
    # Correct version: preserves `_v17_md_counter`'s ENTIRE original body (nested as
    # `_orig(action)`, called first) and runs the live-ripeness logic ADDITIVELY on top
    # of whatever it produced, instead of replacing it. No clone-distance gate needed --
    # the original archetype/static-table mechanism now handles the clone matchup on its
    # own exactly as it does in the shipped baseline; the new logic only adds further
    # STRAWBERRY/WOOL sells the original didn't already claim (`existing_quantity`
    # dedup), within the same 10-order/shed-stock budget.
    "ripe_additive": (
        "_PREEMPT_ENABLED = True\n"
        "_LOW_RESCUE_HIRES = {}\n_W1_RESCUES = ()\n"
        "_HIGH_RESCUE_HIRES = {}\n_HIGH_RESCUES = ()\n"
        "_HIGH_FEED_RESCUES = ()\n_HIGH_RESCUE_EXTRA_ORDERS = {}\n"
        + open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "w5_ripe_variant_additive.txt"), encoding="utf-8").read()
    ),
    # --- CONTROLS for the ripeness signal (review request, 2026-08-24) ---
    # The gain from `ripe_additive_milk` could be caused by the OPPONENT-TIMING signal,
    # or merely by "sell more, earlier" -- the mechanism does both at once. These two
    # controls separate them, in the same spirit as findings.md section 3's melon-collision
    # control split (a strong correlational story that only a control test refuted).
    #
    # A. lagged: identical detection, identical per-product VOLUME and firing RATE, but
    #    each detected batch is acted on `_RIPE_LAG` (97, prime) turns later. The
    #    opponent-timing correlation is destroyed; everything else is held constant.
    #    If this reproduces the gain, the timing signal is inert.
    "ripe_control_lagged": (
        "_PREEMPT_ENABLED = True\n"
        "_LOW_RESCUE_HIRES = {}\n_W1_RESCUES = ()\n"
        "_HIGH_RESCUE_HIRES = {}\n_HIGH_RESCUES = ()\n"
        "_HIGH_FEED_RESCUES = ()\n_HIGH_RESCUE_EXTRA_ORDERS = {}\n"
        + open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "w5_ripe_control_lagged.txt"), encoding="utf-8").read()
    ),
    # B. self: reads OUR OWN tiles instead of the opponent's -- one index flipped, zero
    #    opponent information. Fires on our own harvest events instead of theirs.
    "ripe_control_self": (
        "_PREEMPT_ENABLED = True\n"
        "_LOW_RESCUE_HIRES = {}\n_W1_RESCUES = ()\n"
        "_HIGH_RESCUE_HIRES = {}\n_HIGH_RESCUES = ()\n"
        "_HIGH_FEED_RESCUES = ()\n_HIGH_RESCUE_EXTRA_ORDERS = {}\n"
        + open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "w5_ripe_control_self.txt"), encoding="utf-8").read()
    ),
    # C. combined: BOTH triggers active at once (self-harvest AND opponent-harvest),
    #    tile positions namespaced by side so they cannot collide. Tests whether the two
    #    mechanisms are additive (independent value) or substitutes (mostly overlapping).
    "ripe_control_combined": (
        "_PREEMPT_ENABLED = True\n"
        "_LOW_RESCUE_HIRES = {}\n_W1_RESCUES = ()\n"
        "_HIGH_RESCUE_HIRES = {}\n_HIGH_RESCUES = ()\n"
        "_HIGH_FEED_RESCUES = ()\n_HIGH_RESCUE_EXTRA_ORDERS = {}\n"
        + open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "w5_ripe_control_combined.txt"), encoding="utf-8").read()
    ),
    # Same additive mechanism, extended to also track COW tiles -> MILK. W-5 measured
    # our own MILK sell timing as roughly even with the field (+0.64d lead), so this
    # tests whether the ripeness signal adds anything there or is neutral/harmful once
    # a third, already-competitive product is added to the same 10-slot budget.
    "ripe_additive_milk": (
        "_PREEMPT_ENABLED = True\n"
        "_LOW_RESCUE_HIRES = {}\n_W1_RESCUES = ()\n"
        "_HIGH_RESCUE_HIRES = {}\n_HIGH_RESCUES = ()\n"
        "_HIGH_FEED_RESCUES = ()\n_HIGH_RESCUE_EXTRA_ORDERS = {}\n"
        + open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "w5_ripe_variant_additive_milk.txt"), encoding="utf-8").read()
    ),
    # Preemption tuning. W-4 left every knob at its shipped default because the
    # mechanism never fired against the opponents it tested; against a real clone it
    # does fire, so the defaults have never actually been tuned against anything.
    "preempt_aggressive": ("_PREEMPT_ENABLED = True\n"
                           "_PREEMPT_FRACTION = 4.0\n_PREEMPT_MAX_BATCH = 60\n"),
    "preempt_wide": ("_PREEMPT_ENABLED = True\n"
                     "_PREEMPT_MAX_CLONE_DISTANCE = 24\n"),
    "preempt_best_guess": ("_PREEMPT_ENABLED = True\n"
                           "_PREEMPT_FRACTION = 4.0\n_PREEMPT_MAX_BATCH = 60\n"
                           "_PREEMPT_MAX_CLONE_DISTANCE = 24\n"
                           "_LOW_RESCUE_HIRES = {}\n_W1_RESCUES = ()\n"
                           "_HIGH_RESCUE_HIRES = {}\n_HIGH_RESCUES = ()\n"
                           "_HIGH_FEED_RESCUES = ()\n_HIGH_RESCUE_EXTRA_ORDERS = {}\n"),
    # W-4's side-finding fix. Redefining the function is the only way to disable it --
    # it has no constant. `agent()` resolves it from module globals at call time.
    "no_orphan": ("def _orphan_guard(obs, action, raw_action, step):\n"
                  "    return action\n"),
    "no_low_no_orphan": ("_LOW_RESCUE_HIRES = {}\n_W1_RESCUES = ()\n"
                         "def _orphan_guard(obs, action, raw_action, step):\n"
                         "    return action\n"),
    # The adopted agent carries its OWN copy of the market model, and it is the 1.32.6
    # one: CARROT/TOMATO/EGG still priced on log/linear, and `_shape` has no `hinge`
    # branch at all. So `_impact_score` -- which decides which sells win the 10 order
    # slots -- misprices exactly the three products 1.32.7 changed. This syncs it.
    "market_sync": (
        "_HINGE_GAIN = 8.0\n"
        '_MARKET_PARAMS["CARROT"] = (35, 10000, 450, "hinge", 1.00, "sqrt", 0.7)\n'
        '_MARKET_PARAMS["TOMATO"] = (60, 10000, 200, "hinge", 0.40, "sqrt", 0.6)\n'
        '_MARKET_PARAMS["EGG"] = (50, 10000, 332, "hinge", 0.40, "log", 0.2)\n'
        "def _shape(name, value, T=None):\n"
        "    value = max(0.0, float(value))\n"
        '    if name == "linear": return value\n'
        '    if name == "sq": return value * value\n'
        '    if name == "sqrt": return math.sqrt(value)\n'
        '    if name == "log": return math.log1p(value)\n'
        '    if name == "log10": return math.log10(1.0 + value)\n'
        '    if name == "hinge":\n'
        "        if not T or T <= 0: return value\n"
        "        u = value / T\n"
        "        return u + _HINGE_GAIN * max(0.0, u - 1.0) ** 2\n"
        "    raise ValueError(name)\n"
        "def _market_price(item, inventory):\n"
        "    base, eq, scale, bf, bt, af, at = _MARKET_PARAMS[item]\n"
        "    if inventory < eq:\n"
        "        amp = bt * base / _shape(bf, scale, scale)\n"
        "        price = base + amp * _shape(bf, eq - inventory, scale)\n"
        "    else:\n"
        "        amp = at * base / _shape(af, scale, scale)\n"
        "        price = base - amp * _shape(af, inventory - eq, scale)\n"
        "    return max(_PRICE_FLOOR, int(round(price)))\n"),
    # THE CONTROL. Everything this project added to the adopted notebook, switched off.
    # Against the raw notebook this must produce near-ties -- if it does not, the
    # harness is measuring something other than our own changes and no other row here
    # can be trusted (rule 6).
    "ours_disabled": (
        "_LOW_RESCUE_HIRES = {}\n_W1_RESCUES = ()\n"
        "_HIGH_RESCUE_HIRES = {}\n_HIGH_RESCUES = ()\n"
        "_HIGH_FEED_RESCUES = ()\n_HIGH_RESCUE_EXTRA_ORDERS = {}\n"
        "def _orphan_guard(obs, action, raw_action, step):\n"
        "    return action\n"),
}

OPPONENT_PATHS = {
    "clone": CLONE,
    "broker_bea": os.path.join(REF, "broker_bea.py"),
    "closer_cleo": os.path.join(REF, "closer_cleo.py"),
    "ledger_lena": os.path.join(REF, "ledger_lena.py"),
    "rancher_rita": os.path.join(REF, "rancher_rita.py"),
    "slotter_silas": os.path.join(REF, "slotter_silas.py"),
}

DEFAULT_SEEDS = (7000, 7001, 7002, 7003, 1, 2, 3, 5, 7, 11, 16, 19)


def build_variant(name, workdir):
    """Write a variant of the shipped agent into `workdir`, return its path."""
    if name not in VARIANTS:
        raise SystemExit(f"unknown variant {name!r}; have {sorted(VARIANTS)}")
    path = os.path.join(workdir, f"{name}.py")
    shutil.copyfile(SHIPPED, path)
    override = VARIANTS[name]
    if override:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"\n\n# --- benchmark variant: {name} ---\n{override}")
    return path


def play(agent_path, opponent_path, seed, seat):
    """Run one episode; return (our_money, their_money, plost, alost)."""
    # `runTimeout` defaults to 1200s and is a wall-clock cap on the whole episode, not
    # a per-action budget. A long sweep on a loaded machine trips it and kills the run
    # mid-sweep -- raised here because this is an offline benchmark, where wall clock
    # carries no meaning. Per-action timing is measured separately by
    # `bench_3094_timing.py`; nothing here should be read as a timing result.
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000,
    }, debug=False)
    agents = [agent_path, opponent_path] if seat == 0 else [opponent_path, agent_path]
    env.run(agents)
    metrics = telemetry.collect_episode_metrics(
        env, seat, strategy_tag="bench-1327", opponent=os.path.basename(opponent_path))
    money = metrics.final_money
    ours = money[f"player{seat}"]
    theirs = money[f"player{1 - seat}"]
    return ours, theirs, metrics.plants_lost_unwatered, metrics.animals_lost_unfed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--variants", default="baseline,no_low_rescue")
    parser.add_argument("--opponents", default="clone")
    parser.add_argument("--seeds", type=int, default=8)
    args = parser.parse_args()

    seeds = DEFAULT_SEEDS[:args.seeds]
    variants = [v.strip() for v in args.variants.split(",") if v.strip()]
    opponents = [o.strip() for o in args.opponents.split(",") if o.strip()]

    print(f"ENGINE 1.32.7 (HINGE_GAIN={kg.HINGE_GAIN})")
    print(f"{len(seeds)} seeds x 2 seats x {len(opponents)} opponents "
          f"x {len(variants)} variants = "
          f"{len(seeds) * 2 * len(opponents) * len(variants)} episodes\n")

    workdir = tempfile.mkdtemp(prefix="variants_")
    try:
        results = {}
        for variant in variants:
            agent_path = build_variant(variant, workdir)
            for opponent in opponents:
                opponent_path = OPPONENT_PATHS[opponent]
                wins = losses = ties = 0
                margins, plosts, alosts, banks = [], [], [], []
                for seed in seeds:
                    for seat in (0, 1):
                        ours, theirs, plost, alost = play(
                            agent_path, opponent_path, seed, seat)
                        margins.append(ours - theirs)
                        banks.append(ours)
                        plosts.append(plost)
                        alosts.append(alost)
                        if ours > theirs:
                            wins += 1
                        elif ours < theirs:
                            losses += 1
                        else:
                            ties += 1
                results[(variant, opponent)] = {
                    "W": wins, "L": losses, "T": ties,
                    "margin": statistics.mean(margins),
                    "bank": statistics.mean(banks),
                    # CLAUDE.md's stated objective is reliable win rate, so the tail
                    # matters more than the mean: a variant that lifts the average by
                    # collapsing one board in ten is a worse submission, not a better
                    # one. W2g's distribution clause exists for exactly this.
                    "worst_bank": min(banks),
                    "worst_margin": min(margins),
                    "bank_sd": statistics.stdev(banks) if len(banks) > 1 else 0.0,
                    "worst_plost": max(plosts), "worst_alost": max(alosts),
                    "plost": sum(plosts), "alost": sum(alosts),
                }
                r = results[(variant, opponent)]
                print(f"  {variant:<20} vs {opponent:<13} "
                      f"{r['W']:>3}W-{r['L']:>3}L-{r['T']:>2}T  "
                      f"margin {r['margin']:>+10,.0f}  bank {r['bank']:>9,.0f}  "
                      f"sd {r['bank_sd']:>8,.0f}  worst bank {r['worst_bank']:>9,.0f}  "
                      f"worst margin {r['worst_margin']:>+9,.0f}  "
                      f"plost {r['plost']:>3}(max {r['worst_plost']:>2})  "
                      f"alost {r['alost']:>3}(max {r['worst_alost']:>2})")

        print("\n=== SUMMARY (per variant, all opponents pooled) ===")
        for variant in variants:
            w = sum(results[(variant, o)]["W"] for o in opponents)
            l = sum(results[(variant, o)]["L"] for o in opponents)
            t = sum(results[(variant, o)]["T"] for o in opponents)
            m = statistics.mean(results[(variant, o)]["margin"] for o in opponents)
            p = sum(results[(variant, o)]["plost"] for o in opponents)
            a = sum(results[(variant, o)]["alost"] for o in opponents)
            total = max(1, w + l + t)
            print(f"  {variant:<20} {w:>3}W-{l:>3}L-{t:>2}T  "
                  f"win rate {w / total:>6.1%}  mean margin {m:>+10,.0f}  "
                  f"plost {p:>3}  alost {a:>3}")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
