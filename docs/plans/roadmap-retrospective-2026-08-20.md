# Retrospective — why five gap-analysis priorities shipped almost no code

**Created:** 2026-08-20 · **Author:** Claude Code · **Trigger:** the developer asked why
priorities derived from two high-quality competitor analyses produced one shipped constant
(`ANIMAL_FETCHERS`, ~$750) across five closed priorities, and whether the mistake was made
at the start.
**Scope:** analysis of this project's own process. No agent code changed by this document.
**Verdict up front:** the *sourcing* was sound; the *translation from analysis to priority
list* introduced four specific, traceable errors. And the premise that "nothing shipped" is
itself incomplete — see §1.

---

## 1. First correction — a large improvement did ship, and it is the one the goal asks for

The framing "one code change, otherwise nothing" undercounts what landed. Measured, 8
seeds, both arms:

| | `pass` | `mirror` | mirror sd | mirror worst seed |
|---|---|---|---|---|
| `master` as **submitted** 2026-08-13 (`55469512`) | $70,915 (sd $3,473) | $49,212 | **$14,132** | **$30,926** |
| `master` **today** | $68,221 (sd $4,874) | $49,834 | **$3,311** | **$43,898** |

Shipped across Priorities 1–2: `ANIMAL_FETCHERS = 2`, W2a (WATER-tier urgency triage), W2b
(crop-weighted + same-day water-flow cap), W2d (need-based land deferral), the need-based
hire/feed reserve, W2f-0 (ongoing-crop planting-cutoff fix), and the `_count_plants_lost`
telemetry fix.

**Together they cut mirror sd 4.3× and raised the worst seed by $12,972**, at a mirror mean
that is slightly *higher* than the submitted build's. `CLAUDE.md`'s goal statement is
explicit that this is the thing to optimise:

> *"Target: consistent top-10 finish, optimized for reliable win rate — not maximum score.
> The rating is Elo-like and indifferent to coin margin … so reducing variance beats
> chasing the leaderboard top."*

**This had been sitting unsubmitted for seven days** (last submission 2026-08-13; this
retrospective's session submitted it as `55632617`). The most expensive process failure in
this whole sequence was not a wrong priority — it was earned, verified work not reaching
the ladder.

> **Caveat, stated rather than glossed.** The sd figures above are 8-seed self-play
> measurements, not ladder outcomes. Whether a 4.3× local variance reduction translates
> into rating is **unverified** and will only be answerable once `55632617` accumulates
> episodes. Do not record it as a rating gain until then.

---

## 2. The sourcing was not the mistake

`ladder-performance-analysis-55469512.md` and `competitor-strategy-analysis.md` are both
strong documents. Specifically:

- They measured rather than inferred — 66,000 seat-rows across every rating band, with the
  dataset's own `features.py` definitions used verbatim so our numbers are computed
  identically rather than approximately.
- They caught their own errors. The ladder analysis found that 15 of 40 episodes were
  mislabeled by seat index, which had inverted win/loss and doubled apparent variance; it
  corrected them and cross-verified the fix two independent ways.
- They applied rule 6 and rule 9 *against their own findings* — §3 of the competitor
  analysis exists specifically to show that strawberry's $272 premium is a property of our
  rating bracket, not of the game, and it says so before anyone could act on the flattering
  number.

**The facts they established still stand and were never refuted by any of the five
priorities:** every agent rated ≥1500 plants ~42 strawberry tiles and we plant zero;
`peak_crew` correlates +0.679 with rating (stronger than money at +0.397); we run 36.1%
idle actions against the field's 12.1%.

Nothing in Priorities 2–5 contradicted any of that. What they showed is that **we cannot
currently reach those positions**, which is a different claim.

---

## 3. Four errors in the translation to a priority list

### 3.1 A coupled bundle was decomposed into independent priorities

`competitor-strategy-analysis.md` §7 describes **one** experiment with named dependencies:

> *"The top band funds it by deferring first land to day 7 — so `_LAND_TARGET_QUADRANTS`
> timing is **part of this experiment, not separate**."*
>
> *"**Sell discipline is load-bearing.** … `_sell_orders` sizing and a strawberry entry in
> `SELL_PRICE_FLOORS` are in scope."*
>
> Experiment B (fertilizer): *"**Only worthwhile *with* Experiment A.**"*

`strategic_gap_analysis.md` turned these into **Priority 2** (strawberry), **Priority 3**
(land + crew), **Priority 4** (sell timing) and never scheduled fertilizer at all. Each was
then measured **alone, against the shipped baseline**, and each lost alone.

W2g's hard-won lesson — *sweep one axis at a time or the sign is unattributable* — was
applied to axes the source document explicitly described as complementary. The lesson is
correct for **independent** knobs and wrong for a **funding chain**, and nothing in the
process distinguished the two cases.

*Partial credit where due:* the strawberry line did test carrot-displacement
(`S5 no carrot` is exactly the competitor analysis's recommended funding route). What was
never tested together is strawberry **with** more crew, **with** queue headroom, **with**
the FERTILIZE tier, or **with** day-7 land.

### 3.2 The dependency order was inverted

`simulation-results-strawberry-portfolio.md` §4, written 2026-08-15, states its own
prerequisites in order:

> 1. **Same-day watering capacity for new plantings** — the binding constraint. This is Layer B.
> 2. **Market-order budget** — `_seed_orders` must not be able to truncate the wheat top-up.
> 3. **Only then** an allocation sweep, and only then the FERTILIZE tier.

**Priority 6 ("Market Queue Expansion") is item 2 on that list, and the gap analysis ranks
it `LOW`** — below the priority it gates. Item 1 was partially addressed (W2a/W2b shipped
and are exactly that mechanism), but item 3's "only then" was executed before item 2 at
all.

### 3.3 Priorities 2 and 3 each cite the other's closure as their own justification

This is circular and it is traceable in the log verbatim.

- **Priority 2 (strawberry) closed** because crew throughput is insufficient — hours 0–9
  are 96.4% utilised and every new planting must be watered the same day.
- **P3-2 (multi-turn HIRE, the one mechanism that could raise crew throughput) was
  reverted**, with this stated reason: *"Priority 2 (strawberry, the source of any
  S15-scale stress) is closed NO-GO … There is no live scenario left for this trigger to
  ever fire in."*

Meanwhile `CLAUDE.md` records, correctly: *"**The prize is real and we cannot currently
reach it** — it needs Layer B throughput, not a Layer A constant. Re-test only after Layer
B crew throughput improves."*

So the project knows the dependency, and then closed the throughput axis by measuring it on
a farm that has no strawberry — the portfolio the source analyses say is the wrong one.

### 3.4 `hire_hands > 10` was never measured — a failed experiment was recorded as a null result

This is the most consequential of the four.

`peak_crew` is **the single strongest correlate of rating in the entire 66,000-row feature
set (+0.679)**. The top band peaks at 14; we hold flat 10.

Priority 3 recorded: *"hire flat 12 and hire flat 14 measured **byte-identical** to flat 10
… Flat 10 is measured-correct in both directions."*

**Byte-identical is not evidence that 10 is optimal. It is evidence the experiment could
not run.** `_hire_orders` fires only at `hour == 0` and issues at most
`maxMarketOrdersPerTurn = 10` orders there, so asking for 12 or 14 *returns 10*. Both
"candidates" were the control.

P3-2 then built the mechanism that would lift that ceiling (multi-turn HIRE) — and gated it
behind `_growing_tile_weight >= n_units × _CROP_TILES_PER_UNIT`, a crop-saturation
condition. Its own trace found the trigger came within 1 unit of firing on **1 of 30 days**,
with 14–44 units of slack on the other 29. The mechanism was built, placed behind a door
that never opens on a 3-crop farm, measured as a null, and reverted.

**An unconditional 12/14 crew has never been measured, in either direction.** The record
currently says the opposite.

*Genuine counter-evidence, recorded rather than suppressed:* P3-0's finding that
`peak_crew = 14` is a **single-day maximum** (hands reset nightly via `_end_of_day`) and
that on mean hands/day the top band is **8.8 against our 9.9** is real and well-made. It
substantially defuses "we need a permanently larger crew." But it does not settle the
question, because `total_hires` is 298 for us against 264 for the top band at a *higher*
peak — they concentrate hiring into fewer, larger days. With planting confined to hours 0–9
and same-day watering mandatory, a 14-hand spike on a mass-planting day does work that
flat-10 structurally cannot. That is precisely P3-2's hypothesis and it remains untested.

---

## 4. A loose thread that was closed without diagnosis

W2f-2's final 8-seed strawberry result is **bimodal**, and the result box says so:

> *"three of eight even beat baseline outright (seeds 3, 4, 8) but **seeds 2 and 6
> collapse** ($30,404 and $29,829 against baseline's $46,729 and $51,770) — those two seeds
> alone explain essentially all of the sd increase and the mean loss. **Not investigated
> further:** the plan's own NO-GO branch is to record and close, not diagnose every losing
> seed."*

If a portfolio is simply wrong, all eight seeds degrade. **A 3-win / 2-collapse split is
the signature of an intermittent mechanism firing, not of a bad allocation.** It was closed
undiagnosed.

**One candidate mechanism was checked and eliminated during this retrospective.** The
originally-diagnosed cause — a fourth `BUY_SEED` order truncating the Phase 4c wheat top-up
out of the 10-slot queue, collapsing the herd 10.0 → 7.6 — **cannot explain W2f-2**:
`git show 6ca59e4:agent/routing.py` confirms the queue order at that commit was already
`HIRE → topup → land → animals → seeds → sells`, with the top-up protected ahead of seeds.
So the collapse has a different, still-unknown cause.

> ## ✔ RESOLVED (partially), 2026-08-20 — day-by-day trace of seeds 2, 6 (collapsed) vs
> ## 4, 8 (beat baseline), all under `S5 no carrot` mirror
>
> `docs/research/sim_priority2_w2f2_bimodal_trace.py`. Two things ruled out cleanly, one
> real correlate found, and the full causal chain is **not** fully pinned down — reported
> at that resolution rather than forced further.
>
> **Ruled out:** `plants_lost_unwatered = 0` and `animals_lost_unfed = 0` in **all four**
> traced seeds, collapsed or not. This is not a watering/crew defect and not an animal-loss
> defect — the money loss happens with a completely clean health record.
>
> **Ruled out: not a sudden crash.** Money grows monotonically in every seed. The
> collapsed seeds do not drop — they simply grow **persistently slower** from ~day 19–21
> onward (the point in every traced seed where `straw_tiles` hits 0 and the portfolio
> becomes purely herd + wheat), and the gap compounds daily rather than opening at one
> event: seed 8 nets ~$2,925/day over days 19–29 against seed 2's ~$1,351/day and seed 6's
> ~$1,218/day.
>
> **The confirmation that matters most: this is S5-specific, not inherent seed
> difficulty.** Under the **shipped baseline** (carrot kept, no strawberry) these same
> four seeds sit in a tight band — seed 2 $46,729, seed 4 $49,181, seed 6 **$51,770**
> (second-best of all 8 baseline seeds), seed 8 $49,408. Under `S5 no carrot` the same
> four seeds split into $29,829–$30,404 vs. $52,463–$53,699 — **and the ranking inverts**:
> seed 6 goes from *second-best under baseline* to *worst under S5*. A pre-existing
> "these seeds are just economically worse" explanation cannot produce a rank flip like
> that. Something about removing carrot specifically activates or amplifies a latent
> seed-sensitivity in the post-strawberry herd economy.
>
> **Partial correlate, explicitly not a full explanation:** peak herd reaches **10** in
> the best-performing traced seed (4) but caps at **8** in the other three, including one
> that performs *well* (seed 8, final $52,463) alongside the two that collapse (seed 2,
> seed 6). So peak herd alone does not separate the groups — seed 8 disproves the clean
> "herd cap explains it" story before it can be accepted. The residual factor (herd
> *composition*, cow/sheep split timing, or milk/wool price variance from the mirror
> opponent's own seed-driven trajectory) was not isolated further.
>
> **Reported at this resolution deliberately, not pushed to false precision.** Two real
> hypotheses were eliminated with direct evidence (health record, timing shape) and the
> phenomenon was localized to a specific, checkable window (post-day-19 income rate in the
> herd economy) and shown to be a genuine interaction with S5's carrot removal rather than
> baseline seed variance. The remaining step — why seed 8's herd of 8 outperforms seeds
> 2/6's herd of 8 — would need a further composition-level trace and is left open, matching
> this project's own standard for C-1's parallel unresolved asymmetry (§7's crew-ceiling
> account): stating the boundary of what was established rather than forcing a narrative
> the data does not fully support. **Does not change any decision** — the strawberry line
> remains closed regardless of this mechanism's exact shape, since its actual blocker
> (crew throughput) was independently re-confirmed three times over by the reopened
> Priority 3 line (C-0/C-1/C-2, all NO-GO).

---

## 5. The scale mismatch nobody flagged

Rule 9 was applied rigorously *inside* each priority. It was never applied to the priority
list itself.

| item | projected / measured prize |
|---|---|
| Strawberry (competitor analysis §7) | **+$7k to +$25k (+14% to +50%)** |
| Priority 3 — crew ramp | bounded ~$2,670/season by its own arithmetic |
| Priority 4 — sell timing | **$440/season** total mistiming cost, mirror |
| Priority 5 — sheep ratio | +$447 (disqualified) / −$263 (corrected substrate) |

Priorities 3, 4 and 5 received the same 8-seed, two-arm, multi-workstream treatment as the
one structural change, while their combined ceiling is roughly an order of magnitude below
it. The measurement discipline was uniform where the stakes were not.

---

## 6. What is *not* wrong

Stated explicitly, because the corrective must not overshoot:

- **Every NO-GO was correct for what it tested.** None of the five verdicts needs revisiting
  on its own terms.
- **The rules worked.** Rule 7's two-configuration requirement caught P4-4 shipping a
  constant on a measurement that did not reproduce. W2g's distribution clause caught a
  candidate whose mean rose while its worst seed fell. Rule 9's scale discipline is what
  found the sheep result to be a feed-gate artifact. **These are the reason the process is
  worth keeping, not evidence against it.**
- **The variance work was real and is the goal's own stated objective** (§1).

The failure mode is narrower than "the process is too cautious": it is that a correct answer
to a question asked in the wrong order is still not actionable.

---

## 7. Decisions taken from this retrospective

1. **Submit the current tree.** Done — `55632617`, 2026-08-19 22:17 UTC, bundle rebuilt from
   the working tree (66.2 KiB, `__pycache__` excluded), validated against CLAUDE.md rule 5's
   full checklist from a neutral directory: self-containment test confirmed non-vacuous,
   `env.run` vs `random` and `starter` both `DONE`, $69,077 vs starter's $3,418 against the
   $25,000 gate, worst turn 2.95 ms of 1,000 ms, 330 tests pass, bundle byte-identical to
   the working tree on all ten files.
2. **Reopen the crew ceiling as its own line** — `docs/plans/priority-3-reopened/crew-ceiling.md`.
   It is the strongest rating correlate in the dataset, it has never actually been measured,
   and it is the shared gate for the strawberry line.
3. **Stop advancing `strategic_gap_analysis.md`'s numbered list.** See §8.

---

## 8. On retiring the gap analysis — the precise answer

The developer asked whether we can say the gap analysis "was opened wrong" and stop
advancing it. **Half of that is right, and the distinction matters for what we keep.**

**What is wrong with it:** its *decomposition and ordering*. It converted a dependency
graph into a flat ranked list, ranked a prerequisite (Priority 6, the market-order budget)
below the thing it gates (Priority 2), and gave equal procedural weight to a +50% structural
change and to ±1% constants. Continuing to walk it in order would mean running Priority 6
next as a `LOW` item, when its real content is a gate on work already closed as NO-GO.

**What is not wrong with it:** its *evidence*. §1's ladder position, §2.2's us-vs-top-band
feature table, and the underlying correlations are measured facts sourced from the two
analyses, and they remain the best description this project has of where it stands.

**So the accurate statement is not "the gap analysis was wrong" but "the gap analysis's
priority list is retired; its evidence base is retained."** Recorded that way in the file
itself rather than deleting it, per this project's standing practice for superseded work
(P3-0's crew-ramp correction is the precedent).

**Concretely, from here:**
- Do **not** run Priority 6 as written — its stated problem ("a 4th seed type truncates the
  wheat top-up") is stale; the top-up has been queued ahead of seeds since W2g. Its live
  content — `maxMarketOrdersPerTurn = 10` combined with `_hire_orders` monopolising hour 0
  — is the *same constraint* as the crew ceiling, and is folded into the reopened Priority 3.
- Do **not** treat Priority 7 (Layer C revival) as reachable; it lost 6W–44L on its own
  merits and nothing here changes that.
- **Do** keep citing the two source analyses. They were never the problem.

---

## 9. Priority 6/7 and beyond, checked 2026-08-20 — nothing left to run

Asked explicitly whether Priority 6 and later items are still in scope. Checked, not
assumed:

**Priority 6 and 7 are both already closed, not merely retired-by-banner.** Priority 6 is
folded into `crew-ceiling.md` and **additionally confirmed** by that plan's own
measurement — C-1/C-2's 128 combined episodes recorded **zero** wheat-topup
queue-truncation events, directly testing and refuting the mechanism Priority 6 worried
about, not just noting its stated problem was stale. Priority 7 carries its own verdict in
`strategic_gap_analysis.md` (*"lost 6W–44L. Dormant by strategic ruling"*) and is barred a
second way by `CLAUDE.md`'s architecture decision against reviving search. There is no
Priority 8 (`strategic_gap_analysis.md` §3 ends at 7).

**§4 ("Community Insights We Should Act On") is a separate section the retirement banner
did not cover, and it was checked with the same discipline this session applied to
Priorities 3–5** — verify the premise before treating something as an open opportunity.
Result: every concrete item in §4.2 is already closed by an existing ruling, not merely
unattempted —

- *Fixed asset development plan* — the document already rejects this in its own §6.
- *Cash-buffer liquidity guard* — no defect motivates it on the **shipped** policy (health
  0/0 throughout this session's several hundred measured episodes); the only cash-crater
  harm found was in the *rejected* aggressive-hiring candidates (C-1/C-2 above), a problem
  this project chose not to create rather than one the shipped agent has.
- *Clone preemption* — barred outright by `CLAUDE.md`'s *"Do not build: Predictive
  opponent modelling"* (melon-race detection is the sole named exception, and this is not
  it), and redundant with Priority 4's already-measured sell-timing ceiling (<$500/season).
- *Weed-as-transaction* — already partially implemented; the engine's one-action-per-unit
  model bounds what more it could mean, with no measurement suggesting a live gap.
- *Shop-cycle sell timing* / *Premium liquidation schedule* — already correctly annotated
  tested-NO-GO / shipped-live respectively.

**§4.1 (download and study external datasets) is the one item this checked and did not
close** — not because it is a live gap in the same sense as the others, but because it is
a genuinely open-ended research option: re-mining the same external Kaggle datasets the
two source analyses drew from, now roughly a week stale. It is a legitimate next move if
the project wants a fresh strategic pass, but it is a new, large research task in its own
right, not a small continuation of the numbered list. Both `strategic_gap_analysis.md`
§4.2 and this section record the closure so a future session does not re-open any of these
six items without new evidence, the same protection rule 8 gives the numbered priorities.

---

## 10. §4.1 was then run, and it was not the small thing §9 assumed

§9 closed with "§4.1 remains available if the project wants a fresh strategic pass, but it
is a new, large research task in its own right." It was run the same day. It is a large
task, and it was worth it — but **the characterisation was wrong in a way that matters for
this retrospective's own thesis.**

Full result: [`docs/analyzes/external-meta-analysis-2026-08-20.md`](../analyzes/external-meta-analysis-2026-08-20.md).

§9 (and §4.1 itself) described the work as *re-mining stale external data to refresh a
feature comparison*. What `raykkretzschmar/kaggriculture-reference-agents` actually
contains is a **runnable 10-tier opponent ladder** spanning $3,000 → $164,000 of bank.
Playing it:

- We **beat tiers 0–5 8–0 each**, and **lose 0–32 to tiers 6–9** — $40,751 vs $125,435
  (4 seeds × 2 seats, tcsi=24, engine 1.32.6, shipped `main.py`).
- Against a do-nothing opponent we bank **$70,078**; against the meta line **$40,751**, on
  **byte-identical unit production**. The whole $20,232 gap is realized price. Wool goes
  $5,287 → **$40**.
- Therefore: **development rule 7's two named configurations — `pass` and mirror self-play
  — both structurally lack an opponent that can flood the shared market.** Every NO-GO
  recorded by this project (strawberry W2f, sheep P5-2, sell timing P4, crew ceiling
  C-1/C-2) was decided without ever observing the condition that decides our live games.

**This is the same shape of error this retrospective is about.** §3 catalogued four errors
in translating good analysis into a work plan. This is a fifth, and it was committed by
§9 — *by this document* — six hours earlier: an item was triaged as low-value on the basis
of its description rather than by opening it. §5's "scale mismatch nobody flagged" applies
verbatim; the mis-scaled thing here was the **opponent**, and it was mis-scaled in the
project's measurement harness, not in a dollar figure.

**What it does not change.** No agent code, constant, or test was modified. The prior NO-GOs
are not overturned — they are correctly-measured results whose *arm* is now known to be
incomplete. The analysis doc's §10.1 recommends adopting the ladder as a third arm before
re-testing anything, and its §11 records the boundaries that hold (we do not copy the meta
line — licensing *and* strategy; predictive opponent modelling stays out of scope).

---

## Appendix — anchors

| claim | where to verify |
|---|---|
| variance figures, `master` submitted vs today | `docs/plans/priority-2-w2g-topup-ordering-and-variance.md` §2 |
| "part of this experiment, not separate" | `docs/research/competitor-strategy-analysis.md` §7 Experiment A |
| strawberry's own prerequisite list | `docs/research/simulation-results-strawberry-portfolio.md` §4 |
| P3-2 reverted citing Priority 2's closure | `docs/project_log.md`, P3-2 entry |
| `hire_hands` capped by `maxMarketOrdersPerTurn` | `agent/routing.py::_hire_orders`; `docs/plans/priority-3/opening-sequence.md` §2.1 |
| P3-2's trigger never fires (14–44 units slack) | `docs/research/sim_priority3_p32_trigger_trace.py` |
| W2f-2's undiagnosed bimodal result | `docs/plans/priority-2-w2f-strawberry-sweep.md`, W2f-2 result box |
| queue order at W2f (top-up already protected) | `git show 6ca59e4:agent/routing.py` |
| `peak_crew` r = +0.679 | `docs/research/competitor-strategy-analysis.md` §1 |
