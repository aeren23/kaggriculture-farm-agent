# Step 15 — Mine the band we cannot beat, and build the one thing adoption cannot buy

**Written 2026-09-16.** 14 days to the 2026-09-30 code deadline.

This plan starts from a reading the user made and the data supports: **we keep adopting
successive versions from one author, and each adoption places us in the band that adopts them —
never above it.** v38 → v42 → v45 have all come from `ahmedberatozer`. Each lands, we jump, the
field copies the same notebook, the cutoff rises, and we settle back at parity with the adopter
band. Adoption is a floor that moves with the field, not a ladder.

It also takes the second half of that reading seriously: the real return on adoption is not the
rating, it is the **matchmaking access**. Running a current package is what gets us paired
against 2750+ opponents at all, and every one of those pairings is a replay we own.

---

## 0. The number this plan exists to close

Across 757 live episodes from our last four submissions:

| opponent band | n | record | **margin median** | worst |
|---|---:|---|---:|---:|
| 2750-2850 | 48 | 7W-32L | **-$285** | -$3,808 |
| 2850-2950 | 1 | 0W-1L | -$1,180 | -$1,180 |
| 2950+ | 0 | — | — | — |

**We lose 82% of our games against the 2750-2850 band by a median of $285.** On banks of
$90,000-135,000 that is a quarter of one percent. This is not a capability gap; it is a
razor-thin execution gap, and it is the entire distance between us and the top-10 cutoff.

Two facts sharpen it further:

* **Structure is not the difference.** Three profiled losses to opponents rated 2787-2832 plant
  an identical board to ours — 160-162 wheat, 31 carrot, 12 melon, 32-33 strawberry, 6-8 cows,
  6 sheep, land on days 6 and 11.
* **We have never met the top-10 band.** One episode above 2850, none above 2950. Everything we
  know about the top is inferred from the 2750-2850 shelf.

---

## 1. Why our own increments have been small — an honest diagnosis

We have not been idle on the "build on top" track, and it has produced real but small results:

| what we changed | measured |
|---|---|
| `sale_horizon` 2 → 3 | 32-0-0, +$1,350 median |
| `front_run` enabled + `opponent_plan` | bench 29-3; **live 44.6% vs 49.5% at matched band — withdrawn** |
| `room_guard` enabled | 26-6, +$96 to +$250 |
| route search (3 variants) | 8W-0L in-sample, **+$0 on held-out seeds** |
| adopting the next base | **+$8,248** |

The pattern is clear: **our increments are config flips and data edits; the author's increments
are new logic.** His source carries EXP-numbered experiments (EXP240, EXP257, EXP260) — each a
behaviour that did not exist before. We have been toggling switches he left off and editing
route data his chassis re-derives. That ceiling is roughly $450 a generation against his $8,248.

To change the rate we have to change the kind of work: **write a reactive layer, not flip one.**

---

## 2. The asset we are not using

We hold **49 episodes against 44 distinct opponents rated 2750+**, each a full replay with both
action streams, and we have the instruments to read them:

* `tools/replay/money_ledger.py` — exact per-product revenue and spend, residual zero by
  construction.
* `tools/replay/board_profile.py` — what was actually planted, sold, and when.
* `tools/replay/behavioural_identity.py` — feeds their observations into an agent we hold and
  diffs the actions, so "are they running what we run?" is answerable without their code.
* `tools/synth/payoff_matrix.py invariance` — measures whether an opponent responds to us at
  all.

**We have used these on three episodes. Never on the band as a set.** That is the gap this plan
closes first.

---

## 3. Phase A — mine the band

**Question:** where, mechanically, does $285 open?

1. Download all 49 top-band replays.
2. `money_ledger` every one; aggregate the per-product difference across the band. A gap that is
   real will be concentrated, not spread evenly.
3. Split each episode's bank curve by day and find **when** the gap opens — the earlier it
   opens, the more it is an opening/mid-game behaviour rather than an endgame one.
4. `board_profile` all 49 to confirm at scale what three episodes suggested: identical boards.
5. Run `invariance` against the two or three most frequent top-band opponents. If they *do*
   respond to us and we do not respond to them, that is the named mechanism.

**Gate:** Phase A must end with a **named, measurable mechanism** — "they sell good X at day Y
and we do not", not "they play better". If the ledger shows the gap spread evenly across all
products and all days, there is no single mechanism, and the plan says so and stops rather than
inventing one.

**Falsifiable prediction, written now:** if the band's edge is the same contested-market trading
v42 introduced, the gap should concentrate in the **steep-curve goods** (milk, wool, strawberry,
melon) and in the **mid-season** (days 12-24), not in wheat/egg and not in the endgame — we have
already measured that both sides liquidate clean.

---

## 4. Phase B — build what Phase A names

Implement the named mechanism as an **additive layer on v45's chassis**, which already has a
clean nine-layer interface we have used twice (`front_run_guard.py`, `chassis_layers.py`).

Rules carried from everything measured so far:

* **Additive only.** Unit actions stay untouched — a displaced hand silently no-ops everything
  recorded after it, measured once at $41,260 on a single seed.
* **Never edit route data.** The chassis re-derives sell scheduling; a 76-step patch changed the
  emitted actions on 0 of 720 turns.
* **Gate on two independent seed sets**, split by draw bucket, and **hold out** the seeds any
  search fitted on. All three route searches read 8W-0L in-sample and +$0 held out; without the
  held-out set we would have shipped noise.
* **Read the live result at matched opponent band, not by rating**, and not before ~40 episodes.
  front_run looked like +15.9 points at n=27 and was neutral at n=66.

---

## 5. Phase C — the standing scan, and the timing edge inside it

Adoption is not abandoned; on the arithmetic it is still the largest single lever we have
(+$8,248 against our own +$450). But it should be run for what it is actually worth:

* **Keep the floor current.** The scan chain (`build_from_notebook.py` → `board_shape_scan.py`
  → `paired_measure.py`) turns a new notebook into a gated verdict in under an hour.
* **Exploit the timing.** v45 was republished twice within a day — byte-identical as
  `degnonguidi/cloning-agent`, and identically-measuring as `tetsutani/market-smart-farming`.
  A package's value to us decays as the field copies it, so being early is itself worth rating
  points. Our scan is fast; we should treat "hours after publication" as the target, not "when
  we notice".
* **Always ship the base plus our layer**, never the bare base. That is the only part of the
  stack the field does not also have.

---

## 6. The arithmetic, stated plainly

    top-10 cutoff          2998.6
    us                     2576-2602
    gap                    ~400 points

    adopting the next base       +$8,248 bench, but decays to parity as the field copies it
    our layer stack              +$250-448 bench, unconfirmed live
    margin to the 2750 band      -$285

Nothing currently in hand closes 400 points. But the $285 figure says the **2750-2850 shelf is
within reach of a single working mechanism**, and that shelf is where matchmaking currently
stops us. Getting above it is the concrete objective; top-10 is what follows if the same method
keeps working, not something to plan directly.

---

## 7. What would falsify this plan

* **Phase A finds no concentration.** If the $285 is spread evenly over every product and every
  day, there is no mechanism to build and this plan is wrong about the nature of the gap.
* **The band turns out to be structurally different after all.** Three episodes said identical
  boards; 49 might not.
* **A layer we build reproduces front_run's failure** — good on the bench, neutral live. If that
  happens twice, the bench does not predict live at this margin, and the honest conclusion is
  that our measurement tool cannot resolve $285 and the whole approach needs a different gate.

---

## 8. Phase A result, 2026-09-16 — there is no single mechanism, and that is the finding

All 48 top-band episodes were ledgered (`tools/replay/band_autopsy.py`, streaming: each replay
downloaded, reduced, deleted). The gate in §3 asked for a **named mechanism or the honest
absence of one**. It is the absence.

**The §3 prediction is falsified.** It said a real edge would concentrate in the steep-curve
goods. Median per-product revenue gaps across the band:

    WHEAT +34   CARROT +0   TOMATO  +0   STRAWBERRY +0   MELON +0
    EGG   -59   MILK   +0   WOOL   -50   FERTILIZER +0

    steep (MILK/WOOL/STRAWBERRY/MELON) summed median  -$50
    flat  (WHEAT/EGG)                  summed median  -$25

Nothing is concentrated anywhere. And the spend gap is **$0** — this is not a cost difference.

**It does not concentrate in time either.** A first reading of the per-day medians looked like
the whole gap opening on days 28-29; that was an artefact of taking a median *across* episodes
at each day, which hides episodes diverging at different times and in opposite directions.
Measured per episode, the day at which half the final gap has opened is **median day 23, p25
day 17, p75 day 26, range d5-d29** — spread across the back half of the season, not a point.
Only 25 of 48 episodes move against us in the last two days, which is a coin flip.

**What the pass did establish is the tightness of the band:**

    decided by less than   $200    16 of 48
                           $500    26 of 48
                         $1,000    32 of 48
                         $2,000    42 of 48

**Two thirds of our games against the 2750+ band are decided by under $1,000, and a third by
under $200.** Combined with the identical boards and the zero spend gap, the conclusion is that
**the top band and our build are functionally the same agent**, and the outcome is decided by
margins smaller than the effects our bench can reliably resolve.

### What this does to Phase B

Phase B as written -- "build the mechanism Phase A names" -- has nothing to build. The revision:

* **A few hundred dollars of systematic edge is worth an enormous number of these games.** That
  is the shape of the opportunity, and it is why `room_guard` (+$96 to +$250, 26-6, no live
  counter-evidence) is worth more than its size suggests.
* **It also explains front_run's failure to transfer.** It benched 29-3 and measured neutral
  live not because the bench is underpowered but because the bench is a *mirror*: front_run's
  value is entirely in predicting the opponent's tape, which is perfect against a copy of
  ourselves and imperfect against a varied field. Effects that do not depend on opponent
  prediction should transfer; effects that do should be benched against a mixed field, not a
  mirror.
* **The gate has to change with it.** §7 named this case: if a layer benches well and measures
  neutral live twice, the gate is wrong. One instance has now happened. The correction is not
  more seeds -- the paired bench is already consistent -- it is **benching opponent-dependent
  layers against several different packages** rather than against our own build.

---

## 9. The gate was wrong, and it cost two decisions — 2026-09-18

§8 concluded that opponent-dependent layers must be benched against a mixed field. Doing that
turned up something larger: **the same error was in every adoption decision this project has
made**, because each candidate was benched against the package we were already running.

**Error 1 — our layers.** Against a v45 mirror, `front_run`+`room_guard` measured +$306 and we
shipped it. Against third parties:

    opponent = v42     plain v45 +$8,248    fr+rg +$7,956    rg alone +$8,018
    opponent = v41     plain v45 +$10,610   fr+rg +$10,416   rg alone +$10,656

The layers are neutral-to-harmful against anyone who is not our own mirror. That is the entire
live gap: v45+layers converged at **2377** while v42+front_run sits at **2562**, and at the
matched 2400-2600 band they read **47.8% against 70.3%**.

**Error 2 — v48, which we nearly adopted.** It beats v45 head to head **16-0-0 at +$902**. Against
third parties it collapses:

    opponent = v42     v48 +$564     v45 +$8,248
    opponent = v41     v48 +$648     v45 +$10,610

**v48 is specialised to beat v45**, and gating it the way we gated every previous generation
would have shipped a 14x weaker agent on the measurement that matters. (`salemali7`'s
"2900+" notebook, benched the same way, goes 0-16-0 at -$27,336 against v45.)

### The standing gate, from here on

> **No candidate ships on a bench against the incumbent or against its own mirror.** Every
> candidate — base package or layer — is benched against **at least two third-party packages**
> that are neither it nor what we currently run. A 16-0-0 against the incumbent is evidence of
> specialisation, not of strength, until a third party confirms it.

**Decision: ship plain v45**, not v48 and not v45+layers. Presubmit passes at 7.6 ms/step.
