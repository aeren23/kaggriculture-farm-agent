# Project State

> Overwritten on each update - reflects current status only, not history.
> For the historical record see `docs/project_log.md`; for the current plan see
> `docs/plans-2/step14-the-field-cannot-react.md`.

**Last updated:** 2026-09-13

---

## 1. Live standing

    rank 981 / 8809      score 2304.6      17 days to the 2026-09-30 code deadline

| cutoff | score | our gap |
|---|---:|---:|
| top-10 | 2979.5 | **-675** |
| top-100 | 2790.5 | -486 |
| top-500 | 2578.8 | -274 |

| submission | date | live score | status |
|---|---|---:|---|
| **56189324** twocoins + `sale_horizon=3` | 09-12 | **2304.6** | converged (ep 40+), our best |
| 56151917 twocoins | 09-10 | 2299.0 | decaying; newest-40 win rate 30.6% |
| (v38, `build/v38_submission.py`) | 09-13 | — | **submitted, not yet matured** |

**The field is inflating faster than we are.** Every cutoff from top-10 to top-2000 rose +14 to
+44 points in the single day 09-11 to 09-12, while we fell 193 points and 394 places. A rising
cutoff at *every* band means a large part of the field is running the same loop we are: scan the
public notebooks, adopt the best, resubmit.

**Rating reading rule:** a submission converges in 2-3 hours (~40 episodes); residual wander is
~60 points across its last 20 episodes. 56189324's last 20 span only 26 points, so 2304.6 is a
settled number, not a walk.

---

## 2. What is shipped, and what it is worth

`sale_horizon=3` is the only edit this project has landed inside the adopted package that won:
**32-0-0** across two independent seed sets, +$1,350 and +$1,367 median, positive in every draw
bucket on both median and p10, and monotone in the parameter (`sale_horizon=1` loses 0-16).

The v38 adoption submitted on 09-13 measured **32-0-0 against that build**, +$3,716 and +$3,830
median — about three times the `sale_horizon` gain, against a base that already carries it.

---

## 3. Where the work stands

**Every lever inside our own package has now been measured.** One GO, and these NO-GOs, each
with its mechanism recorded so it is not re-attempted:

| lever | result |
|---|---|
| fourth quadrant bought early (`expand_guard`) | 0-16 — it *disqualifies* the package's own SE program |
| bigger crew alone (`expand_guard`) | 0-16, -$11,666 |
| SE sheep program (`sheep_guard`) | 0-8-8; 17 sheep booked **less** wool than 11 |
| relaxing the SE town-draw gate (`v219_gate_relax`) | 1-6 in exactly the seeds it newly fires |
| forcing any alternative tape (`force_plan`) | plan 0 is already best, by $6.5k-$10k |
| endgame liquidation (`endgame_audit`) | both sides already liquidate clean; nothing left |
| carrot suppression | -$3,924 median, 0-20 |

**Current plan: `docs/plans-2/step14-the-field-cannot-react.md`.**

* **T1 — closed.** Our tape portfolio and its selector are already right against the field's
  best package. The 675-point gap is not in route selection.
* **T2 — GO, staged as `build/v38_frontrun_submission.py`.** v38 already implements the
  front-running layer the plan set out to build (`front_run`: sell before the opponent's
  scheduled SELL of MILK/WOOL/STRAWBERRY/MELON), and ships it **disabled** because nobody
  supplies the `opponent_plan` its hook reads. Switched on with route 0 as the plan:
  **15-1-0 against v38 itself from a 0-0-16 tie baseline, at a median bank cost of $26** — our
  delta stays near zero while the opponent's falls. Against a different package it is 16-0-0
  either way, costing ~$192 of margin and changing no outcome. Live relevance: 7-17% of our
  episodes are **exact** ties, which is the mirror case where the supplied plan predicts
  perfectly.
* **The plan's title is falsified** (see its §8). `payoff_matrix.py invariance` measured that
  **we are the open-loop one**: our unit actions are 100% identical regardless of opponent,
  while v38 and foysalemonshan replan 21-66 hand actions from around day 14-18. The premise had
  conflated "leaves a shared recorded opening" with "responds to its opponent".
* **What survives:** the pot is limited by town consumption rather than our capacity, and
  selling earlier wins. Both measured, both still the most productive axis found.
* **T3 remains held** — it rests on the falsified assumption, and T2's result does not revive
  it: the gain came from timing inside our own planned volume, not from denial.

---

## 4. The instrument

`tools/` is the reusable toolkit; `tools/README.md` carries the full table and the traps each
category has already paid for. Newest and most load-bearing:

* `tools/synth/fast_eval.py` — drives `interpreter()` directly at **46.6x** `env.run` (0.17 s an
  episode against 7.88 s), verified to the dollar. This is what makes route search affordable.
* `tools/replay/money_ledger.py` — decomposes a loss by reconciling money, not by counting SELL
  orders, and prints a residual that is zero by construction. Use it instead of
  `floor_autopsy.py`'s per-unit columns on any build that issues blanket sell orders.
* `tools/bench/paired_measure.py` — the gate. Paired on seed, split by draw bucket, one
  subprocess per arm, `--seed-list` for rare draws.
* `tools/bench/presubmit_check.py` — CLAUDE.md rule 5's checklist against any build directory.

**Standing measurement discipline, all of it paid for this week:** two independent seed sets
before anything ships; `steps[t]["observation"]` is the state *after* `steps[t]["action"]`; a
mirror is **not** a tie (`_spawn_weeds` draws per farm off one shared RNG); and two arms that
both produced nothing agree perfectly, so every verification needs an absolute floor and not
just agreement.

---

## 5. Open

* **v38 and v38+front_run live results.** Two bundles are staged and ungated by anything except
  a submission slot: `build/v38_submission.py` (submitted 09-13, not yet matured) and
  `build/v38_frontrun_submission.py`. Read v38's matured number first — front_run is a small
  delta on top of it, so its baseline is worth knowing before stacking.
* **T4 (the liquidation race)** is the remaining untried tactic, and T2's machinery now exists
  for it: the same `opponent_plan` hook could advance our liquidation against a known schedule.
* **Untested opponent class.** Both T2 configurations used same-lineage opponents. A genuinely
  different top-band agent is unmeasured, and seed 4000 shows front_run costing -$358 where it
  mispredicts.
* **v38's live result.** Check with `tools/corpus/our_live_episodes.py <id>` once it has ~40
  episodes, and update §1 with the matured number.
* **Adoption stays running as maintenance.** The field gains ~+20-40 points a day at our band,
  so standing still is falling; the scan chain (`build_from_notebook.py` → `board_shape_scan.py`
  → `paired_measure.py`) is cheap and keeps the floor under us while separation work matures.
* **`stevenleehans/kaggriculture-rank-580`** did not extract — an unhandled packaging shape in
  `build_from_notebook.py`.
* **Submission is the user's action.** This project prepares and gates bundles; it does not
  submit.
