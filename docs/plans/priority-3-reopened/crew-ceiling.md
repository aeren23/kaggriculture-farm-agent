# Plan — Priority 3 REOPENED: the crew ceiling (`hire_hands > 10` has never been measured)

**Created:** 2026-08-20 · **Author:** Claude Code · **Source:** `docs/plans/roadmap-retrospective-2026-08-20.md` §3.4 and §7.2
**Status:** **CLOSED, 2026-08-20. C-0, C-1 and C-2 all done. Decisive NO-GO across every
tested mechanism.** No production code changed. C-1 (flat 12/14/16, permanent ask) failed,
partly via a new traced safety finding (an ungated daily ask can starve the crew to zero
and kill standing plants). C-2 (three day-indexed spike placements — early, delayed-early,
mid-season) also failed, each via a different mechanism (immediate cash crater, attenuated
cash crater, collision with the `_STEADY_STATE_DAY` portfolio transition). **`hire_hands =
10` is now the winner of five independently-designed challenges, not a default that
survived because nothing better was tried** — see C-2's result box for the full account.
C-3 (strawberry re-test) does not proceed; its precondition (a crew lift shipping) was
never met.
**Branch:** `master` @ `4b899e2` (+ uncommitted docs/comment work) · **Tree state:** 330 tests pass ·
**Live submission:** `55632617` (2026-08-19, the variance-reduction build)

> **This plan supersedes `docs/plans/priority-3/opening-sequence.md`'s conclusion on the
> crew axis, and only that.** That plan's land findings (P3-1: `LAND_TARGET_QUADRANTS = 1`
> is a decisive NO-GO; `= 3` already measured and losing) stand unchanged and are not
> reopened. What is reopened is its crew half, for a specific and checkable reason: the
> measurement it relied on **could not have produced a result**, and was recorded as one.

> **Rules:** CLAUDE.md rules 1–9 apply in full. Binding hardest: **rule 6** — the original
> finding was an "impossibly clean" null (three candidates byte-identical) and rule 6 says
> that is the *more dangerous* direction because it usually means the work under
> measurement did not happen, which is exactly what occurred; **rule 7** — both arms,
> mirror decisive; **W2g's distribution clause** — mean, sd, worst seed, every report.
>
> **And carried forward from P4-4/P5:** override by patching the module attribute or
> function directly, never by reconstructing behaviour with `dataclasses.replace` after the
> fact. Assert the techniques agree before running.

---

## 1. Verdict up front — this is a failed experiment recorded as a null result

| the record says | what is actually true |
|---|---|
| *"`hire flat 12` and `hire flat 14` measured **byte-identical** to flat 10 … Flat 10 is measured-correct in both directions."* | **Byte-identical because both candidates *were* the control.** `_hire_orders` issues `min(want, MAX_MARKET_ORDERS_PER_TURN)` = at most **10** orders, and only at `hour == 0`. Asking for 12 or 14 returns 10. Nothing was varied. |
| *P3-2's multi-turn HIRE spike "never fired" → the crew ceiling is structural* | The mechanism was built correctly, then **gated behind a crop-saturation condition that a 3-crop farm never reaches** — its own trace found 14–44 units of slack on 29 of 30 days. It measured its gate, not its hypothesis. |
| *P3-2 reverted because "there is no live scenario left for this trigger to protect"* | The cited reason is **Priority 2's closure** — and Priority 2 closed *because crew throughput was insufficient*. Each priority cites the other's closure. |

**`peak_crew` is the strongest single correlate of rating in the entire 66,000-row feature
set (r = +0.679, against final money's +0.397).** The top band peaks at 14; we hold flat 10.
This is the highest-value untested axis this project has, and the record currently marks it
"closed, do not re-sweep."

**Recommendation:** run **C-0** (make the ceiling liftable at all) and **C-1** (measure a
flat crew above 10 — the experiment that was never run). Everything after that is
conditional on C-1's sign.

### 1.1 The honest counter-evidence, stated before the work starts

P3-0 established two things that are **correct and must not be discarded**:

- `_end_of_day` clears `farm["hands"]` nightly, so the dataset's `peak_crew = 14` is a
  **single-day maximum**, not a standing crew.
- On mean hands hired per day, **the top band is 8.8 and we are 9.9 — we already hire more
  per day than they do.**

**This plan does not claim we need a permanently larger crew.** It claims something
narrower: `total_hires` is **298 for us against 264 for the top band at a higher peak**, so
they *concentrate* hiring into fewer, larger days. With planting confined to hours 0–9
(`_LAST_PLANTING_HOUR = 9`) and same-day watering mandatory (`_new_plant` sets
`consecutive_unwatered = 1`), a 14-hand day does work a flat-10 day structurally cannot —
and the cost resets nightly, so it is cheap to buy occasionally.

**If C-1 shows a flat 12/14 loses, that is a real answer and this axis closes for good** —
which the current record cannot claim, because it never tested it.

---

## 2. Ground truth — read from the code, not the docs

### 2.1 Why 12 and 14 were unreachable

`agent/routing.py::_hire_orders`:

```python
if hour != 0:
    return []
...
for i in range(min(want, constants.MAX_MARKET_ORDERS_PER_TURN)):   # <- caps at 10
```

Two independent caps, both binding:
1. **`hour != 0` → return `[]`.** HIRE is issuable on exactly one turn per day.
2. **`min(want, 10)`.** `MAX_MARKET_ORDERS_PER_TURN` is an engine constant
   (`maxMarketOrdersPerTurn`), verified against engine source by `tests/test_constants.py`.

So `hands_wanted = 14` produces **10 orders**, identical to `hands_wanted = 10`. The
docstring is candid about the design intent — *"only issue it at hour 0 so hour 1's
land/animal/seed orders have queue room this same turn"* — this was a deliberate trade, not
an oversight. But it means the ceiling is a **policy** choice, not the engine's.

### 2.2 The cost of lifting it — `_fib`, reset nightly

Computed from `agent/routing._fib` directly:

| hands | n-th hand costs | cumulative/day | marginal over 10 |
|---|---|---|---|
| 8 | $21 | $54 | — |
| **10 (shipped)** | $55 | **$143** | — |
| 12 | $144 | $376 | **+$233** |
| **14** | $377 | **$986** | **+$843** |
| 16 | $987 | $2,583 | +$2,440 |

**A 14-hand day costs $843 more than a 10-hand day, once.** Three such days across a season
is **$2,529** against a ~$50k output. The 2026-08-15 rejection priced this as *"a full
season at 14 would cost $29,580 — 58% of our entire output"*, which prices a **permanent**
crew and is the rule-9 scale error P3-2's own scoping already identified but never got to
test.

### 2.3 The queue interaction is the same constraint, not a separate priority

At `hour == 0` the queue is: up to **10 HIRE orders** + sells. Ten HIRE orders **fill the
10-slot queue completely**. This is why:

- HIRE cannot exceed 10 (§2.1),
- and `strategic_gap_analysis.md`'s **Priority 6 ("Market Queue Expansion")** describes the
  same pressure from the other side.

**Priority 6 as written is stale** — its stated harm ("a 4th seed type truncates the wheat
top-up") was fixed by W2g, which moved the top-up ahead of seeds
(`HIRE → topup → land → animals → seeds → sells`, verified at `git show 6ca59e4`). Its live
content is exactly the hour-0 HIRE monopoly, and it is folded into this plan rather than run
separately.

### 2.4 What the crew ceiling gates downstream

Recorded so the sequencing argument is checkable, not asserted:

- **Strawberry** (`simulation-results-strawberry-portfolio.md` §1a): every strawberry
  allocation lost because *"the extra plantings land in the window the previous ladder
  analysis measured at 96.4% crew utilisation"* and miss same-day watering. Its own §4
  names Layer B crew throughput as prerequisite **1**.
- **P3-2's saturation trigger** (`_growing_tile_weight >= n_units × _CROP_TILES_PER_UNIT`)
  runs 14–44 units slack on a 3-crop farm. **A 42-tile strawberry position is roughly the
  size that would close that gap** — i.e. the trigger was built for a portfolio that was
  cancelled.

**This plan does not re-open strawberry.** It removes the stated blocker so that a future
decision about strawberry is made on evidence rather than on a circular closure.

---

## 3. The work

> **Configuration (rule 7), fixed here so it cannot drift.** Seeds 1–8, 30 days,
> `townCenterSellInterval: 24` (LIVE), shipped `portfolio.decide` as Layer A, **both arms**
> — `mirror` **decisive**, `pass` reported. Every report prints **mean, sd, worst seed**,
> plus `plants_lost_unwatered`, `animals_lost_unfed`, `shed_discard_events`,
> `silent_no_ops`, **realized mean hands/day, peak hands, peak tiles used, peak herd**.
>
> **Realized hands is a first-class result, not a diagnostic.** The entire failure of the
> 2026-08-15 measurement was reporting money for a candidate that never differed from
> control. **Any cell whose realized hands/day equals the control's is inert and must be
> labelled so, not reported as a null.** A run that cannot show the arms differing has not
> measured anything.
>
> **Baseline to beat:** `pass` **$68,221** (sd $4,874, worst $61,852) · `mirror` **$49,834**
> (sd $3,311, worst $43,898) · health **0/0**.
>
> **Hard gate, never relaxed:** `plants_lost_unwatered == 0` **and**
> `animals_lost_unfed == 0`. Four attempts to relax it across this project, four reverts.
>
> **Distribution clause (W2g, tightened per P4-4):** GO additionally requires **mirror sd ≤
> $5,000** and **mirror worst seed ≥ $43,898** (the baseline's own worst seed).

---

### C-0 — Make the ceiling liftable, and prove the arms differ (**blocks everything else**)

**This is not the experiment. It is the fixture the experiment needs**, and it exists as its
own workstream precisely because its absence is what invalidated the 2026-08-15 result.

**Change (research harness first, not shipped code):** a monkeypatchable
`_hire_orders` replacement that can issue HIRE across more than one turn — the same shape as
P3-2's `_hire_spike_orders`, but **ungated**: no saturation condition, no day condition, just
"keep issuing HIRE until `hands_wanted` is met or money runs out", spread across hours 0 and
1 (and further if needed) so `MAX_MARKET_ORDERS_PER_TURN` stops binding.

Follows `sim_priority5_gate_correction.py`'s pattern exactly: an importable module exposing
`apply(routing)` / `revert(routing)`, so every downstream cell can be measured on both the
shipped and the lifted substrate.

**Queue accounting is mandatory, not optional.** Spreading HIRE into hour 1 competes with
`topup → land → animals → seeds → sells`. Report, per candidate: which orders were truncated,
on how many turns, and at what hour. **W2g established that queue position is literal
same-turn spending priority** — a crew gain paid for by truncating the wheat top-up would
reproduce the exact defect that killed the strawberry line, and must be caught here rather
than misread as a crew result later.

**Done when — all three, and the third is the one that was missing before:**
1. `hands_wanted = 14` produces a realized crew above 10 on at least one measured day.
2. `hands_wanted = 10` through the new path reproduces the shipped baseline **to the dollar,
   per seed**, on both arms (the control must be a genuine control).
3. An assertion in the harness **fails loudly if the two arms ever produce identical realized
   hands** — the `_assert_the_arms_actually_differ()` precedent from
   `sim_phase4_assignment_order.py`, added because this project has now been burned by
   self-comparison twice.

> **C-0 RESULT, 2026-08-20 — ALL THREE CHECKS PASS. Substrate is valid.**
> `docs/research/sim_priority3r_hire_lift.py`, monkeypatching `routing._hire_orders` with
> an ungated multi-turn version (fires hours 0–2, requests HIRE until `hands_wanted` is met
> or money runs out, continuing the `_fib` sequence from the engine's own
> `farm["hires_today"]`).
>
> 1. **PASS.** `hands_wanted=14`, seed 1, mirror: realized `peak_hands = 14` (mean
>    hands/day 10.6) — above the shipped ceiling of 10.
> 2. **PASS.** `hands_wanted=10` through the lifted path, 8 seeds, mirror: mean $49,834,
>    sd $3,311, worst $43,898 — **matches the shipped baseline to the dollar**, `peak_hands`
>    pinned at exactly 10 in all 8 seeds, `topup_truncation_events = 0`,
>    `silent_no_ops = 0`. The control is genuinely a control.
> 3. **PASS.** `hands_wanted=14` realized `peak_hands = [14]×8`, provably different from
>    `hands_wanted=10`'s `[10]×8`. The harness's own `AssertionError` guard did not fire.
>
> **A fourth thing fell out of check 3 that was not asked for and matters more than the
> checks themselves.** `hands_wanted=14`'s 8-seed mirror result: **mean $10,600 (sd $612,
> worst $9,606)** against the $49,834 baseline — a **79% collapse**, with `peak_herd`
> falling to 5–7 (from 9–10) despite `peak_tiles_used` *rising* to 45 (from 37).
> `topup_truncation_events = 0` and `silent_no_ops = 0` throughout — **this is not a queue
> or correctness defect, it is the direct cost of paying for 14 hands every single day of
> the season** ($843/day marginal over 10, uncapped by any day-gating in this ungated
> substrate, ≈$25,290 over 30 days for the 14th hand alone). This is a live preview of
> C-1's flat-14 cell, run here because check 3 required measuring it anyway. **The original
> 2026-08-15 rejection's "$29,580 for a permanent season at 14" framing, which P3-2's
> scoping dismissed as pricing the wrong thing, turns out to be exactly the right frame for
> an *ungated, every-day* ask — it is only wrong for a *spike*.** C-1 runs the full bracket
> to confirm the shape; C-2 (day-indexed spikes, not a daily standing ask) is where §1.1's
> actual hypothesis is tested.

---

### C-1 — Flat crew above 10: the experiment that was never run

**Sweep `hands_wanted` at 10 (control) / 12 / 14 / 16**, on the C-0 substrate, 8 seeds, both
arms.

**16 is included deliberately**, though §2.2 shows it costs $2,440/day: the competitor data
puts the top band at 14, so 16 is the two-sided bracket that makes a win at 14 credible
rather than a boundary artifact. Rule 6's "bound benchmarks on both sides" applied to a
policy sweep.

**Predictions, recorded before the run so they cannot be retrofitted:**
- 12 and 14 should raise realized hands and peak tiles used, at a cost of $233–$843/day.
- 16 should lose on cost alone.
- **The most likely outcome is that all of them lose**, because §2.4's own evidence says the
  crew's *afternoon* is 54.6% idle and the constraint is the hours-0–9 planting window —
  more hands help only if they arrive *before* hour 9, which C-0's multi-turn spreading may
  or may not achieve. **If that is the result, it closes the axis properly for the first
  time**, and that is a genuine outcome, not a wasted pass.

**GO if:** mirror mean improves **and** health 0/0 **and** mirror sd ≤ $5,000 **and** mirror
worst seed ≥ $43,898 **and** no queue truncation of the wheat top-up.
**If the arms disagree in sign:** report and decide on mirror + health. Do not average.
**NO-GO:** record it, **and correct `docs/plans/priority-3/opening-sequence.md` §2.1 and
`CLAUDE.md`'s "Action economy" section**, both of which currently assert flat 10 is
"measured-correct in both directions" on the strength of the invalid measurement. That
correction is owed whichever way C-1 lands.

> **C-1 RESULT, 2026-08-20 — DECISIVE NO-GO, all three candidates, both arms.**
> `docs/research/sim_priority3r_flat_crew.py`, on the C-0-validated substrate, 8 seeds:
>
> | hands_wanted | mirror mean | mirror sd | mirror worst | health | mean hands/day |
> |---|---|---|---|---|---|
> | **10 (shipped)** | $49,834 | $3,311 | $43,898 | 0/0 | 9.9 |
> | 12 | **$19,689** (−60%) | $5,050 | $12,596 | **plost=112 ✗** | 7.4–8.0 |
> | 14 | **$10,600** (−79%) | $612 | $9,606 | 0/0 | 10.5–10.6 |
> | 16 | **$0** (−100%) | $0 | $0 | 0/0 | 2.1 |
>
> (`pass` arm: same shape, $68,221 → $33,051 → $21,599 → $0. `topup_truncation_events = 0`
> and `silent_no_ops = 0` in **every** cell, both arms — this is not a queue-competition
> defect; see below for what it actually is.)
>
> **Every candidate fails the GO bar on mean alone, before sd or worst-seed are even
> considered.** 12 additionally fails the **hard gate outright** (`plants_lost_unwatered
> = 112` across 8 seeds) — automatic NO-GO regardless of money, per this project's
> never-relaxed rule.
>
> **Root cause, traced rather than left as a number** (`sim_priority3r_c1_plost_trace.py`,
> seed 1, mirror, `hands_wanted=12`, day-by-day): with `herd = 0` for the entire opening
> (no animal-order competition at all), **money alone craters from $3,000 to $1 by day 2
> and stays at exactly $0 through day 12** — eleven consecutive days. The mechanism is
> the daily HIRE cost alone: this substrate is deliberately *ungated* (§C-0), so
> `hands_wanted=12`'s cumulative $376/day is paid **every day regardless of whether the
> work exists to justify it**, and the opening bank cannot sustain that alongside seeds
> and land. **During exactly the window money sits at $0 (days 2–12), a farm cannot hire
> even a single hand** (hand #1 costs `_fib(0) = $1`, unaffordable at `$0`) — so any tile
> planted in the brief pre-crater window is abandoned with zero crew, and
> `new_weeds_today` bursts to 7/15/8/3 on days 4–7, precisely the day range a
> same-day-unwatered planting would surface as `WEED` after being abandoned. **This is a
> genuinely new failure mode this project had not previously measured**: an oversized
> *daily, ungated* hiring ask is not merely expensive, it can starve the crew to zero and
> kill standing plants as a side effect — a different mechanism from W2a/W2b's watering
> triage (which governs *routing* hands that exist) or the feed gate (which governs
> *animal* purchases).
>
> **One asymmetry traced but not fully resolved, reported rather than smoothed over:**
> `hands_wanted=12`'s realized mean hands/day (7.4–8.0) is *lower* than `hands_wanted=14`'s
> (10.5–10.6), even though 12 is the cheaper target. 14 does not appear to hit the same
> sustained zero-hands famine 12 does on this seed. The trace above establishes *why 12
> fails* (the cash crater and its downstream plant loss) with direct evidence; it does not
> fully explain why 14's specific trajectory avoids the same multi-day famine despite a
> higher daily cost. Recorded honestly as unresolved rather than forcing a clean
> monotonic story the data does not support — the overall verdict (all three candidates
> lose decisively, 12 also unsafe) does not depend on resolving it.
>
> **NO-GO.** Corrections owed by this result, both executed (§6): `opening-sequence.md`
> §2.1 and `CLAUDE.md`'s "Action economy" section both stated flat 10 was
> "measured-correct in both directions" on the strength of an invalid (byte-identical)
> 2026-08-15 measurement. **That specific justification was never valid — but the
> conclusion it defended turns out to be correct anyway, now for a real, traced reason:**
> an ungated daily ask above 10 is not merely costly at the margin, it risks a cash-driven
> total crew collapse with plant-loss consequences. Both documents corrected to state the
> true mechanism rather than the invalid one.
>
> **C-2 is not ruled out by this result and remains the live open question.** Every
> candidate here was an **everyday, ungated** ask — exactly the policy §2.2 already
> flagged as pricing a *permanent* crew, which C-2's day-indexed spike design was
> explicitly meant to avoid ($843 × 3 ≈ $2,529/season, not $25,290). **What this result
> adds that C-2 must now account for:** the plant-loss mechanism traced above is a
> *cash-availability* effect, not merely a cost one — so a spike design must confirm it
> does not transiently zero out the crew's hiring budget on a day when un-watered tiles
> are standing, not just confirm its *seasonal* cost is small.

---

### C-2 — Concentrated spike days

> **Gate condition overridden, 2026-08-20 — flagged rather than silently applied.** This
> section originally read *"conditional on C-1 being neutral-or-better"*, and C-1 was
> decisively **not** that (−60% to −100%). Proceeding anyway, per the reasoning already
> recorded in C-1's own result box: **C-1's failure mode was specifically that the ask
> was ungated and *permanent*** — the cash-crater mechanism requires paying the elevated
> `_fib` cost *every single day of the season*. A 2–3 day spike is a different policy by
> construction (total cost bounded at $2,529 vs. tens of thousands for a season-long
> ask), and nothing in C-1 tested it. The original gate assumed "if a permanent lift
> fails, a temporary one must too" without that being shown — C-1 shows the opposite is
> plausible: the failure scales with *duration*, not with the target level alone. Treated
> as a live hypothesis, not a foregone conclusion — C-1's plant-loss mechanism is carried
> forward as a specific, checked precondition below, not waved away.

Tests the actual top-band *shape*: fewer, larger days rather than a higher flat line —
`total_hires` 264 at peak 14, against our 298 at peak 10.

**Candidate schedules** (day-indexed, not saturation-gated — that is P3-2's corrected
mistake): spike to 14 on the opening mass-planting days (0–2), on melon/wheat replant peaks,
or a fixed 3-day budget placed by day index. **$843 × 3 = $2,529/season** is the whole cost.

**The new precondition from C-1, checked explicitly, not assumed:** a spike placed on
day 0 competes directly with that day's land purchase ($1,000) for the same $3,000 opening
bank — C-1's crater happened precisely because cash was tightest in the early game.
**Candidates therefore include one placement that avoids day 0 entirely**, to separate "a
spike is inherently unsafe" from "a spike on the single worst possible day is unsafe."

**GO / NO-GO:** same bar as C-1, plus **zero new plant/animal losses on every candidate** —
non-negotiable given what C-1 just found, not merely inherited from the standing hard gate.

> **C-2 RESULT, 2026-08-20 — DECISIVE NO-GO, all three candidates, three distinct failure
> mechanisms. This closes the entire crew-ceiling investigation.**
> `docs/research/sim_priority3r_c2_spike_days.py`, 8 seeds, both arms, mirror decisive:
>
> | candidate | mirror mean | mirror sd | mirror worst | health | mechanism |
> |---|---|---|---|---|---|
> | **control (no spike)** | $49,834 | $3,311 | $43,898 | 0/0 | — |
> | spike d0–2 → 14 | $35,042 (−30%) | $3,015 | $31,808 | **plost=48 ✗** | cash craters to **exactly $0** in all 8 seeds during the window |
> | spike d2–4 → 14 | $39,292 (−21%) | **$15,002** | $13,201 | **plost=31 ✗** | delaying past day 0 *reduces* but does not eliminate the crater (min money $1–5, still effectively zero); sd/worst both catastrophic on their own |
> | spike d15–17 → 14 | $44,497 (−11%) | $4,050 | $35,935 | **alost=6 ✗** | **a new, third mechanism** — plenty of cash (min $11,342–$13,090 in-window), so this is not a cash problem; day 15 is `_STEADY_STATE_DAY`, where `sheep_target` activates and `CARROT` drops out in the same intent transition the spike collides with |
>
> **Every candidate fails outright, and every candidate fails on the hard gate specifically,
> not merely on money.** The precondition this section added over the plan's original
> gate — "separate day-0-specific failure from a general spike problem" — is answered:
> **delaying past day 0 does not fix it** (d2–4 still violates the gate), and even a
> cash-abundant placement finds a *different* way to violate it (d15–17's animal losses).
> There is no placement in the tested set that is simultaneously profitable and safe.
>
> **`pass` arm is markedly more forgiving** (d2–4: plost=0; d15–17: alost=1, both far
> milder than mirror) — exactly the pattern rule 7 exists to guard against. Mirror is
> decisive by this plan's own method box; the `pass` numbers are recorded for completeness,
> not as a reason to reconsider.
>
> **The crew-ceiling investigation is now closed, in full, on real evidence.** Three
> independently-constructed mechanisms were tested — a permanent flat lift (C-1: 12/14/16,
> all fail, one via cash crater), an early spike (C-2 d0–2, fails via the same crater), a
> delayed-early spike (C-2 d2–4, fails via an attenuated version of the same crater), and a
> mid-season spike (C-2 d15–17, fails via a portfolio-transition collision) — and every one
> lost, most on the hard gate itself. **`hire_hands = 10` is not a default that survived
> because nothing better was found; it is now the winner of five independently-designed
> challenges**, which is a categorically stronger claim than this project could make before
> 2026-08-20.

---

### C-3 — Re-test the strawberry line (**conditional on C-1 or C-2 shipping a lift**)

**Explicitly out of scope unless the crew ceiling actually moved.** If it did, the
prerequisite `simulation-results-strawberry-portfolio.md` §4 names as item 1 is met, and
that document states its candidate set *"can be re-run unchanged"*.

Two things must be added that were never built:
- **The strong-opponent arm** (W2f-3, skipped as a deliberate scope decision). Its own note
  says it becomes load-bearing precisely in a re-test after a throughput fix.
- **A diagnosis of W2f-2's bimodal collapse** (3 of 8 seeds beat baseline, 2 collapsed to
  ~$30k, never investigated — retrospective §4). Re-running without knowing what caused that
  would repeat it.

> **C-3 NOT RUN, 2026-08-20.** Neither C-1 nor C-2 shipped a crew lift — every candidate in
> both workstreams was a decisive NO-GO. The precondition this section is gated on was
> never met, so the strawberry line stays closed, for the same reason it was closed
> before: no evidence yet exists that the crew's hours-0–9 planting throughput can be
> raised at all, by any mechanism this project has been able to construct.

---

## 4. What NOT to do

| temptation | why not |
|---|---|
| Cite "flat 12/14 byte-identical to 10" as evidence 10 is right | §2.1. Both candidates returned 10 orders. It is evidence the experiment did not run. |
| Re-run P3-2's spike with its saturation trigger | Its own trace: 14–44 units of slack on 29 of 30 days. The trigger, not the hypothesis, was measured. Use day-indexed schedules (C-2). |
| Price a crew lift at "$29,580 for a season at 14" | §2.2. `_hire_cost` resets nightly. The marginal cost of one 14-hand day is **$843**. |
| Run Priority 6 as a separate line | §2.3. Its stated harm was fixed by W2g; its live content is the hour-0 HIRE monopoly, folded into C-0. |
| Reopen `LAND_TARGET_QUADRANTS` | P3-1 closed it in both directions (1 loses decisively, 3 loses, 2 optimal). Untouched by this plan. |
| Claim we "need" a 14-hand standing crew | §1.1. On mean hands/day we already exceed the top band (9.9 vs 8.8). The claim under test is *concentration*, not level. |
| Report a cell whose realized hands match the control | §3's method box. That is the exact failure being corrected. Label it inert. |
| Ship a crew gain that truncates the wheat top-up | C-0's queue accounting. That is the mechanism that killed strawberry, arriving from a different direction. |

---

## 5. Risks

| # | risk | mitigation |
|---|---|---|
| R1 | C-0 spreads HIRE into hour 1 and silently displaces the wheat top-up, and the crew gain is scored as a win while the herd quietly falls | Queue truncation is a **required reported result** in C-0, and peak herd is in the standard metric set. W2g's precedent makes this the predictable failure mode. |
| R2 | More hands arrive after hour 9 and cannot help the planting window at all | Report realized hands **by hour**, not just per day. If the lift lands in the afternoon, the money result is uninterpretable and the finding is "the ceiling is not where the value is." |
| R3 | Sunk-cost pull toward finding a win, because this plan argues the axis was closed wrongly | §1.1 records the counter-evidence up front, and §C-1 predicts a likely loss **before** measuring. The correction owed on a NO-GO (to `opening-sequence.md` and `CLAUDE.md`) is written into C-1's own NO-GO branch so it is not skipped. |
| R4 | This turns into a strawberry re-litigation by the back door | C-3 is explicitly gated on a lift actually shipping, and carries two named prerequisites of its own. |
| R5 | Runway — entry deadline **2026-09-23**, final **2026-09-30** | C-0 is the only structural build; C-1 is a sweep. C-2/C-3 are conditional. A live submission (`55632617`) is already banked, so this work is upside, not a dependency. |
| R6 | `55632617` scores worse than `55469512` and invalidates the variance premise | Independent of this plan, but check it before C-2 spends further runway. The variance argument is a *hypothesis about the rating*, flagged as unverified in the retrospective §1. |

---

## 6. Closeout (rule 8)

- [x] `docs/plans/priority-3/opening-sequence.md` — §2.1 corrected in place (dated
      annotation, original text preserved below it), stating byte-identical results were
      proof the mechanism could not vary, not a confirmed optimum
- [x] `CLAUDE.md` — the "Action economy" section's claim corrected to distinguish
      *unreachable through `_hire_orders`* from *measured and rejected*, with the real
      C-1 numbers in place of the invalid ones; the adjacent "curve turns sharply past
      ~12" line annotated as now-confirmed rather than predicted
- [x] `docs/research/strategic_gap_analysis.md` — Priority 6 marked folded into this plan;
      its queue-truncation concern explicitly confirmed moot (0 events across 64 episodes),
      not merely asserted stale
- [x] `docs/state.md` — overwritten to post-decision status, C-2's closure and the whole
      investigation's final verdict included
- [x] `docs/project_log.md` — appended: one entry for C-0/C-1, one for C-2 and the final
      closure
- [x] Scripts under `docs/research/`: `sim_priority3r_hire_lift.py` (C-0 substrate + the
      arms-differ assertion), `sim_priority3r_flat_crew.py` (C-1),
      `sim_priority3r_c1_plost_trace.py` (anomaly trace), `sim_priority3r_c2_spike_days.py`
      (C-2) — all run end to end this session, not merely written (P4-4's precedent)
- [x] `agent/routing.py` — **not touched, correctly, and finally settled.** No candidate
      across C-1 or C-2 shipped. `_hire_orders`' docstring accurately describes the
      shipped code as it stands; no rewrite is owed.

**Checked:** `docs/project_plan.md` has no Priority-3 row; this line is tracked through
`docs/plans/priority-3-reopened/` alone.

---

## Appendix — anchors

| what | where |
|---|---|
| why this plan exists | `docs/plans/roadmap-retrospective-2026-08-20.md` §3.4 |
| the superseded crew conclusion | `docs/plans/priority-3/opening-sequence.md` §2.1 |
| the cap itself | `agent/routing.py::_hire_orders`; `constants.MAX_MARKET_ORDERS_PER_TURN` |
| cost curve | `agent/routing._fib`; §2.2 above |
| P3-2's mechanism and its dead trigger | `docs/research/sim_priority3_p32_hire_spike.py`, `sim_priority3_p32_trigger_trace.py` |
| `peak_crew` r = +0.679 | `docs/research/competitor-strategy-analysis.md` §1 |
| peak-vs-mean correction (counter-evidence) | `docs/research/simulation-results-strawberry-portfolio.md` §3 |
| strawberry's prerequisite list | same file, §4 |
| queue position = spending priority | `docs/plans/priority-2-w2g-topup-ordering-and-variance.md` §1.1 |
| monkeypatch-not-`replace` precedent | `docs/research/sim_priority5_gate_correction.py` docstring |
| arms-differ assertion precedent | `docs/research/sim_phase4_assignment_order.py` |
| baseline to beat | `pass` $68,221 (sd $4,874, worst $61,852) · `mirror` $49,834 (sd $3,311, worst $43,898) |
