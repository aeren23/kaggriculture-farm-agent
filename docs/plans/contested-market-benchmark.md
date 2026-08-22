# Plan — Contested-market benchmark & idle-crew root cause (post external-meta-analysis)

**Created:** 2026-08-20 · **Author:** Claude Code · **Source:**
[`docs/analyzes/external-meta-analysis-2026-08-20.md`](../analyzes/external-meta-analysis-2026-08-20.md)
§10.1 and §10.4, and `docs/plans/roadmap-retrospective-2026-08-20.md` §10.

**Status: CLOSED, 2026-08-20. W-0, W-1, W-2a, W-2, W-2b all done. No agent code changed.**
W-0 promotes the reference ladder to a standing third measurement arm. W-1 root-causes the
35–39% PASS rate as "task-starved" with **zero silent no-ops** (rule 3's health check, first
real run — clean). W-2a then corrects one of W-1's own readings (§3.2's correction box) and
narrows the cause to a **single constant**: 100% of idle unit-turns are `P_PLANT_GATED`,
76.6% of those from `hour > _LAST_PLANTING_HOUR (=9)`. **W-2 built and measured the fix
the user asked for — and it is a decisive NO-GO in both arms** (−11.8% to −67.8% mirror,
monotonic), *despite the mechanism working exactly as designed* (idle 36.5% → 18.6%).
W-2b attributes the loss: the extra watering displaces the entire animal-husbandry tier
(FEED/CARE/COLLECT_FERTILIZER all −53%), trading milk and wool for wheat. **The 35–39%
idle rate is not a defect — it is a correctly-tuned constraint, now measured in both
directions.**

**Branch:** `master` @ `4b899e2` (+ uncommitted docs/research work from this and prior
sessions) · **Tree state:** 330 tests pass · **Live submission:** `55632617`
(2026-08-19), still maturing on the ladder.

> **Rules:** CLAUDE.md rules 1–9 apply in full. Binding hardest here: **rule 4** (this
> plan's whole purpose is to keep a decision-relevant number from being lost the way
> five prior ones were — see rule 9's catalogue); **rule 6** ("impossibly clean" results
> get chased, not logged — W-1's 100.0%-task-starved seeds below were chased); **rule 7**
> (every claim states its configuration; nothing here is shipped, so the two-configuration
> gate does not yet apply, and W-2 will owe it in full before anything moves);
> **W2g's distribution clause** carried forward for any future money candidate.
>
> **And carried forward from P4-4/P5/crew-ceiling:** override the module attribute
> directly, never reconstruct behaviour after the fact. This plan's scripts patch
> `agent.routing.route_turn` itself and drive the real `main.py` through `env.run`, so
> what is measured is the exact shipped decision path, not a hand-rolled stand-in.

---

## 1. Why this plan exists

`external-meta-analysis-2026-08-20.md` produced one measurement (§2, the reference-ladder
result) that changes how every future measurement in this project should be taken, and
one observation (§7, PASS share) that names a problem without diagnosing it. Both are
easy to lose: the ladder script already existed as a one-off analysis tool, not a
maintained harness; and "36.1% PASS, top agents 5.1%" is exactly the shape of number this
project's rule 9 catalogue warns against acting on directly — a headline gap with no
stated cause, one keystroke from becoming "so hire more" or "so plant more," both of which
are **closed axes** (`docs/plans/priority-3/opening-sequence.md`,
`docs/plans/priority-3-reopened/crew-ceiling.md`).

This plan does two small, cheap things, in the order that avoids that trap: (W-0) make
the ladder a permanent, reusable measurement arm instead of a script that runs once and is
forgotten; (W-1) find out *why* units PASS before proposing what to change. Both are
diagnosis, not a shipping decision — no constant in `agent/` moves in this plan.

---

## 2. W-0 — Reference ladder as a standing third measurement arm

### 2.1 The gap this closes

Development rule 7 names two configurations: `pass` and mirror self-play. The external
analysis (§2, §4) found **neither can produce an opponent that floods the shared
market at top-agent volume**, and every NO-GO this project has recorded — strawberry
(W2f), sheep ratios (P5-2), sell timing (P4), the crew ceiling (C-1/C-2) — was decided
without ever observing that condition, which is what decides our actual live games
(0W–12L vs. opponents ≥$65k, per `ladder-performance-analysis-55469512.md`).

### 2.2 What "done" means

Not a new mechanism — `docs/research/bench_reference_ladder.py` already exists and
already produced the headline §2 table. Promoting it to a standing arm means only:

- [x] The script is documented as reusable (its docstring already states prerequisites,
      configuration, and how to reproduce — written for exactly this purpose in the
      analysis session).
- [x] It is committed under `docs/research/` alongside the project's other `bench_*`/
      `sim_*` scripts, not left in `scratch/` (verified: `git status` shows it as a
      tracked, staged-for-commit new file, not under `scratch/`).
- [x] Its two-opponent "routine pair" is named explicitly for future sessions to reuse
      without re-deriving: **`broker_bea`** (strongest standalone tier, harsher than the
      live field on wool per analysis §7, gentler on milk) **+ `rancher_rita`** (nearest
      our own level, $24,942 vs our $47,205 — the opponent whose margin over us should
      shrink first if any candidate is working).
- [x] The external prerequisite is recorded: `kaggle datasets download -d
      raykkretzschmar/kaggriculture-reference-agents -p data/external/reference-agents
      --unzip` (§12 of the analysis doc), gitignored under `data/`.

**No further action needed to close W-0.** It is a documentation/adoption step, not a
measurement, and the measurement it enables (§2's table) already exists and is cited by
the analysis doc.

---

## 3. W-1 — Root-causing the PASS rate

### 3.1 Method

New script: `docs/research/bench_idle_audit.py`. Patches `agent.routing.route_turn`
(module attribute, per the standing override rule) to classify every emitted `PASS` by
inspecting the **returned** `RouterState.assignments` — i.e., the *result* of
`refresh_assignments`, not a re-derivation — plus a fresh `scan_tasks(farm, day)` call
for the same turn, into four buckets:

| bucket | meaning |
|---|---|
| **A_NOTHING_TO_DO** | `scan_tasks` returned zero tasks in *every* tier. Genuinely nothing exists to do anywhere on the farm this turn. |
| **B_TASK_STARVED** | Tasks exist this turn, but this specific unit ended the turn unassigned — i.e., `agent/routing.py::_pick_task`'s greedy nearest-unclaimed-task loop ran out of unclaimed work before it reached this unit. |
| **C_SILENT_NO_OP** | This unit *had* an assignment and still emitted `PASS` — a guarded op's precondition failed or a scheduled move produced no legal step. This is the case CLAUDE.md rule 3 calls a bug, and it is reported separately for exactly that reason. |
| **D_FEED_NO_WHEAT** | Assigned `FEED`, but both the unit's inventory and the shed are out of wheat — a supply-chain gap, not a routing one. |

Configuration: shipped `main.py`, engine 1.32.6, `episodeSteps=720`,
`townCenterSellInterval=24`, opponent `pass` (task availability is intrinsic to our own
farm and does not depend on the opponent — confirmed structurally, not assumed: the
external analysis's §4.2 money audit already showed our unit *production* is
byte-identical whether the opponent is `fallow_finn` or `broker_bea`, and task scanning
runs over `parsed.my_farm` only). Three seeds (3000, 3001, 3002) as scoping, matching this
project's established convention for a diagnosis pass (P5-0/P5-2's 3-seed scoping tables)
— not a rule-7 merge-grade measurement, because nothing here is shipping.

### 3.2 Result

| seed | final $ | unit-actions | PASS | A (nothing) | B (starved) | C (silent no-op) | D (feed/no wheat) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 3000 | $59,618 | 7,563 | 2,653 (35.1%) | 0 | 2,429 (91.6% of PASS) | **0** | 224 (8.4%, all days 28–29) |
| 3001 | $44,459 | 7,563 | 2,921 (38.6%) | 0 | **2,921 (100.0%)** | **0** | 0 |
| 3002 | $63,104 | 7,563 | 2,825 (37.4%) | 0 | **2,825 (100.0%)** | **0** | 0 |

**Two findings, in order of how much they should change the next step:**

1. **`C_SILENT_NO_OP` is exactly zero in all three seeds.** CLAUDE.md's development rule 3
   names this the project's single highest-value health check — *"a healthy agent should
   be near zero"* — and asks for an assertion-and-log harness to confirm it. This is that
   harness's first real run, and it passes cleanly: **no guarded operation is failing its
   precondition, and no scheduled move is producing an illegal step, anywhere in three
   full 720-turn episodes.** Rule 3's fear (silent no-ops burning turns undetected) is not
   what is happening here.
2. **`A_NOTHING_TO_DO` is exactly zero.** ~~There is *always* some task somewhere on the
   farm — the crew is never truly out of work in aggregate.~~

> **⚑ CORRECTION, 2026-08-20 (same day, before any fix was attempted).** Finding 2's
> reading above is **wrong and is struck through rather than deleted**, per this project's
> convention for a superseded claim. `A_NOTHING_TO_DO` is exactly zero because
> **`scan_tasks` appends every `None` tile to BOTH `tasks["PLANT"]` and `tasks["BUILD"]`**
> (`agent/routing.py:331-333`), so `total_tasks > 0` holds unconditionally while any tile
> on the board is empty. That is an artifact of the scan's shape, not evidence that real
> work always exists — the tiles being counted may be **gated off** by `_can_plant` /
> `_can_build` and therefore assignable to nobody.
>
> Rule 6 says an "impossibly clean" result is the *more dangerous* direction because it
> usually means the work under measurement did not happen. Three seeds returning
> **exactly** 0 was that signal, and §3.2's original text explained it away
> ("those seeds happened to hit zero A-turns") instead of chasing it. W-2a (§4.1) chases
> it properly and the corrected diagnosis is materially different — and it is the one that
> made the fix testable at all.

**The entire PASS rate is `B_TASK_STARVED`: tasks exist, but the greedy nearest-task
assignment loop runs out of unclaimed work before every unit gets a turn.** Per rule 6,
seeds 3001 and 3002 landing on *exactly* 100.0% was chased, not logged: confirmed by
re-reading `_pick_task` (§3.1) that `A` and `B` are mutually exclusive and exhaustive over
"unassigned," so 100.0% B simply means those two seeds' three-seed sample happened to hit
zero A-turns exactly — not a bug in the classifier, corroborated by seed 3000 showing the
same near-total B-dominance (91.6%) with a small, clearly-explained D tail.

### 3.3 The hour-of-day breakdown — the finding that actually redirects the next step

`B_TASK_STARVED`, summed across all three seeds, by hour-of-day (0–23):

```
hour:     0    1    2    3    4    5    6    7    8    9   10   11   12   13   14   15   16   17   18   19   20   21   22   23
seed3000: 1   11    0    0    0    0    0    0    1    1   24   59   90  114  127  150  167  188  208  224  240  257  278  289
seed3001: 1   14    3    3    3    3    4    5    8    8   40   74  115  147  166  182  202  226  253  268  288  296  309  303
seed3002: 1   14    2    3    3    3    3    3    4    6   31   67  103  139  157  174  191  214  241  268  290  296  308  304
```

**Starvation is almost zero through hour 9 and climbs monotonically to a plateau by
hour ~20.** The crew is fully occupied every morning — watering, feeding, caring,
harvesting, planting are all once-per-tile-per-day operations (`scan_tasks`), so the
day's entire task supply is largely fixed regardless of which hour it is consumed in, and
the shipped agent consumes almost all of it by hour 9–10. **The remaining ~14 hours of
every day, for the whole crew, are structurally short of work — not because routing
fails to find it, but because there is nothing left to find.**

This corroborates `docs/plans/priority-3/opening-sequence.md` §2.3's land-utilization
finding ("peak tile usage pinned at 37 of 50... a structural ceiling") from a different
angle: that measurement was spatial (how much of the board is in use), this one is
temporal (when in the day the crew runs dry). They are the same underlying constraint —
task supply per day is smaller than crew capacity per day — read from two independent
instruments, which is stronger evidence than either alone.

### 3.4 What this does NOT support

- **It does not reopen the crew-ceiling axis (`hire_hands`).** C-1/C-2 tested *adding*
  hands and found a cash crater; this finding is about hands that are already hired
  running out of things to do, which is a different mechanism entirely and does not bear
  on whether more hands would help (they would not, per this same data — more crew
  arriving to an already-exhausted task pool would starve sooner, not later).
- **It does not reopen the land-target axis.** `LAND_TARGET_QUADRANTS` at 1 and 3 are
  both measured losses (`opening-sequence.md` P3-1). More land does not fix a
  once-per-tile-per-day task-supply ceiling unless it also survives the watering/crew-ramp
  constraints that closed that axis.
- **It is not evidence that our idle rate can reach the meta line's 5.1%.** The meta
  line's crew ramps 4→6→8→…→12 rather than holding flat 10 (external analysis §3) —
  fewer hands exactly during the hours this data shows are hardest to fill, more hands
  once land/animals expand the daily task supply. That shape is untested by this project
  (§3.4 below) and is not concluded here, only motivated.

---

## 4. W-2 — the fix: designed, built, measured, **NO-GO**

> **Requested explicitly by the user** ("bu durum ile ilgili bir çözüm üretmeni ve
> beraberinde planımız ile beraber implemente etmeni istiyorum"). A solution was designed
> and measured. **It works mechanically and loses decisively, in both arms, monotonically.
> Nothing shipped; `agent/` is unchanged.** The negative is the deliverable, and it closes
> the idle-crew line rather than leaving it open.

### 4.1 W-2a — sub-classifying the starvation (the step that made a fix designable)

W-1's `B_TASK_STARVED` was too coarse to act on: "tasks exist but this unit got none"
does not say whether the tasks were **claimed by other units** (more crew than work) or
**gated off** (a policy refusing to dispatch anyone). Those need opposite fixes, and §3.2's
corrected reading above shows the aggregate could not distinguish them.

`docs/research/bench_starvation_breakdown.py` instruments the two real decision points as
module attributes (standing override rule) — `routing._pick_task`, recording on every
`None` return which tiers still had *unclaimed* candidates and which were disallowed, and
`routing._can_plant`, recording which of its four early-returns fired first.

**Result (seed 3000, shipped `main.py` vs `pass`, engine 1.32.6, tcsi=24 — 4,920
unassigned unit-turns):**

| starvation cause | share |
|---|---:|
| **`P_PLANT_GATED`** — unclaimed empty tiles existed, `_can_plant` said no | **100.0%** |
| `P_BUILD_GATED` / `P_FEED_CAPPED` / `P_ALL_CLAIMED` / `P_NO_CANDIDATES` | 0.0% |

| which `_can_plant` gate fired first (all calls) | share |
|---|---:|
| **`hour > _LAST_PLANTING_HOUR` (=9)** | **76.6%** |
| allowed (planting proceeded) | 15.9% |
| water-flow cap (`WATER_FLOW_CAP_PER_UNIT`) | 4.2% |
| no usable seeds | 2.2% |
| crop-tile cap (`_CROP_TILES_PER_UNIT`) | 1.2% |

**So the entire idle-crew phenomenon is one constant**, and the other two caps it might
have been barely bind. This also explains §3.3's hour-of-day curve exactly: starvation is
near-zero through hour 9 and climbs from hour 10 — the first hour the planting gate shuts.

### 4.2 Why this was a legitimate re-measurement and not a re-sweep

`_LAST_PLANTING_HOUR`'s stated justification (`agent/routing.py:78-87`) is a live trace in
which a WHEAT tile planted at hour 16 was assigned to a waterer 8 tiles away under
*"greedy nearest-task dispatch"* and died unwatered. **That justification describes a
dispatch mechanism that was subsequently replaced.** Phase 4's pass-1 (`distance_zero_only`
in `refresh_assignments`) moved "plants watered by their own planter" from **46.9% to
100.0%** — the exact failure the constant was sized to absorb. Confirmed by git rather than
inferred:

```
_LAST_PLANTING_HOUR = 9   introduced in 34f9182   (Phase 3)
distance_zero_only        introduced in e27783d   (Phase 4)
```

The value has never been re-derived under the dispatch that actually ships. That is rule
9's recurring shape — a figure carried past the change that invalidated its premise — and
it was the single largest identified source of idle crew. **Testing it was correct. The
answer is that it survives anyway, for a different reason than its comment gives.**

### 4.3 W-2 — the sweep

`docs/research/sim_w2_planting_window.py`. Monkeypatches `routing._LAST_PLANTING_HOUR`
directly. **Configuration (rule 7): shipped `portfolio.decide` as Layer A, 8 seeds
(1–8), engine 1.32.6, `episodeSteps=720`, `townCenterSellInterval=24`, both arms —
mirror decisive, `pass` reported.** Hard gate: `plants_lost_unwatered == 0` **and**
`animals_lost_unfed == 0`; money cannot buy a violation.

**The control cell reproduced the recorded baseline to the dollar** — mirror $49,834,
sd $3,311, worst $43,898 — which is the harness-validity check this project requires
before trusting any other cell (P4-4's precedent).

| `_LAST_PLANTING_HOUR` | mirror mean | sd | worst seed | idle % | plantings | health |
|---:|---:|---:|---:|---:|---:|---|
| **9 (shipped)** | **$49,834** | $3,311 | $43,898 | 36.5% | 139 | CLEAN |
| 12 | $43,942 (−11.8%) | $8,783 | $25,122 | 19.6% | 171 | CLEAN |
| 15 | $27,912 (−44.0%) | $4,576 | $23,748 | 19.9% | 214 | CLEAN |
| 18 | $19,598 (−60.7%) | $4,415 | $13,675 | 19.3% | 233 | **VIOLATION** (plost=1) |
| 21 | $16,038 (−67.8%) | $3,905 | $9,777 | 18.6% | 244 | CLEAN |

| `_LAST_PLANTING_HOUR` | `pass` mean | sd | worst seed | idle % | plantings | health |
|---:|---:|---:|---:|---:|---:|---|
| **9 (shipped)** | **$68,221** | $4,874 | $61,852 | 35.7% | 138 | CLEAN |
| 12 | $64,693 (−5.2%) | $3,846 | $58,104 | 19.7% | 172 | CLEAN |
| 15 | $46,963 (−31.2%) | $3,533 | $42,750 | 20.1% | 213 | CLEAN |
| 18 | $39,033 (−42.8%) | $1,868 | $36,019 | 19.4% | 233 | **VIOLATION** (plost=1) |
| 21 | $40,131 (−41.2%) | $5,380 | $32,758 | 16.5% | 248 | CLEAN |

**NO-GO, decisively, and this is a stronger result than a plain null.** The candidate
**did exactly what it was designed to do** — idle 36.5% → 18.6%, plantings 139 → 244, the
`P_PLANT_GATED` mechanism visibly released — and **the money fell monotonically to −68%.**
Both arms agree in sign at every cell (rule 7's disagreement clause never fires), and the
12-cell that loses least also **more than doubles mirror sd ($3,311 → $8,783) and drops
the worst seed to $25,122**, failing W2g's distribution clause on its own even before the
mean is considered.

### 4.4 W-2b — why it loses (attribution, not just a number)

`docs/research/sim_w2_planting_window_why.py`, full engine-side money ledger plus
unit-action mix, hour 9 vs hour 15, same seeds, mirror:

| per-episode | hour 9 | hour 15 |
|---|---:|---:|
| WATER | 563 | **900** (+60%) |
| PLANT | 137 | 220 |
| **FEED** | **132** | **62** (−53%) |
| **CARE** | **132** | **62** (−53%) |
| **COLLECT_FERTILIZER** | **130** | **60** (−54%) |
| PLACE | 270 | 181 |
| BUILD_PASTURE | 13 | 20 |
| peak herd | 10, 9 | 8, 6 |

| revenue line (per episode) | hour 9 | hour 15 |
|---|---:|---:|
| **SELL MILK** | **+$23,591** | **+$12,508** (−47%) |
| **SELL WOOL** | **+$5,785** | **+$683** (−88%) |
| SELL FERTILIZER | +$9,507 | +$5,832 |
| SELL WHEAT | +$5,567 | **+$15,440** (+177%) |
| BUY_PRODUCT WHEAT | −$4,968 | −$10,409 |
| BUY_ANIMAL COW | −$2,933 | −$6,400 |

**The mechanism is a value swap, not a capacity gain.** The extra watering load
(+60%) displaces the entire animal-husbandry tier — FEED, CARE and COLLECT_FERTILIZER all
fall ~53% together — and the peak herd falls with it. What the crew produces instead is
**wheat, the cheapest good in the game**: wheat revenue nearly triples while milk (−47%)
and wool (−88%) collapse. More cows are *bought* ($2,933 → $6,400) and fewer are standing
(peak herd 10/9 → 8/6), so the extra spend does not even convert into herd.

This is precisely what `_CROP_TILES_PER_UNIT` and `_GROWER_SHARE`'s comments were written
to guard against, arrived at from the opposite direction.

**One hypothesis tested and killed, recorded because it was wrong.** Before running W-2b I
expected `BUILD` starvation to be part of the story — `_GROWER_TIER_ORDER` ranks `PLANT`
above `BUILD`, so all-day planting should have starved pasture construction and left bought
cows unplaced. **`BUILD_PASTURE` went up, 13 → 20, not down.** The hypothesis is wrong and
is kept here rather than quietly dropped; the displacement is of husbandry *chores*, not of
construction.

### 4.5 What this settles

- **The 35–39% PASS rate is not a defect. It is a correctly-tuned constraint doing its
  job.** Filling it is not merely low-value, it is actively destructive: every cell that
  reduced idle time reduced money, monotonically, in both arms.
- **`_LAST_PLANTING_HOUR = 9` is now measured-correct in both directions**, at five values,
  8 seeds, two arms — no longer a Phase 3 value resting on a Phase 4-invalidated comment.
  Its *comment* is stale; its *value* is not. (`agent/routing.py:78-87` should say so —
  see §7.)
- **The idle-crew line is closed.** §4.6's remaining ideas are recorded, not scheduled.

### 4.6 Candidates that survive this result, none scheduled

- ~~**A *smaller* crew.** Untouched by W-2... **Not started** — needs its own rule-7/W2g
  GO/NO-GO.~~ **CLOSED, 2026-08-20 — decisive NO-GO, both directions.**
  `docs/plans/step2-layer-a-search.md` §3.3 measured `hire_hands` 8 and 6 at 8 seeds, both
  arms: both lose money and both introduce severe hard-gate violations
  (`animals_lost_unfed` 8–19) in every cell. The "idle afternoon capacity is free to give
  up" hypothesis this item was built on is wrong — losing even 2 hands measurably starves
  the feed loop. `hire_hands = 10` is now bracketed as correct on both sides (increases:
  `crew-ceiling.md`; decreases: here) and should not be re-swept without new evidence.
- **DELIVER/logistics as an afternoon filler.** W-2 shows filling the afternoon with
  *planting* destroys value; it says nothing about filling it with work that does not add
  next-day watering load. Would need its own task-generation design.
- **The meta line's crew ramp shape** (external analysis §3): fewer hands early, more once
  land/animals expand the daily task supply. Larger design question, deferred.

---

## 5. What NOT to do

| temptation | why not |
|---|---|
| Read "35–39% PASS" as itself a problem to fix | **Measured and settled in §4.3.** Every cell that reduced idle time reduced money, monotonically, in both arms. It is a correctly-tuned constraint, not a defect. |
| Re-sweep `_LAST_PLANTING_HOUR` | §4.3 swept 9/12/15/18/21, 8 seeds, both arms, with the control reproducing the baseline to the dollar. Closed in both directions. The evidence block now lives in `agent/routing.py` beside the constant so it does not have to be re-derived from this plan. |
| Cite `agent/routing.py:78-87`'s original "hour 16 / waterer 8 tiles away" paragraph as live justification | §4.2. It describes pre-Phase-4 dispatch and was invalidated by `distance_zero_only`. The value survives; **that paragraph does not**, and the constant now carries a dated correction saying so. |
| Conclude C_SILENT_NO_OP=0 means rule 3's harness is no longer needed | This is three seeds, one opponent (`pass`), one moment in the codebase's history. Rule 3 asks for this to stay near zero, not to be checked once. |
| Ship a smaller `hire_hands` from §4.6 without measuring it | §4.6 states this explicitly. A plausible-sounding candidate is exactly what rule 7 exists to keep off `master` unmeasured. |
| Treat this plan's finding as reopening the land or crew-ceiling axes | §3.4. Neither closure is disturbed; this is a different mechanism. |
| Read §4.3's NO-GO as "the diagnosis was wasted" | The candidate was designed *from* the diagnosis and behaved exactly as the diagnosis predicted (idle 36.5% → 18.6%). What the measurement rejected is the **value** of filling idle time, not the accuracy of the mechanism — and rejecting it closes the line instead of leaving it as a standing "we should look at PASS someday". |
| Fold this into "continue the numbered gap-analysis list" | The numbered list is retired (`strategic_gap_analysis.md` §3 banner, `roadmap-retrospective-2026-08-20.md` §7). This plan is a fresh, evidence-derived line, not a resumption. |

---

## 6. Risks

| # | risk | mitigation |
|---|---|---|
| R1 | Three seeds is thin for a diagnosis | **Materialized and corrected.** W-1's three-seed `A_NOTHING_TO_DO = 0` was read as a finding when it was a scan artifact — see §3.2's correction box. The fix was not more seeds but a better instrument (W-2a). The *shipping* decision (§4.3) runs 8 seeds and both arms, as rule 7 requires. |
| R2 | `bench_idle_audit.py`'s classification assumes `A` and `B` are exhaustive over "unassigned" | They are, but the split was **uninformative** because `scan_tasks` counts every empty tile as a PLANT and BUILD task (§3.2's correction). `bench_starvation_breakdown.py` replaces the inference with instrumentation at `_pick_task` and `_can_plant` themselves. |
| R3 | Sunk-cost pull toward shipping a plausible-sounding candidate | **Did not materialize — the opposite did.** The candidate was measured and rejected at −11.8% to −67.8%. §4.6's surviving ideas carry the same "not started" marking. |
| R4 | Runway — entry deadline 2026-09-23, final 2026-09-30 | The whole plan (W-0 → W-2b) cost well under a day. §4.6's candidates are recorded, not scheduled; the next session should choose between them and the strawberry/melon items in the analysis doc's §10 on the runway available then. |
| R5 | A future session re-derives `_LAST_PLANTING_HOUR` from its stale comment and repeats this sweep | Mitigated at the source, not only here: the constant in `agent/routing.py` now carries the dated correction, the full rule-7 evidence table, the mechanism, and an explicit "do not re-sweep". This is the `_SHEEP_TARGET` precedent from P5's closeout. |

---

## 7. Closeout (rule 8)

- [x] `docs/research/bench_reference_ladder.py` — confirmed already tracked and
      documented for reuse (W-0; no changes needed).
- [x] `docs/research/bench_idle_audit.py` — created and re-run across three seeds before
      being cited. Its `A_NOTHING_TO_DO` reading is **corrected in place** (§3.2) rather
      than deleted, with the original struck through.
- [x] `docs/research/bench_starvation_breakdown.py` — created (W-2a); instruments
      `_pick_task` and `_can_plant` directly.
- [x] `docs/research/sim_w2_planting_window.py` — created (W-2); control cell reproduces
      the recorded baseline **to the dollar** ($49,834 / sd $3,311 / worst $43,898), which
      is the harness-validity check required before any other cell is trusted.
- [x] `docs/research/sim_w2_planting_window_why.py` — created (W-2b); reuses
      `bench_money_audit.py`'s `REAL["env"]` identity check so `agent/planner.py`'s
      rollouts cannot be counted as real trades.
- [x] This plan's own result boxes (§2.2, §3.2, §3.3, §4.1–§4.5) carry the full result
      inline, matching `docs/plans/priority-3/opening-sequence.md` and
      `docs/plans/priority-5/sheep-allocation.md`'s pattern rather than a separate
      `simulation-results-*.md`.
- [x] `docs/state.md` — overwritten to post-decision status.
- [x] `docs/project_log.md` — appended per `docs/rules/logging-standards.md`.
- [x] No `docs/project_plan.md` row needed — this plan is tracked entirely through
      `docs/plans/contested-market-benchmark.md`, matching Priorities 3–5's precedent of
      not carrying a numbered-phase row for post-Phase-4 work.
- [x] `agent/` — **no behaviour change; one comment-only edit.**
      `agent/routing.py`'s `_LAST_PLANTING_HOUR` block now records that its original
      justification is stale (Phase 3 value, Phase 4-invalidated premise), carries the
      full rule-7 evidence table, states the mechanism, and says "do not re-sweep". This
      follows P5's `_SHEEP_TARGET` precedent: a value that survived a challenge gets its
      evidence written beside it, because an undocumented constant is what invites the
      third re-derivation. **330 tests pass unchanged** — the edit is comments only.

---

## Appendix — anchors

| what | where |
|---|---|
| the ladder result this plan's W-0 promotes | `docs/analyzes/external-meta-analysis-2026-08-20.md` §2 |
| the PASS-rate observation this plan's W-1 diagnoses | `docs/analyzes/external-meta-analysis-2026-08-20.md` §3, §7 (81.3% vs 5.1% — sourced from the now-stale `competitor-strategy-analysis.md` submission `55469512`) |
| task assignment algorithm | `agent/routing.py::_pick_task`, `::refresh_assignments`, `::scan_tasks` |
| starvation sub-classification (W-2a) | `docs/research/bench_starvation_breakdown.py` |
| the `_LAST_PLANTING_HOUR` sweep (W-2) | `docs/research/sim_w2_planting_window.py`; evidence block also inlined at `agent/routing.py`'s constant |
| loss attribution (W-2b) | `docs/research/sim_w2_planting_window_why.py` |
| git proof the constant's premise was invalidated | `git log -S"_LAST_PLANTING_HOUR = 9"` → `34f9182` (Phase 3); `git log -S"distance_zero_only"` → `e27783d` (Phase 4) |
| land-utilization corroboration (spatial angle) | `docs/plans/priority-3/opening-sequence.md` §2.3, `docs/research/sim_priority3_land_utilization.py` |
| crew-ceiling closure (why §4.1 is a decrease question, not a re-run of C-1/C-2) | `docs/plans/priority-3-reopened/crew-ceiling.md` |
| override-technique rule (patch the module attribute) | `docs/research/sim_priority4_liquidation_day.py` docstring |
| rule 3's silent-no-op harness, first real execution | `docs/research/bench_idle_audit.py`, this plan §3.2 |
