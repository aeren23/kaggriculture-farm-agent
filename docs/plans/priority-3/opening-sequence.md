# Plan — Priority 3: Opening Sequence (land deferral & crew ramp)

**Created:** 2026-08-19 · **Author:** Claude Code · **Source:** `docs/research/strategic_gap_analysis.md` §3 Priority 3
**Status:** **CLOSED, 2026-08-19 — both halves resolved, P3-0/P3-1/P3-2 all executed same
day.** Crew ramp dead (P3-0, a record correction — it was already measured 2026-08-15).
Land target swept in both directions and optimal at the shipped value (P3-1, decisive
NO-GO on `= 1`). The one remaining Layer B lever, multi-turn HIRE spikes, implemented,
measured, and reverted (P3-2) — its trigger condition is shown to be effectively
unreachable on the shipped baseline, so there is nothing live left for it to protect.
**No code shipped from this plan** — `agent/constants.py`'s `LAND_TARGET_QUADRANTS`
evidence block is the only durable change (comment only, value unchanged at 2, from P3-1's
closeout). Full detail in each workstream's result box below.
**Branch:** `master` @ `d5f27d2` · **Tree state:** 330 tests pass

> **Rules:** CLAUDE.md rules 1–9 apply in full. Binding hardest here: **rule 9** (a figure
> measured at one scale does not transfer — it applies to this project's *own prior
> rejection* of the crew ramp, see §2.3), **rule 7** (both arms; mirror decisive; a sign
> disagreement is the finding), and **rule 6** as re-learned in W2g — **every report states
> mean, sd, and worst seed**, never a mean alone.

---

## 1. Verdict up front — this priority is ~80% already closed

Priority 3 has two halves. **One is dead, and most of the other is too.** Verified against
the code and the existing measurement record before writing this plan, not assumed:

| half | status |
|---|---|
| **Crew ramp** ("top agents ramp to 14, we sit at flat 10") | **DEAD — measured and rejected 2026-08-15.** Both the mechanism and the premise were wrong. §2.1 |
| **Land deferral** ("defer the day-0 quadrant to day 7") | **Mostly dead.** Blanket day-7 deferral was implemented, measured, and reverted (W2d); `LAND_TARGET_QUADRANTS = 3` was measured and loses. §2.2 |
| **What genuinely remains** | One untested Layer A axis (`LAND_TARGET_QUADRANTS = 1`) and one untested Layer B mechanism (multi-turn HIRE spikes), the latter carrying a rule-9 correction to our own prior rejection. §3 |

**Recommendation:** run **P3-1** (hours, closes the last cheap axis), then **stop and
reassess against Priorities 4/5** rather than automatically proceeding to P3-2. The gap
analysis's "+$1k–3k expected impact" was written when both halves looked open; with the
ramp half refuted, the realistic remaining upside is a fraction of that.

### 1.1 Correction to the record — my own, from earlier today

`strategic_gap_analysis.md`'s Priority 3 update (written 2026-08-19, during the Priority 2
closeout) states *"The **crew ramp schedule half is untouched**."* **That is wrong.** The
crew ramp was measured on 2026-08-15 and rejected —
`docs/research/simulation-results-strawberry-portfolio.md` §3, whose title is literally
"Hire ramp — REJECT, and the premise was a peak-vs-mean misreading." P3-0 below corrects
the gap analysis. Flagged prominently because an uncorrected "untouched" would send the
next session to re-run a sweep that already has an answer.

---

## 2. What was already measured, and what it actually says

### 2.1 Crew ramp — refuted on both the mechanism and the premise

**`hire_hands > 10` is unreachable *through `portfolio.decide`'s intent alone*, which is
why the check below produced no information.** `_hire_orders` returns `[]` unless
`hour == 0`, and at hour 0 issues at most `MAX_MARKET_ORDERS_PER_TURN` = 10 orders.
Measured consequence: `hire flat 12` and `hire flat 14` are **byte-identical** to flat 10
($53,552 in all three).

> ## ⚠ 2026-08-20 — the paragraph below drew the wrong conclusion from a correct measurement
>
> **"Flat 10 stands, measured in both directions" was never true.** Byte-identical results
> are not two measurements of the same quantity — they are proof the mechanism *could not
> vary*, because `_hire_orders` structurally caps at 10 regardless of what
> `hire_hands` asks for. This paragraph read a null instrument as a null result. Two
> candidates being included "so the artifact could not hide as a single unexplained null"
> (below) did not catch this, because both candidates hit the identical structural cap —
> more candidates at the same cap only reproduces the artifact, it does not test past it.
>
> **`docs/plans/priority-3-reopened/crew-ceiling.md` (C-0/C-1) built an ungated multi-turn
> HIRE path that genuinely lifts the ceiling, verified against three explicit checks
> (including an assertion that fails loudly if two candidates ever again come back
> identical), and properly measured 12/14/16 for the first time.** The measurement was
> worth redoing, and **the conclusion this paragraph reached — do not raise flat
> `hire_hands` above 10 — turns out to be correct, but for a real, now-traced reason**: an
> ungated *everyday* ask above 10 pays its full marginal `_fib` cost every single day
> regardless of whether the work exists to justify it, which can crater the opening cash
> reserve to $0 for a sustained multi-day stretch. At `hands_wanted=12` this produced a
> genuine, previously-unmeasured safety failure — `plants_lost_unwatered = 112` across 8
> seeds, because a crew starved to zero cannot water anything it already planted. At 14 the
> loss is severe (−79% mirror money); at 16 the farm goes fully bankrupt (−100%, $0 in
> every one of 8 seeds). **Do not re-cite the byte-identical figures above as evidence
> flat 10 was tested and confirmed — it was not tested. The reopened plan's C-1 result box
> is the actual measurement.**
>
> This does **not** reopen the crew-ramp/spike question in general —
> `crew-ceiling.md`'s C-2 (day-indexed spikes, not a permanent daily ask) is the
> still-open, still-untested axis, precisely because a spike's cost resets nightly and was
> never priced the way this section's flat candidates were.

**The premise was a peak-vs-mean misreading.** `_end_of_day` clears `farm["hands"] = []`
every night, so the dataset's "peak_crew = 14" is a **single-day maximum**, not a standing
crew. On the comparable quantity — mean hands hired per day — **the top band is 8.8 and we
are 9.9. We already hire more per day than they do.** *(This finding is independent of the
byte-identical artifact above and stands unchanged — it is a correction to the dataset's
framing, not a measurement of our own `hire_hands` policy.)*

**Downward ramps lose too:** ramp A `6→10→14` −$992, ramp B `8→12→14` −$2,761, ramp C
`6→8→12→16` −$439 (mirror, seeds 1–3). Every schedule hiring fewer than 10 early loses;
the high ends all clamp to 10, so those were really tests of *reducing* early hiring — this
part of the finding is genuine, since the *downward* legs of these ramps (values ≤10) were
never subject to the `MAX_MARKET_ORDERS_PER_TURN` cap and did vary correctly.

**Do not re-sweep `hire_hands` using this document's own methodology** — it cannot produce
a valid result above 10. Use `crew-ceiling.md`'s substrate instead.

### 2.2 Land deferral — the blanket rule was tried and regressed

| variant | status |
|---|---|
| **Blanket "defer to day 7 for every portfolio"** — Priority 3's literal proposal | **Implemented, measured, reverted same day (W2d).** Introduced `animals_lost_unfed` where the baseline had none: 0→3 mirror, 0→12 `pass`, across 8 seeds. Direct evidence against the universal framing, not merely an untested alternative. |
| **Need-based deferral** (`_opening_seed_bill + LAND_PRICES[0] > STARTING_MONEY`) | **Shipped** as `portfolio._land_target`. A provable no-op on the shipped 3-crop baseline ($2,640 opening vs. $3,000 bank, $360 spare) — it exists for portfolios that need it, and the one that did (S15 strawberry) is now closed. |
| **`LAND_TARGET_QUADRANTS = 3`** | **Measured, loses** under two configurations: −$900 to −$7,520 (`pass`), −$862 to −$10,205 (mirror), and **breaks the health gate outright vs. mirror** at the larger figure. |
| **`LAND_TARGET_QUADRANTS = 1`** | **NEVER MEASURED.** The one open axis. §3. |

### 2.3 New measurement for this plan — the constraint is crew, not land

`docs/research/sim_priority3_land_utilization.py`, shipped `portfolio.decide`, midday
sample, 3 seeds, both arms:

| arm | unlocked | **peak tiles used** | mean used | mean empty |
|---|---|---|---|---|
| mirror | 50 | **37, 37, 37** | 22.9 | 27.0 |
| `pass` | 50 | **37, 37, 37** | 23.1 | 26.8 |

**Two things stand out.**

**(a) Priority 3's premise is confirmed — we cannot fill the land we own.** ~27 of 50 tiles
sit empty at midday, every day, in both arms. That is the "30 tiles empty daily" the gap
analysis cites, independently reproduced.

**(b) But peak usage is `37` in all six runs, identical.** That is not a stochastic outcome
— it is a **structural ceiling**, and it is *not* the land cap (50) and *not* the crop-tile
cap (`_CROP_TILES_PER_UNIT` 4 × 11 units = 44 weighted, plus ~10 structures ≈ 54 > 50).
Something binds at 37 before either. The candidate is **crew throughput**: only
`_GROWER_SHARE` 0.35 × 11 = **3 units** are reserved growers, and every planted tile then
needs watering every day (or every other day for ongoing crops) from the same crew.

**This redirects the priority.** Deferring or shrinking land treats the *symptom* (idle
tiles); the *constraint* is how many tiles 11 units can plant and keep watered. That is
Priority 1's territory (crew throughput), which is where any large remaining gain in this
area lives — and it is worth stating plainly rather than spending the runway re-timing a
purchase that is not what binds.

---

## 3. The work

### P3-0 — Correct the record (documentation, no code, minutes)

Fix `strategic_gap_analysis.md`'s Priority 3 update: replace *"The crew ramp schedule half
is untouched"* with the §2.1 finding and a pointer to
`simulation-results-strawberry-portfolio.md` §3. Add the §2.3 utilization measurement so
the "30 tiles empty daily" claim has a reproducible source inside this repo rather than
only an external dataset.

**Done when:** no document still describes the crew ramp as unmeasured.

> **P3-0 DONE, 2026-08-19.** `strategic_gap_analysis.md`'s Priority 3 section rewritten:
> heading `[PARTIALLY IMPLEMENTED]` → `[MOSTLY CLOSED]`, the false "crew ramp untouched"
> claim replaced with §2.1's finding (and the correction itself flagged in place, so the
> error is visible rather than silently overwritten), the land half's real status recorded,
> §2.3's utilization finding added, and the "+$1k–3k" impact estimate explicitly retired.
> The section now links to this plan.

---

### P3-1 — `LAND_TARGET_QUADRANTS = 1` vs. the shipped 2 (Layer A, cheap, the last open axis)

**The only genuinely untested cheap axis in this priority.** `constants.py`'s own evidence
block argues *"more land is more watering obligation with no more hands"* and swept 2 vs 3
— but never 2 vs 1, so the argument was only ever tested in the direction it already
disfavoured.

**Change:** none shipped yet — this is a **planning-pass measurement first**, per the
established pattern (`docs/research/sim_*` scripts wrap `portfolio.decide`'s output via
`dataclasses.replace`; they do not edit `agent/portfolio.py`). Only if it wins does a
constant change follow.

**The evidence cuts both ways, and that is why it needs measuring rather than reasoning:**
- **For 1:** mean utilization is **22.9 / 50** — below a single quadrant's 25 tiles. The
  second quadrant costs **$1,000 of a $3,000 opening bank** at the moment cash is tightest,
  and a more compact farm shortens every walk, which directly relieves the crew-throughput
  constraint §2.3 identifies as binding.
- **Against 1:** **peak** usage is 37, so a 25-tile cap would clip real, used capacity by
  ~12 tiles at the peak. Whether that costs more than the $1,000 plus the travel saving is
  exactly the open question.

**Measurement:** 8 seeds, **both arms**, shipped baseline portfolio. Report **mean, sd,
worst seed**, `plants_lost_unwatered`, `animals_lost_unfed`, peak herd, and peak tiles used.

**GO if:** mirror is neutral-or-better **and** `animals_lost_unfed == 0` and
`plants_lost_unwatered == 0` **and** mirror sd does not worsen (W2g's distribution clause —
sd ≤ $5,000, worst seed ≥ $40,000 against the current $49,834 / $3,311 / $43,898 baseline).
**NO-GO:** record the negative and close the land axis entirely — with 1 and 3 both
measured against 2, the axis is then fully swept and needs no further attention.

**If the arms disagree in sign:** report it and decide on mirror + health, per rule 7 and
the four-instance precedent. Do not average.

> **P3-1 RESULT, 2026-08-19 — NO-GO, decisive.** `docs/research/sim_priority3_p31_land_target_1.py`,
> 8 seeds, both arms, shipped `portfolio.decide` with `land_target` substituted to 1 wherever
> it would have been `LAND_TARGET_QUADRANTS` (2).
>
> | | mean | sd | worst seed | health |
> |---|---|---|---|---|
> | mirror, `=2` (shipped) | $49,834 | $3,311 | $43,898 | 0/0 |
> | **mirror, `=1` (candidate)** | **$47,001** (−$2,833) | **$11,238** | **$25,762** | **0 / 22** |
> | `pass`, `=2` (shipped) | $68,221 | $4,874 | $61,852 | 0/0 |
> | **`pass`, `=1` (candidate)** | **$61,561** (−$6,660) | $4,504 | $50,833 | **0 / 22** |
>
> **Fails every clause of the GO bar simultaneously.** Money loses in both arms; mirror sd
> more than triples and its worst seed drops $18,136; `animals_lost_unfed = 22` across 8
> seeds in **both** arms (every single seed lost at least 2 animals, up to 5). `peak_used`
> pins at exactly **25** in every run (matching a single quadrant's tile count exactly,
> confirming the cap genuinely binds) against `=2`'s **37** — capping to 25 tiles clips
> real, currently-used capacity by 12 tiles at the peak, and the animals that would have
> stood on those tiles' structures instead have nowhere to go and starve. §2.3's "peak
> usage is 37, not 50" finding does **not** mean 37 is safe to build *down* to — the 12
> tiles between 25 and 37 are load-bearing, not idle margin.
>
> **The land axis is now fully swept in both directions** — `= 3` loses (constants.py's own
> evidence block), `= 1` loses decisively (above), `= 2` (shipped) is the confirmed optimum
> among the three values this project has ever measured. **No further land-target sweeping
> is warranted.** `agent/constants.py`'s `LAND_TARGET_QUADRANTS` evidence block should be
> extended with this result (closeout item, §6).
>
> **Per this plan's own §1 recommendation: stop and reassess against Priorities 4/5 rather
> than proceeding to P3-2 by default.** P3-2 remains explicitly conditional, not started.

---

### P3-2 — Multi-turn HIRE spikes (Layer B, medium risk, **conditional and competing**)

**Do not start this without an explicit decision that it beats Priorities 4/5 for the
remaining runway.** It is the only mechanism that could raise §2.3's 37-tile ceiling, but
it is a real Layer B change in a codebase where the last such line needed five
implement-measure cycles to become merely health-safe.

**The rule-9 correction that reopens it at all.** The 2026-08-15 rejection priced the
upward direction as *"a full season at 14 would cost $29,580 — 58% of our entire output."*
**That prices a permanent 14-hand crew. The top band's behaviour is a spike**, and the cost
resets daily (`_hire_cost` is `fib(hires_today)`, cleared each night). Correctly scaled:

| | cost |
|---|---|
| 10 hands (shipped), per day | $143 |
| 14 hands, per day | $986 |
| **marginal 10→14 for ONE day** | **$843** |
| **three such spike days, all season** | **$2,529** |

$2,529 against a ~$50k output is a very different proposition from $29,580. **This is the
same shape of error rule 9 names, made by this project against its own hypothesis** — a
figure computed at season scale used to reject a proposal made at single-day scale. It does
not resurrect the *ramp* (§2.1's byte-identical and downward-ramp results stand), but the
*spike* was never actually priced correctly, and therefore never actually tested.

**What it requires — all three, and the second is the real risk:**
1. Lift `_hire_orders`' `hour != 0` guard so HIRE can be issued across more than one turn.
2. **Find queue room.** At hour 0 the queue is HIRE (up to 10) + sells; at hour 1 it is
   land/animals/seeds/top-up/sells. Extra HIRE orders compete for the same 10 slots, and
   W2g established that queue *position is spending priority* — so this cannot be added
   without deciding what it displaces, and measuring that.
3. Decide **which days** spike. A spike is only worth $843 if it lands on a day with the
   work to absorb it (mass planting in the opening, or a harvest peak). An unconditional
   spike is just the rejected flat-14 with extra steps.

**Measurement:** 8 seeds, both arms, plus the peak-tiles-used metric from §2.3 — the whole
hypothesis is that the 37 ceiling moves. If tiles-used does not rise, the money question is
moot and the answer is no.

**GO if:** peak tiles used rises **and** mirror money improves **and** health stays clean
**and** mirror sd does not worsen.
**NO-GO:** record it; the crew ceiling is then established as structural rather than a
hiring-policy artifact, which is itself worth knowing for any future Layer B work.

> **P3-2 RESULT, 2026-08-19 — IMPLEMENTED, MEASURED, REVERTED. NO-GO, and it refutes the
> priority's own working hypothesis, not just this mechanism.**
>
> **Implemented exactly as specified above.** `_hire_spike_orders` (a separate, additive
> HIRE call at hour 1, gated on `_growing_tile_weight(farm) >= n_units * _CROP_TILES_PER_UNIT`
> — the same condition `_can_plant` uses to refuse further planting — continuing the day's
> existing fib-cost sequence, spending only the budget left over after land/animal/seed
> orders, positioned to displace only that turn's `SELL` orders if the queue overflows).
> `HIRE_SPIKE_CEILING = 14` added to `constants.py`. 4 new tests, 334 total pass.
>
> **8-seed, both-arm measurement (`docs/research/sim_priority3_p32_hire_spike.py`):
> byte-identical to the control in every single figure, both arms** — mean, sd, worst
> seed, health, and **`peak_used` pinned at 37 in all 32 runs, spike or no spike**.
> `spikes=[0,0,0,0,0,0,0,0]` for every seed in both arms: the mechanism never fired once.
>
> **Traced why, rather than accepting the null result at face value (rule 6's "impossibly
> unchanged" side)** (`docs/research/sim_priority3_p32_trigger_trace.py`, baseline seed 1,
> `pass`): the trigger condition came within 1 unit of firing on exactly one day out of
> 30 (day 2, `plant_weight=37` against a temporarily-lowered `crop_cap=36` because
> `n_units` had dropped to 9 that morning) — and even then, the extra hand was blocked by
> the same early-game cash scarcity W2d already diagnosed, not by anything the spike
> mechanism could fix. **On every other day, the gap between actual plant-tile usage and
> the crop-tile cap ran 14 to 44 units wide** — nowhere close to binding.
>
> **This means the premise behind P3-2 (and arguably behind all of Priority 3's remaining
> land/crew framing) was wrong: `_CROP_TILES_PER_UNIT` was never the mechanism producing
> §2.3's 37-tile plateau on the shipped baseline.** Plant-tile count alone never
> approaches it; the 37 figure (plants **+ structures**) is instead a natural equilibrium
> of crop *targets* (W16/C14/M15 = 45, with CARROT dropping out after
> `STEADY_STATE_DAY`), each crop's own planting cutoff, and the replant cycle time after
> each harvest — not a crew-imposed ceiling that more hands could relieve. P3-1's
> catastrophic result at `LAND_TARGET_QUADRANTS = 1` is not in tension with this: that
> failure came from **animal structures losing physical space** to a shrunk land pool
> (a hard area constraint), not from crew throughput — the two P3 measurements diagnose
> two different constraints (area vs. targets-and-cycling), and neither one is "not enough
> hands."
>
> **Reverted rather than kept as free insurance**, unlike W2a/W2b's precedent: those
> mechanisms are inert on the shipped baseline but do something under a real, still-live
> stress scenario (S15). This mechanism's trigger is now shown to be effectively
> unreachable under **every** scenario this project currently measures — Priority 2
> (strawberry) is closed, and P3-1 already closed the land-target axis — so there is no
> live scenario left for it to protect, and its complexity earns nothing. `git checkout --
> agent/constants.py agent/routing.py tests/test_constants.py tests/test_routing.py`
> restored all four files to `d5f27d2` exactly (confirmed via `git diff --stat`, no
> output); 330 tests pass.
>
> **Priority 3 is now CLOSED in full**, both halves: crew ramp dead (P3-0), land target
> swept and optimal at the shipped value (P3-1), and the one remaining Layer B lever
> (P3-2) shown to have no live trigger condition to act on. No further Priority 3 work is
> warranted without a change elsewhere in the codebase that would make crew throughput —
> rather than targets, cutoffs, or land area — the actual binding constraint.

---

## 4. What NOT to do

| temptation | why not |
|---|---|
| Re-sweep `hire_hands` flat values or ramps | §2.1. Measured in both directions 2026-08-15; 12 and 14 are byte-identical to 10 by construction, every downward ramp loses. |
| Implement "defer land to day 7" as a blanket rule | §2.2. Already implemented, measured, and reverted — it introduced animal deaths the baseline did not have. |
| Re-test `LAND_TARGET_QUADRANTS = 3` | Measured under two configurations; loses in both, and breaks the health gate vs. mirror in one. |
| Treat idle tiles as a *land* problem | §2.3: peak usage is pinned at 37 in all six runs regardless of seed or arm. Land (50) is not what binds; crew throughput is. |
| Cite "+$1k–3k expected impact" as this priority's remaining value | That figure covered both halves. One is refuted; the other is one cheap sweep away from being fully swept. |
| Ship P3-1 on a mean alone | W2g. Mean, sd, worst seed — every report. |

---

## 5. Risks

| # | risk | mitigation |
|---|---|---|
| R1 | P3-1's 3-seed utilization evidence is thin for a shipping decision | P3-1 itself measures at 8 seeds, both arms. §2.3 is scoping evidence for *whether to look*, explicitly not the decision. |
| R2 | `peak_used = 37` identical across six runs might be a measurement artifact (midday-only sample) | If P3-1 or P3-2 depends on the number, re-measure across all hours before acting on it. It is used here only qualitatively ("something below 50 binds"), which the mean-empty figure independently supports. |
| R3 | P3-2 displaces market-queue slots and silently costs more than it gains | W2g's finding that queue position *is* spending priority makes this the predictable failure mode; the plan requires measuring what it displaces, not just whether hands increase. |
| R4 | Runway — entry deadline **2026-09-23**, final **2026-09-30** | P3-0 is minutes, P3-1 is hours. P3-2 is explicitly gated on beating Priorities 4/5 for the remaining time, not assumed to precede them. |
| R5 | Sunk-cost pull toward P3-2 because the rule-9 correction is satisfying | The correction shows the prior rejection was *mis-priced*, not that the spike works. Those are different claims and the plan states only the first. |

---

## 6. Closeout (rule 8)

- [x] `docs/research/strategic_gap_analysis.md` — Priority 3 status corrected (P3-0)
- [x] `docs/state.md` — overwritten to post-decision status
- [x] `docs/project_log.md` — appended per `docs/rules/logging-standards.md` (three
      entries: P3-0/scoping, P3-1, P3-2)
- [x] Results docs under `docs/research/`: `sim_priority3_land_utilization.py`,
      `sim_priority3_p31_land_target_1.py`, `sim_priority3_p32_hire_spike.py`,
      `sim_priority3_p32_trigger_trace.py`
- [x] `agent/constants.py` — `LAND_TARGET_QUADRANTS`' evidence block extended with the
      1-vs-2 result from P3-1 (NO-GO on `= 1`)

`docs/project_plan.md` has no Priority-3 row; this line is tracked through this
`docs/plans/priority-3/` directory, matching how Priority 2 was tracked.

---

## Appendix — anchors

| what | where |
|---|---|
| land utilization measurement (§2.3) | `docs/research/sim_priority3_land_utilization.py` |
| crew ramp rejection (§2.1) | `docs/research/simulation-results-strawberry-portfolio.md` §3 |
| land target 2-vs-3 sweep | `agent/constants.py`, `LAND_TARGET_QUADRANTS`' evidence block |
| need-based land deferral (shipped) | `agent/portfolio.py::_land_target`; `docs/plans/priority-2-cash-crater-recovery.md` W2d |
| blanket-deferral regression | same W2d section — the reverted first implementation |
| HIRE mechanism and cost curve | `agent/routing.py::_hire_orders`, `_cost_to_hire`, `_fib` |
| queue-position-is-spending-priority | `docs/plans/priority-2-w2g-topup-ordering-and-variance.md` §1.1 |
| baseline to beat | `pass` $68,221 (sd $4,874) · `mirror` $49,834 (sd $3,311, worst $43,898), 8 seeds, health 0/0 |
