# Cow/milk portfolio re-evaluation — §1.6's "zero cows" decision is overturned

**Date:** 2026-08-11 · **Harness:** `docs/research/sim_cow_portfolio.py` ·
**Prompted by:** `docs/research/ladder-performance-analysis.md`, which found the entire
ladder field running cows and no geese, with milk realising ~$310 against a $160 base.

> **CLAUDE.md rule 7 — measurement configuration.** Base Layer A is the **shipped**
> `agent/portfolio.py`; only the animal allocation is overridden per candidate, so crops,
> land, hires and sell floors are byte-identical across arms. Driving the **shipped**
> `agent/routing.py`. Seeds **1–8**, `episodeSteps` 720,
> **`townCenterSellInterval: 24`** (the live value, §6.8 — *not* the package default of
> 12). Opponents: `pass`, **mirror self-play**, and an asymmetric ladder-cow archetype.
> Health gate clean in every cell of every arm.

---

## Verdict

**Yes — a cow-based portfolio beats the shipped geese-centric baseline under mirror
self-play, the decisive test, by +$21,759 (+82%) on 8/8 seeds, separated from seed
variance.** The free-rider hypothesis is **refuted**, and with a wide margin: milk stays
under-supplied even when both players run cows, and break-even against eggs would require
an opponent fielding roughly **26 cows** — more than double the largest allocation ever
observed on the ladder (11), and far beyond what the shipped feed gate lets any agent
sustain.

**§1.6's "cow = 0" decision does not survive contact with measurement. It should change.**

---

## Results

### Arm 2 — MIRROR self-play (the decisive arm)

| candidate | money | sd | geese | cows | sheep | animals lost | end milk $ | end milk glut | health |
|---|---|---|---|---|---|---|---|---|---|
| **baseline: 20 geese, 0 cows (SHIPPED)** | $26,413 | 3,011 | 5.2 | 0.0 | 0.9 | 2.4 | $330 | −385 | clean |
| cow-supplement: 20 geese, 5 cows | $26,041 | 4,258 | 3.0 | 1.4 | 0.4 | 3.2 | $331 | −390 | clean |
| cow-heavy: 8 geese, 12 cows | $26,041 | 4,258 | 3.0 | 1.4 | 0.4 | 3.2 | $331 | −390 | clean |
| **cow-only: 0 geese, 16 cows** | **$48,172** | 4,840 | 0.0 | **5.4** | 1.4 | **0.0** | $280 | −194 | clean |

| vs baseline | delta | seeds better | per-seed sd | verdict |
|---|---|---|---|---|
| cow-supplement | −$372 | 4/8 | $3,743 | inside noise |
| cow-heavy | −$372 | 4/8 | $3,743 | inside noise |
| **cow-only** | **+$21,759** | **8/8** | $6,522 | **SEPARATED** |

### Arms 1 and 3 — supporting, not decisive

| candidate | vs `pass` | vs ladder cow archetype |
|---|---|---|
| baseline (shipped) | $38,103 | $27,239 |
| cow-supplement | $34,654 (inside noise) | $26,683 (inside noise) |
| cow-heavy | $34,654 (inside noise) | $26,683 (inside noise) |
| **cow-only** | **$60,247** (+$22,144, 8/8) | **$48,172** (+$20,933, 8/8) |

The result is consistent in sign and magnitude across all three arms — roughly +$21–22k
regardless of opponent. That consistency is itself informative: the gain does not depend
on the opponent failing to compete.

---

## Why: the mechanism, measured

Single-season trace, seed 1 vs `pass`:

| | baseline (20 geese) | cow-only (16 cows) |
|---|---|---|
| final herd | 5 geese, 1 sheep | 6 cows, 1 sheep |
| **units harvested** | **167 EGG**, 13 WOOL | **111 MILK** |
| end market price | egg $54 | milk $292 |
| final money | $44,840 | $59,364 |

**Both portfolios reach the same herd size (~5–6). They differ only in what that herd
produces, and milk is worth roughly 6× egg per unit.** 111 milk units at ~$290 beats 167
eggs at ~$43.

Three reinforcing mechanisms:

1. **Price.** Milk base $160 vs egg $50, and milk trades *above* base all season because
   the town absorbs ~520 milk units/season (three shops plus the centre) against a field
   that supplies far less. Egg trades near base.
2. **Action cost.** With daily `CARE`, a goose produces ~2 units/day into a `max_held` of
   4 — **it must be harvested every 2 days**. A cow produces ~1 unit/day into a `max_held`
   of 6 — **every 6 days**. Cows cost roughly a third of the harvest actions per animal,
   which matters directly given the crew idles 40% but is action-bound at the margin.
3. **Animal losses fall to zero** (2.4 → 0.0 per episode). Fewer harvest trips leaves more
   crew-time for feeding, which is the R1 failure mode.

### The 76-unit floor is never reached — and that is the whole answer

The counter-hypothesis was that milk's premium is a free-rider effect that dies once both
players compete for its 76-unit headroom. It does not, because **the feed gate caps every
player's herd at ~5–6 animals**, which produces ~111 milk units per player. Two players
therefore supply ~222 units into a market that absorbs ~520. Milk finishes the mirror arm
at **$280 with inventory still 194 units *below* `I0`** — under-supplied, not glutted.

Sensitivity, computed from the engine's own price function against the 520-unit
absorption, holding our supply at the measured 111 units:

| opponent milk units | ~opponent cows | our milk revenue | our $/unit |
|---|---|---|---|
| 0 | 0 | $33,537 | $302 |
| 111 (mirror, measured) | 3 | $32,057 | $289 |
| 300 | 8 | $28,760 | $259 |
| **429 (what juewang1p actually ran)** | **11** | **$25,013** | **$225** |
| 600 | 15 | $14,967 | $135 |
| 900 | 23 | $8,027 | $72 |

Our 167 eggs are worth **$7,157** for comparison. **Milk beats eggs until the opponent
supplies ~1,000 units (~26 cows)** — roughly 2.4× the largest cow allocation observed in
20 ladder episodes, and unreachable under the shipped feed gate. The margin of safety is
large.

---

## What the "inside noise" middle candidates actually revealed

`cow-supplement` (20 geese + 5 cows) and `cow-heavy` (8 geese + 12 cows) returned
**byte-identical results in all three arms**. That looked like a harness bug and was
diagnosed rather than reported as a result — it is not one.

`routing._animal_orders` iterates species in a fixed order (GOOSE, SHEEP, COW) and each
is clamped by `feedable_herd_growth`, which approves roughly **one animal per species per
eligible turn**. Both candidates ask for more geese and more cows than the gate will ever
approve, so both are clamped to the identical order sequence — `[(d6,GOOSE),(d6,COW),
(d7,GOOSE),(d7,COW),…]` — and, being deterministic, produce identical seasons.

**This is §2.1a's "no pacing policy changes the herd" finding extended to species mix: the
feed gate, not the target, determines the herd — including its composition.** It carries a
sharp implementation consequence:

> **Adding cows alongside geese does not work.** Geese are purchased first and consume the
> gate's allowance, crowding cows out. The winning candidate does not *add* cows — it
> **replaces** geese with them. Any implementation that sets a `cow_target` while leaving
> `geese_target` at 20 reproduces the "inside noise" middle candidates, not the +$21,759
> result.

---

## Validity controls

- **Ground truth A — §1.4's per-animal season yields**, re-derived from the engine by
  hand-driving one animal through 30 days of FEED + CARE + HARVEST:

  | animal | §1.4 | measured here |
  |---|---|---|
  | GOOSE | 56 | 54 |
  | COW | 39 | 36 |
  | SHEEP | 38 | **34** |

  Goose and cow reproduce within tolerance; **sheep is 4 units (10%) low and is reported
  as a mismatch rather than waved through.** The likely cause is the control's
  one-action-per-turn driver losing production to `max_held` between harvests on the
  longest-interval animal (sheep, interval 3). The *ordering and relative magnitudes*
  §1.6's argument rests on are confirmed; the absolute sheep figure carries a ~10%
  caveat, which does not affect any conclusion here since sheep allocation is unchanged
  across candidates.

- **Ground truth B — baseline reproduction.** The shipped baseline returns **$38,103 vs
  `pass` and $26,413 mirror**, matching `simulation-results-town-interval.md`'s
  independently-measured live-config figures **to the dollar**. This is what establishes
  the harness drives the real shipping stack.

- **Health gate:** `postcondition_failures` and `shed_discard_events` **0 in every cell of
  every arm**. Plant losses 0 throughout.

- **Honest nulls:** the two middle candidates are reported as inside-noise (−$372 against
  a per-seed sd of $3,743), not as small negatives.

### Harness limitation, stated plainly

**The asymmetric arm does not test what it was meant to.** It was intended to pit our
candidate against a ladder-realistic 11-cow opponent, but the opponent is driven by the
same shipped feed gate and is therefore capped at ~5 cows like everyone else. Arm 3 is
really "cow-only vs a 5-cow opponent". The 11-cow case is covered instead by the analytic
sensitivity above ($25,013, still 3.5× eggs), not by simulation. Building a gate-bypassing
opponent would be the way to close this properly.

---

## What this says about melon and fertilizer posture

All four of melon, wool, milk and fertilizer share the "bounded headroom" shape in §1.3,
and this experiment shows **that shape alone does not determine whether the bound
matters**. The deciding quantity is the ratio of *season absorption* to *achievable
production*:

| product | units to $1 floor | season absorption (live) | achievable output | does the floor bind? |
|---|---|---|---|---|
| **Melon** | 158 | **70** | ~112/player | **Yes** — floored in 4/20 live episodes |
| **Fertilizer** | 493 | **0** | ~89/player | Eventually — nothing ever drains it |
| **Milk** | **76** | **520** | ~111/player | **No** — needs ~26 opposing cows |
| Wool | 59 | 286 | ~13/player | No at current output |

**Milk has the *smallest* floor of the four and is the *least* constrained by it.** §1.3's
table lists melon's 158 and milk's 76 side by side, which invites reading milk as the
tighter bound; the opposite is true once absorption is accounted for, because milk's
drains 7.4× faster than melon's.

**Consequence for the posture machinery:** §1.8's melon posture and the sell-floor logic
earn their keep on melon (and eventually fertilizer), which genuinely floor. Extending
that machinery to milk or wool would be solving a problem that does not exist at any
production level either agent can reach. This is the same distinction the
`townCenterSellInterval` correction turned on — *standing oversupply* versus *flow* — and
it is now the second time conflating them has produced a wrong portfolio conclusion.

---

## Recommended follow-up — implementation, tightly scoped

**Not implemented in this pass**, per the planning-only boundary. Scope for a separate
task:

1. **`agent/routing.py`** — add `cow_target: int = 0` to `DayIntent`; add
   `("COW", intent.cow_target)` to `_animal_orders`' species tuple; include cows in
   `_market_orders`' `placed_or_held` / `wants_more_animals` (omitting this recreates
   blocker B3's wheat-reserve collapse for cows). Reference implementations of both patches
   are in `sim_cow_portfolio.py`.
2. **`agent/portfolio.py`** — set `geese_target` to **0** and `cow_target` to ~16 from day
   4. **The geese target must go to zero, not merely be reduced**: the purchase-order
   crowding above means a nonzero goose target reproduces the inside-noise result.
3. **`agent/constants.py`** — cow allocation as a named policy threshold alongside the
   others, with its rule 7 evidence at the definition.
4. **Re-run the Phase 4 acceptance batch** at `townCenterSellInterval: 24` to establish a
   new baseline; the current $40,065 headline describes both the wrong config and the
   superseded portfolio.
5. **Tests:** the `test_portfolio.py` purity and standing-quantity tests should cover
   `cow_target`; `test_constants.py`'s policy-threshold guards extend to the new value.

**What would strengthen the decision further:** a gate-bypassing opponent that genuinely
fields 11+ cows, to replace the analytic sensitivity with simulation; and a sheep arm,
since wool realises ~$229/unit on the ladder and this experiment left sheep allocation
untouched at 2.

**What would weaken it:** the ladder field converging hard on cows over the coming days.
The break-even at ~26 opposing cows makes that unlikely to matter, but it is the variable
to watch, and §6.3's melon-race caution applies equally here.
