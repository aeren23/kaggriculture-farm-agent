# Plan — Step 1: unpin the plumbing before touching the portfolio

**Created:** 2026-08-20 · **Author:** Claude Code · **Source:**
[`docs/analyzes/local-optimum-analysis-2026-08-20.md`](../analyzes/local-optimum-analysis-2026-08-20.md)
§6 Step 1, at the user's direction ("adım 1 başla").

**Status: CLOSED, 2026-08-20. S-1, S-1b, S-2, S-3, S-3b all done. No agent code changed,
330 tests pass.** Three suspected blockers were built as togglable substrates and measured
**crossed with the portfolio**, never one at a time. **Result: one of the three is real
but small, one is inert, one was never the blocker — and the actual binding constraint is
a fourth thing none of the three lists named: `_plant_crop`'s absolute-deficit priority
rule, which structurally starves whichever crop carries the smallest target.** S-2 then
built and measured a global-rule fix — **NO-GO at 8 seeds**, after a 3-seed scoping run had
looked like a clean win. S-3/S-3b then built and measured a targeted, strawberry-only
reservation instead — it **correctly repairs the diagnosed defect** and validates cleanly
on an isolated test portfolio, then **fails decisively, with severe hard-gate violations,
the moment it is measured against the actual shipped agent** (§9): it cannibalizes melon,
not wheat. **The strawberry-planting line is now closed for a third, independently
confirmed reason.** The diagnosis (S-1b) stands throughout; no fix built on top of it has
paid.

**Branch:** `master` @ `4b899e2` (+ uncommitted docs/research work) · **Live submission:**
`55632617` (575.0, below the previous 600.2)

> **Rules:** CLAUDE.md 1–9 in full. Binding hardest: **rule 7** — every cell states its
> configuration, both arms run, mirror decisive, and **the two arms disagree in sign on the
> one candidate that moved (§3.2), which is reported as the finding rather than resolved by
> picking the flattering number**; **rule 6** — `peak_straw = 2.0` against an ask of 8 was
> chased, not logged, and that is what produced §4; **rule 9** — the whole reason this plan
> exists is that figures measured with the other axes pinned did not transfer.
>
> **Method commitment carried from the analysis:** the plumbing fixes are measured
> **crossed with a portfolio that wants the freedom they create.** A plumbing fix measured
> on the shipped portfolio alone would read neutral-or-negative by construction (it only
> enables spending), and treating that as the answer would be the same one-factor error the
> analysis was written about.

---

## 1. The three suspected blockers

From the analysis's §6 Step 1 table. All three built in `docs/research/sim_s1_plumbing.py`
as independent module-attribute patches (P4-4's standing rule), composable and revertible.

| id | blocker | why it was suspected |
|---|---|---|
| **B** | `_wheat_topup_order`'s `if herd == 0: return None` | no feed until an animal exists, no animal until feed exists — grown wheat is the only bootstrap, making `_WHEAT_TILES` load-bearing for the entire animal engine |
| **C** | `_FEED_TOPUP_MONEY_FRACTION = 0.25`, `_FEED_TOPUP_LAST_DAY = 21` | the meta line buys **967** wheat units and keeps buying to day 27; we cannot buy at that scale even holding the cash. Relaxed **together** (0.60 / day 27) because they gate the same pipeline |
| **Q** | `MAX_MARKET_ORDERS_PER_TURN = 10`, truncated from the END of `HIRE → topup → land → animals → seeds → sells` | the drop victim is **sells**. The cap is an engine constant so it cannot be raised; the substrate instead keeps sells when the queue overflows |

---

## 2. S-1 — the plumbing × portfolio factorial

**Configuration (rule 7):** shipped `portfolio.decide` as Layer A, engine 1.32.6,
`episodeSteps=720`, `townCenterSellInterval=24`, 3 seeds (scoping — nothing here ships),
both arms, mirror decisive. Script: `docs/research/sim_s1_plumbing_factorial.py`.
Portfolios: **shipped** = wheat 16 / straw 0; **shifted** = wheat 8 / straw 8.

### 2.1 Mirror (decisive)

| plumbing | portfolio | mean | sd | worst | peak herd | peak straw | idle | queue drops | health |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| none | **shipped** | **$47,128** | $2,814 | $43,898 | 9.3 | 0.0 | 37.1% | 6 | CLEAN |
| none | shifted | $38,601 | $2,153 | $36,405 | 8.0 | **2.0** | 39.3% | 7 | CLEAN |
| B | shipped | $45,929 | $2,425 | $44,125 | 9.3 | 0.0 | 36.3% | 10 | CLEAN |
| B | shifted | $37,803 | $2,054 | $34,899 | 7.0 | **2.0** | 40.9% | 3 | CLEAN |
| **B+C** | **shipped** | **$48,173** | $3,798 | $43,724 | **11.7** | 0.0 | 34.3% | 10 | CLEAN |
| B+C | shifted | $36,058 | $2,086 | $33,110 | 10.0 | **2.0** | 39.1% | 4 | CLEAN |
| B+C+Q | shipped | $48,173 | $3,798 | $43,724 | 11.7 | 0.0 | 34.3% | 10 | CLEAN |
| B+C+Q | shifted | $36,058 | $2,086 | $33,110 | 10.0 | 2.0 | 39.1% | 4 | CLEAN |

### 2.2 `pass` (reported, not decisive)

| plumbing | portfolio | mean | peak herd |
|---|---|---:|---:|
| none | shipped | $65,558 | 9.3 |
| B | shipped | $61,941 | 9.3 |
| **B+C** | **shipped** | **$63,553** | **12.0** |
| B+C+Q | shipped | $63,553 | 12.0 |

### 2.3 Interaction (mirror)

| plumbing | plumbing alone | portfolio alone | additive | **actual joint** | interaction |
|---|---:|---:|---:|---:|---:|
| B | −$1,199 | −$8,526 | −$9,725 | −$9,324 | +$401 |
| B+C | +$1,045 | −$8,526 | −$7,481 | −$11,070 | −$3,589 |
| B+C+Q | +$1,045 | −$8,526 | −$7,481 | −$11,070 | −$3,589 |

---

## 3. What S-1 settles

### 3.1 Q is inert — blocker 3 was not a blocker

`B+C+Q` is **byte-identical to `B+C`** in every cell, both arms. The reason is in the
`queue drops` column: truncation fires **6–10 times per 720-turn episode**, not per turn.
There is nothing there to win. **The market-queue contention hypothesis — carried in
`strategic_gap_analysis.md` as Priority 6, folded into `crew-ceiling.md`, and repeated in
the local-optimum analysis's own §6 — is now measured and closed for the third and final
time.** It should not be raised again without a measurement showing drops in the hundreds.

### 3.2 C is real, moves the herd, and the two arms disagree in sign

`B+C` on the shipped portfolio lifts **peak herd 9.3 → 11.7 (mirror) and 9.3 → 12.0
(pass)** — a genuine +2.4 animals from relaxing two constants, and the largest mechanical
move any change has produced in weeks. But the money:

- **mirror +$1,045** (and sd worsens $2,814 → $3,798, worst seed $43,898 → $43,724)
- **`pass` −$2,005**

**Rule 7's disagreement clause fires: the arms disagree in sign, so this is the finding and
the plan stops here rather than picking the flattering number.** Note also that the mirror
gain is well inside the 8-seed baseline sd ($3,311), so at 3 seeds it is not separable from
noise even in the arm where it is positive.

**What C is genuinely worth knowing:** the feed pipeline *can* carry a herd of ~12 rather
than ~10. That capacity is real and is now demonstrated. It simply does not pay on the
current portfolio, which is exactly what the analysis predicted a plumbing fix would do in
isolation.

### 3.3 B is real, correctly diagnosed, and irrelevant at any portfolio worth running

The bootstrap deadlock is genuine (`sim_j1_feed_supply_trace.py`: zero feed orders, herd
exactly 0.0 at `wheat=0`). But **it only binds at `wheat = 0`**, and every measurement in
this project says `wheat = 0` is a catastrophic portfolio regardless. At wheat = 8 or 16,
B alone is **−$1,199 mirror**. The deadlock should be recorded as a latent defect — it
would bite any future portfolio that tried to buy its whole feed supply — but fixing it
buys nothing today.

### 3.4 The portfolio still did not move — and that is the real result

Every `shifted` cell realizes **`peak_straw = 2.0` against an ask of 8**, identically, on
every plumbing substrate including the fully-relaxed one. Unpinning the feed pipeline did
not let the portfolio shift by a single tile. **So the feed plumbing was never what pinned
the portfolio.** §4 is what actually pins it.

---

## 4. S-1b — the blocker none of the three named

`peak_straw = 2.0` on an ask of 8, identical across substrates, is rule 6's signal. Chased
with `docs/research/sim_s1_seed_order_trace.py`, which instruments the real
`routing._seed_orders` and classifies every decision for STRAWBERRY.

**Result (wheat 8 / straw 8, 3 seeds, both plumbing substrates — identical):**

| `_seed_orders` outcome for STRAWBERRY | per episode | share |
|---|---:|---:|
| `not_in_targets` (past planting cutoff) | 34 | 56.7% |
| `HAVE_ENOUGH` (target already covered by tiles **+ unplanted seeds**) | 24 | 40.0% |
| `BOUGHT_FULL` | 2 | 3.3% |
| **BUDGET-limited** | **0** | **0.0%** |

**Seeds actually ordered: 16 per episode. Tiles actually planted: ~2.**

**Money was never the constraint — not once.** Sixteen strawberry seeds are purchased and
then sit unplanted in `private["seeds"]`, where `_seed_orders`' own `have` calculation
counts them as satisfying the target, so it stops buying. The seeds are bought and wasted.

**The mechanism is `agent/routing.py::_plant_crop`** (line ~799):

```python
deficit = target_count - _planted_tile_count(farm, crop)
if deficit > best_deficit:
    best_crop, best_deficit = crop, deficit
```

Planting opportunities are scarce — W-2 established the crew is saturated through hour 9
and `_LAST_PLANTING_HOUR` shuts planting off after it — and **each scarce opportunity is
awarded to the largest *absolute* deficit.** With MELON at target 15 and STRAWBERRY at
target 8, melon's deficit exceeds strawberry's from day 0 and stays there through melon's
replant cycles. Strawberry is never the largest deficit, so it is never planted, so its
deficit never shrinks. **Absolute-deficit-first structurally starves whichever crop carries
the smallest target.**

> **A code/docstring divergence sits exactly on this lever, and it is the reason the rule
> looks fair when it is not.** `_plant_crop`'s docstring says it picks *"the largest
> **proportional** deficit"* and justifies the design as one that *"interleaves crops"*.
> **The code computes an absolute deficit.** Under the documented proportional rule,
> strawberry at 0/8 and melon at 0/15 would both be 100% short and would interleave exactly
> as the docstring claims. Under the implemented absolute rule, the crop with the bigger
> number wins every contest until it is nearly satisfied. **This is not a cosmetic wording
> slip: the documented behaviour and the implemented behaviour give different answers to
> the question this plan is about.**

### 4.1 Why this reframes five prior NO-GOs

`simulation-results-strawberry-portfolio.md` records strawberry losing at 5/8/15/25/40
tiles. §4 says those cells were not measuring what they appear to measure: **the small
allocations were never planted at all** (they lost the deficit race), while **the large
ones won it by displacing melon and wheat** — a completely different experiment. The two
ends of that sweep tested two different mechanisms and both were recorded as "strawberry
loses". Consistent with §4 of the local-optimum analysis, where strawberry-alone measured
−$2,612 / +$346 rather than the recorded −$8,158 to −$24,204.

---

## 5. What NOT to do

| temptation | why not |
|---|---|
| Ship the `B+C` cap relaxation because mirror is +$1,045 | §3.2. Arms disagree in sign, and the mirror gain is inside the 8-seed baseline sd. Rule 7 forbids exactly this. |
| Re-raise market-queue contention | §3.1. Three measurements now. 6–10 drops per episode. Closed. |
| "Just change `_plant_crop` to proportional deficit" and ship it | §4 identifies the lever; it does not measure it. That change reorders **every** crop, not only strawberry, and it interacts with `_crop_targets`, `_can_plant`'s caps and `_LAST_PLANTING_HOUR`. It owes a factorial, not a one-line commit. **Measured in §8: it regresses the shipped portfolio's own distribution at 8 seeds. Do not ship the global proportional rule.** |
| Cite `simulation-results-strawberry-portfolio.md`'s −$8,158…−$24,204 range | §4.1. Those cells did not all measure the same mechanism. Re-derive before reuse. |
| Fix the bootstrap deadlock (B) for its own sake | §3.3. Real, but only binds at `wheat = 0`, which nothing wants. Record as latent; do not spend runway. |
| Trust a 3-seed scoping result that looks like a clean win, even a health-clean one with lower sd in both arms | §8.1/§8.2. This happened once already in this plan and reversed decisively at 8 seeds. |
| Use the `shifted` portfolio (wheat=8, straw=8) as a trusted baseline in a future plan without re-checking its health | §8.2. It carries an `animals_lost_unfed` defect visible only past 3 seeds, unrelated to whatever else is being tested on top of it. |

---

## 6. Risks

| # | risk | status |
|---|---|---|
| R1 | 3 seeds is scoping-grade | **Materialized in §8**, not merely theoretical: a 3-seed positive reversed at 8 seeds. Nothing in this plan ships on a 3-seed read alone. |
| R2 | Measuring plumbing on the shipped portfolio alone would read falsely neutral | **Avoided by design** — every cell is crossed with the shifted portfolio, which is the method commitment in the header. |
| R3 | Chasing plumbing was the wrong Step 1 | **Partly true, and that is a result.** Two of three blockers do not pay; the exercise's value is that it eliminated them cheaply and surfaced §4, which no amount of reasoning had located in two weeks. |
| R4 | Runway — entry 2026-09-23, final 2026-09-30 | S-1 + S-1b + S-2 cost well under a day of compute. §8.4 names what remains open and unscheduled. |

---

## 7. Closeout (rule 8)

- [x] `docs/research/sim_s1_plumbing.py` — three togglable substrates, `revert_all()`.
- [x] `docs/research/sim_s1_plumbing_factorial.py` — S-1, crossed with the portfolio.
- [x] `docs/research/sim_s1_seed_order_trace.py` — S-1b, instruments `_seed_orders`.
- [x] `docs/research/sim_s2_planting_priority.py` — S-2, the priority-rule factorial.
- [x] `docs/research/sim_s2_priority_attribution.py` — S-2's interleaving trace.
- [x] Results inline in this plan (§2, §3, §4, §8), per the project's plan-document
      pattern.
- [x] `docs/state.md`, `docs/project_log.md` updated after S-1/S-1b and again after S-2.
- [x] `agent/` — **not changed.** Every substrate is a research monkeypatch.

---

## 8. S-2 — the planting-priority factorial: designed correctly, executed, NO-GO

`docs/research/sim_s2_planting_priority.py` crosses the priority rule with the portfolio,
exactly as §4 specified: **absolute** (shipped `_plant_crop`) vs **proportional** (the rule
the function's own docstring claims — *"largest proportional deficit... interleaves
crops"* — but does not implement), crossed with **shipped** (wheat=16, straw=0) and
**shifted** (wheat=8, straw=8).

### 8.1 The 3-seed scoping run looked like a clean, general win — and was not

At 3 seeds, `proportional`/`shipped` (straw untouched) beat the shipped baseline in **both
arms**, with **lower sd in both**: mirror $47,128 → $51,579 (sd $2,814 → $2,068), `pass`
$65,558 → $69,119 (sd $4,940 → $1,345). Nothing about strawberry was involved — this read
as a standalone fix to wheat/melon interleaving, independent of the whole reason S-2 was
built.

### 8.2 At 8 seeds, per rule 7, it reverses

| priority | portfolio | mirror mean | mirror sd | mirror worst | health |
|---|---|---:|---:|---:|---|
| absolute (SHIPPED) | shipped | **$49,834** | $3,311 | $43,898 | CLEAN |
| proportional | shipped | $48,274 (**−$1,560**) | **$7,807** | **$28,598** | CLEAN |
| absolute (SHIPPED) | shifted | $37,384 | $4,922 | $26,848 | **VIOLATION a=3** |
| proportional | shifted | $46,645 (+$9,261) | $2,548 | $42,017 | **VIOLATION a=2** |

`pass`: shipped-portfolio proportional is $67,324 vs $68,221 (−$897), sd $4,874 → $8,078,
worst $61,852 → $46,882.

**The shipped-portfolio cell fails W2g's distribution clause decisively.** sd more than
doubles in both arms and the worst seed falls *below the baseline's own worst* in both —
exactly the failure mode this project's distribution clause exists to catch, and exactly
why a 3-seed reading is scoping, not evidence (stated in §2's own header, and correct to
have stated it). **The control cell still reproduces the recorded baseline to the dollar**
($49,834 / $3,311 / $43,898), so the harness itself is not in question — the earlier
positive reading was 3-seed luck, not a measurement error.

**A second thing 3 seeds missed, independent of the priority rule at all:** the *absolute*
rule's own `shifted` cell (wheat=8, straw=8 — the identical configuration S-1's 3-seed
factorial reported CLEAN) shows `animals_lost_unfed=3` at 8 seeds. **The hard gate
violation was present in 5 of the 8 seeds S-1 did not sample**, not introduced by anything
in S-2. This is recorded here because it means `docs/plans/contested-market-benchmark.md`
and this plan's own §2 both certified a "shifted" cell CLEAN on a sample too thin to see
its own defect — the same lesson as §8.1, arrived at twice.

### 8.3 What survives: the interaction, and the strawberry-planting mechanism, not the fix

- **`peak_straw` moves 2.0 → 5.0 (absolute → proportional) at both 3 and 8 seeds,
  consistently.** S-1b's diagnosis is confirmed: the proportional rule does let strawberry
  win planting slots it structurally could not win before. It still falls short of the
  ask (8), and money on that cell remains a loss vs baseline (mirror −$3,189 at 8 seeds),
  smaller than the additive prediction would suggest (interaction **+$10,820** at 8 seeds,
  even larger than the 3-seed reading's +$3,435) — so the interaction-term claim from the
  local-optimum analysis holds up under more seeds even though the specific fix does not
  pay yet.
- **The proportional rule is not a shippable change as specified.** It regresses the
  distribution on the portfolio that matters most (the one already shipping), and the one
  portfolio where it helps still loses money and still has an unresolved animal-loss issue.

### 8.4 Verdict

**S-2: NO-GO.** Do not adopt the proportional priority rule in any form measured here.
**Do not treat the mechanism finding (§4, S-1b) as invalidated** — the seed-order trace
(16 bought, ~2 planted, 0 budget-limited) is a direct instrumentation result, not a
statistical one, and stands regardless of this section's verdict on the fix. What is
closed is only the specific candidate fix; the diagnosis is not.

**Also closed, as a housekeeping finding:** the `shifted` portfolio cell (wheat=8,
straw=8) needs its own health investigation before it is used as a baseline in any future
plan — it carries an animal-loss defect visible only past 3 seeds, independent of the
priority-rule question this plan was built to answer.

**S-3 / S-3b — executed 2026-08-20, DECISIVE NO-GO. See §9.** The targeted reservation
fix (approved by the user, "onaylıyorum tasarla") correctly repairs S-1b's diagnosed
defect and validates cleanly on an isolated test portfolio — and then fails hard, and for
a new and more severe reason, the moment it is measured against the agent that actually
ships.

---

## 9. S-3 / S-3b — the targeted reservation: correct diagnosis, correct fix, still NO-GO

At the user's direction ("onaylıyorum tasarla"), designed a fix narrower than S-2's global
rule change: **leave `_plant_crop`'s absolute-deficit competition among WHEAT/CARROT/MELON
completely untouched**, and carve out a small, bounded number of planting decisions per day
reserved for STRAWBERRY specifically, spent only while it still has unmet deficit and
available seed. Substrate: `docs/research/sim_s3_strawberry_reserve.py` (`apply(daily_reserve=N)`
/ `revert()`), keyed per-farm by `id(private)`, resetting at each new day. Composes with
nothing else; Step 1 already showed the feed plumbing does not pin strawberry (§3.4).

### 9.1 S-3 — validated cleanly on the `shifted` portfolio (wheat=8, straw=8), 8 seeds

| reserve | mirror mean | mirror sd | mirror worst | health | `pass` mean | `pass` health |
|---:|---:|---:|---:|---|---:|---|
| 0 (=absolute, no-op check) | $37,384 | $4,922 | $26,848 | **VIOLATION a=3** | $56,574 | **VIOLATION a=3** |
| 1 | $44,124 (+$6,740) | $2,543 | $39,891 | CLEAN | $54,743 (−$1,831) | CLEAN |
| 2 | $43,088 (+$5,704) | **$1,417** | $40,694 | CLEAN | $54,846 (−$1,728) | CLEAN |
| 3 | $41,787 (+$4,403) | $2,945 | $37,321 | CLEAN | $55,765 (−$809) | CLEAN |
| 4 | $41,964 (+$4,580) | $2,914 | $37,321 | CLEAN | $55,765 (−$809) | CLEAN |

Control reproduced S-2's `absolute/shifted` cell exactly in both arms — harness validated.
**`peak_straw` reaches the full ask (8.0) at every reserve level ≥ 1**, and the
`animals_lost_unfed=3` defect present at reserve=0 in *both* arms **disappears completely**
the instant any reservation is granted. Mirror gains $4,400–$6,740 consistently; `pass`
gives back a small, shrinking amount ($809–$1,831) as reserve increases. On its own terms,
this looked like the strongest result of the whole Step-1 line.

### 9.2 S-3b — the test that actually decides it: layered on the REAL shipped agent

The `shifted` portfolio was never a shippable candidate — even its best S-3 cell trails
the true shipped baseline by −$5,710 mirror / −$13,478 `pass`, because halving wheat costs
more than any reservation recovers (J-1's factorial already measured wheat alone at 8
tiles as −$5,299 mirror). **The decisive test is the reservation added ON TOP of the
unmodified shipped portfolio** — `portfolio._WHEAT_TILES` left at 16, strawberry added via
the same substrate. `docs/research/sim_s3b_reserve_vs_shipped.py`, 8 seeds, both arms.

| cell | mirror mean | mirror worst | mirror health | `pass` mean | `pass` health |
|---|---:|---:|---|---:|---|
| straw=0 (SHIPPED, control) | **$49,834** | $43,898 | CLEAN | **$68,221** | CLEAN |
| straw=4 reserve=1 | $51,577 (+$1,743) | $31,801 (**−$12,097**) | CLEAN | $61,898 (−$6,323) | **VIOLATION a=7** |
| straw=4 reserve=2 | $47,306 (−$2,528) | $42,035 | **VIOLATION a=14** | $52,806 (−$15,415) | **VIOLATION a=17** |
| straw=8 reserve=1 | $42,865 (−$6,969) | $35,137 | CLEAN | $55,202 (−$13,019) | CLEAN |
| straw=8 reserve=2 | $45,853 (−$3,981) | $30,922 (**−$12,976**) | CLEAN | $55,176 (−$13,045) | CLEAN |

**Control reproduces the recorded baseline exactly in both arms — the harness is not in
question.** Every strawberry cell **loses in the `pass` arm** — the arm that normally
flatters candidates, since there is no opponent contesting the market. Two cells carry
severe hard-gate violations (`animals_lost_unfed = 7 and 17` — an order of magnitude past
anything else this plan has measured) and the one cell with a nominal mirror gain
(straw=4/reserve=1, +$1,743) does it by crashing its worst seed **$12,097 below the
baseline's own worst**, failing W2g on its own.

**The mechanism: every cell drops peak melon from 12.0 to 5–7 tiles.** Reserving planting
slots for strawberry — even a small, bounded number, even leaving wheat fully
untouched — comes almost entirely out of **melon**, not wheat or carrot. Melon is the
second-highest-value line in the shipped portfolio; losing 40–58% of its tiles is not
recoverable by 4–8 tiles of strawberry, and the reservation mechanism has no way to protect
melon specifically, because it only ever intervenes on strawberry's own turn to be
considered — it does not know or care what it is displacing.

### 9.3 Verdict — CLOSED, decisive NO-GO, for a third and different reason

Three independent measurements across this project now agree strawberry cannot be planted
profitably by any mechanism yet tried, each for a **different, specific, confirmed
reason**:

1. **Silent planting starvation** (S-1b) — the shipped absolute-deficit rule never lets a
   small-target crop win a slot. *Real, now fixed by this section's own substrate.*
2. **Melon/wheat displacement at scale** (original `simulation-results-strawberry-portfolio.md`
   sweep, 5/8/15/25/40 tiles) — large allocations win the planting race by starving the
   crops that were winning it.
3. **Melon cannibalization even at a small, correctly-targeted allocation** (S-3b, this
   section) — fixing reason 1 without fixing reason 2 does not help, because *any* extra
   strawberry planting throughput comes out of melon specifically, not out of idle crew
   capacity that doesn't exist (`contested-market-benchmark.md` already established the
   crew is saturated through hour 9).

**Do not attempt a fourth mechanism without first answering why melon is what yields,
specifically** — not wheat, not carrot. That is the one question this whole investigation
line has not yet asked. It is recorded here, unstarted, rather than guessed at.

**`CLAUDE.md`'s standing strawberry note is confirmed correct by an independent path and
should not be revisited without new evidence:** *"the prize is real and we cannot currently
reach it — it needs Layer B throughput, not a Layer A constant."* This plan supplied real
Layer B throughput (S-1b's fix) and it still does not reach — the constraint is one level
deeper than throughput alone.

---

## Appendix — anchors

| what | where |
|---|---|
| the analysis that ordered Step 1 | `docs/analyzes/local-optimum-analysis-2026-08-20.md` §6 |
| plumbing substrates | `docs/research/sim_s1_plumbing.py` |
| S-1 factorial | `docs/research/sim_s1_plumbing_factorial.py` |
| S-1b seed-order trace | `docs/research/sim_s1_seed_order_trace.py` |
| the bootstrap deadlock's original trace | `docs/research/sim_j1_feed_supply_trace.py` |
| the planting priority rule | `agent/routing.py::_plant_crop` (~line 766) |
| S-2 factorial (NO-GO) | `docs/research/sim_s2_planting_priority.py` |
| S-2 interleaving trace | `docs/research/sim_s2_priority_attribution.py` |
| S-3 strawberry reservation substrate | `docs/research/sim_s3_strawberry_reserve.py` |
| S-3 sweep (shifted portfolio, validates the mechanism) | `docs/research/sim_s3_reserve_sweep.py` |
| S-3b sweep (vs real shipped baseline, DECISIVE NO-GO) | `docs/research/sim_s3b_reserve_vs_shipped.py` |
| crew saturation through hour 9 | `docs/plans/contested-market-benchmark.md` §3.3, §4.1 |
| the strawberry range this reframes | `docs/research/simulation-results-strawberry-portfolio.md` |
