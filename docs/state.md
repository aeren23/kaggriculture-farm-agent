# Project State

> Overwritten on each update - reflects current status only, not history.
> For the historical record see `docs/project_log.md`; for the current plan see
> `docs/plans-2/step14-the-field-cannot-react.md`.

**Last updated:** 2026-09-13

---

## 1. Live standing

    rank 656 / 9228      score 2576.0      14 days to the 2026-09-30 code deadline

| submission | live score | episodes | note |
|---|---:|---:|---|
| 56236314 v42 | 2602.5 | 204 | our best; 18.9% against 2750+ |
| 56251900 v42 + front_run | 2576.0 | 177 | **44.6% vs v42's 49.5% at matched band** |
| 56263719 v42 + fr + room_guard | 2034.8 | 106 | **too young to read** — all opponents under 2400 |
| (v45 + layers) | — | — | **staged, v45 alone is +$8,248 over v42** |

**A previous claim is withdrawn.** front_run was reported at +15.9 points over v42 at matched
band on n=27; at n=66 it is **44.6% against 49.5%**, and the ratings agree (2576.0 against
2602.5). The bench's 29-3 did not transfer. The layer is at best neutral live.

**The field moved to v45** and that is why we fell 469 → 656 with every cutoff up again
(top-500 +29.9, top-300 +15.8). `ahmedberatozer` v45 has already been republished twice --
`degnonguidi/kaggriculture-cloning-agent` is **byte-identical** and `tetsutani/market-smart-farming`
measures identically -- so three circulating notebooks are one agent.

    vs our live v42:   v45  16-0-0  +$8,248        our own layer stack  16-0-0  +$448

**v45 ships the same five layers disabled**, so the stack rebuilds on it:

    v45 + room_guard              13-3-0 (+$250)  and 13-3-0 (+$96)    = 26-6
    v45 + front_run + room_guard  16-0-0 (+$306)  and 13-3-0 (+$100)   = 29-3

Both staged (`build/v45_layers_submission.py`, `build/v45_roomguard_submission.py`); presubmit
passes at 9.2 ms/step. The layer difference is ~$100-300 against v45's own +$8,248, so the
decision that matters is adopting v45.

---

## 2. The layer sweep — what v42 leaves on the table

Every layer v42 ships disabled, isolated and benched against v42:

| layer | result |
|---|---|
| **`room_guard`** | **15-1-0 (+$249) and 14-2-0 (+$200)** — GO |
| `clamp_sells` | 7-9-0 (-$3) — neutral |
| `dead_stock` | 5-9-2 (-$12) — neutral |
| `budget_guard` | 0-16-0 (-$39) — NO-GO, confirming the v38 result on v42 |
| `terminal_liquidation` | inert — 15 of 16 seeds are exact ties |

**`front_run` and `room_guard` stack:** combined **16-0-0 (+$448)** and **14-2-0 (+$252)**,
30-2 over 32 seeds, against +$64 and +$249 alone. Staged at
`build/v42_layers_submission.py`, all six presubmit gates pass at 7.0 ms/step.

---

## 2. The new meta, and what beats it

Four high-vote notebooks published 09-13/09-14 were pulled and benched against our live best:

| package | vs our best | W-L-T |
|---|---:|---|
| **ahmedberatozer v42** | **+$22,526** / +$12,807 | **16-0-0** on both seed sets |
| ahmedberatozer v41 | +$21,216 / +$14,401 | 16-0-0 on both |
| aurax7 shop-router-reactive-v5 | +$21,210 | 16-0-0 |
| prvsiyan moon-counts-melons | -$3,571 | 0-16-0 |

Head to head with v42 as base, v41 goes 0-15-1 and aurax7 0-14-2. **v42 is the pick**, staged
at `build/v42_submission.py`, all six presubmit gates passed.

**The structural finding matters more than the adoption.** In self-play v42 and our build are
indistinguishable: identical board (162/31/12/33, 238 tiles, land 6 and 11), identical crew,
banks of 135,166 against 135,243. The whole $22,526 appears only when they meet — a head-to-head
ledger shows v42 earning **$18,150 more gross while spending $1,686 more**, on that identical
board. The live losses say the same thing: spend matched to the dollar (hire -4,308 against
-4,305), earnings trailing by $22,848 to $35,437.

**This is `docs/plans-2/step14`'s thesis arriving from the other side.** The field implemented
contested-market trading before we did, and is now taking value from us the way that plan
proposed we take it from them.

### The one defect found, and why it is a symptom

On the same route family both sides issue exactly **33 `PLANT STRAWBERRY` requests**; the
opponent lands 33, we land 26. The engine drops plantings atomically, and at the four turns
where we lose tiles our money reads **$60, $0, $0, $249** — we are broke on days 6-8 when the
route wants seed. But the local bench plants 33/33, so it does not reproduce in self-play: it is
a *consequence* of being out-traded early, not an independent bug. `budget_guard` (the chassis
layer described as "fund each 72-step block's purchases") was built as a candidate fix and is a
**NO-GO** locally, -$19k on one seed. `front_run` is exonerated — plain v38 under-plants
identically.

---

## 3. What is shipped, and what it is worth

`sale_horizon=3` is the only edit this project has landed inside the adopted package that won:
**32-0-0** across two independent seed sets, +$1,350 and +$1,367 median, positive in every draw
bucket on both median and p10, and monotone in the parameter (`sale_horizon=1` loses 0-16).

The v38 adoption submitted on 09-13 measured **32-0-0 against that build**, +$3,716 and +$3,830
median, and delivered live: **2261.8 -> 2650.0, rank 981 -> 325.** The bench predicted the
direction and understated the size.

---

## 4. Where the work stands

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
* **T2 — GO, and applied.** Staged as **`build/v38_frontrun_mirror_submission.py`**. v38 already
  implements a `front_run` layer (sell before the opponent's scheduled SELL of
  MILK/WOOL/STRAWBERRY/MELON) and ships it **disabled**, because nobody supplies the
  `opponent_plan` its hook reads. Switched on, predicting the opponent runs whatever tape we
  selected: **16-0-0 against v38 itself** from a 0-0-16 tie baseline at a $22 bank cost, and
  **12-4-0 against a different package where plain v38 goes 10-6-0**, with a higher median in
  both. The live loss distribution is what makes it worth a slot: six of ten losses under $850
  and seven exact ties, against a winning median margin of +$1,054.
  The earlier fixed-route-0 build (`v38_frontrun_submission.py`) is superseded — it went 15-1-0
  and 16-0-0-with-$192-given-up on the same two configurations. v38 already implements the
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

## 5. The instrument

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

## 6. Open

* **Let v38 finish climbing.** It is still rising and has not met a 2700+ opponent; read it
  again once matchmaking pairs it upward, and expect the win rate to fall from 88% as it does.
* **Untested opponent class.** Every configuration so far used same-lineage opponents, and the
  live sample confirms we have not *met* a 2700+ opponent either — so that gap is untested on
  both sides.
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
