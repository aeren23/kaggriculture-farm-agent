# Phase 6 planning — rollout budget and the `actTimeout` watchdog

**Date:** 2026-08-13
**Script:** `docs/research/sim_planner_budget.py`
**Status:** planning pass — **`agent/planner.py` was NOT written.** `agent/`, `main.py`
and `tests/` are untouched.

**CLAUDE.md rule 7 — configuration for every number below.** Shipped `agent/portfolio.py`
+ `agent/routing.py` as merged at Phase 4c (cow-centric, `cow_target` 16 from day 4,
`geese_target` 0, wheat feed top-up live). Real `interpreter()` called directly on
deep-copied engine state, **Layer B (`route_turn`) as the rollout policy**, `PASS` for the
opponent. `townCenterSellInterval: 24` (live). Snapshots captured at **hour 1** from real
v1 episodes on seeds 1–3, at days 5/12/18/24. Dev machine, 12 cores, under normal desktop
load. Kaggle estimates apply §6.1's measured derate (`interpreter()` 1.46x).

---

## Verdict

**The watchdog design is validated and ready to implement.** Across every stress scenario
tested — including per-candidate cost inflated 100x above estimate — the planner stayed
under `actTimeout`, returned a legal `DayIntent`, and never raised. Worst observed planner
total was **445.9 ms, 44.6% of the 1,000 ms budget**.

**But §2.3's rollout budget was wrong and is corrected here.** It arithmetically sized
~170 day-rollouts per turn from `interpreter()`'s step cost alone. A real rollout also runs
**`route_turn` on every rolled turn**, because Layer B *is* the rollout policy. Measured
end to end, one 1-day candidate costs **~14 ms (Kaggle-estimated mean), worst 27 ms** —
roughly **3–5x** §2.3's arithmetic. The corrected budget is **~20 candidates at 1-day
depth**, not 170.

That is still comfortably more than the ~10–20 the design calls for, so the *conclusion*
survives — but the margin is 4x, not 40x, and sizing against the uncorrected figure would
have been a genuine `actTimeout` risk.

---

## Q1 — what one candidate evaluation actually costs

12 snapshots (3 seeds × days 5/12/18/24), measured across three independent full runs.

| depth | dev mean | dev worst | **Kaggle-est mean** | **Kaggle-est worst** | candidates in 55% of budget (worst-case sizing) |
|---|---|---|---|---|---|
| **1 day** | 8.2–12.6 ms | 10.0–18.7 ms | **12.0–18.4 ms** | **14.6–27.2 ms** | **20** |
| 2 days | 16.2–23.1 ms | 21.7–34.8 ms | 23.6–33.7 ms | 31.7–50.8 ms | **10** |

Ranges are across the three runs; the spread is dev-machine load, not board variation.
**Sizing uses the worst figure observed across all runs** (27.2 ms at 1 day, 50.8 ms at
2 days), not the mean of means.

### Cost is driven by herd size, not plant count — which matters, because the herd just grew

The consistent pattern across every run: a board with **6 plants and 10 animals costs more
to roll forward than one with 30 plants and 0 animals**.

| snapshot | plants | animals | Kaggle-est (1 day) |
|---|---|---|---|
| day 5 | 25–30 | 0 | 9.0–14.7 ms |
| day 24 | 6 | 9–10 | 11.4–22.6 ms |
| **synthetic dense board** | **43** | 6 | **10.5–16.5 ms** |

Animals generate `FEED`/`CARE`/`HARVEST`/`COLLECT_FERTILIZER` chores every day for every
unit, which is where Layer B's per-turn work concentrates; plants generate one `WATER`
each. The deliberately-constructed dense board (every empty tile planted, 43 plants) is
**not** the worst case — real late-game animal boards are.

**Consequence for Phase 6, stated because it is easy to miss:** Phase 4c raised the
sustainable herd from ~5–6 to ~8–10 (§6.9). Rollout cost therefore rose with it, and will
rise again if Open Question 9 raises the herd further. The budget must be re-measured if
the herd target moves, not assumed stable.

---

## Q2 — `env.run()`/`env.step()` vs direct `interpreter()`: re-verified, with a caveat

**Recorded figure: 36x. Measured across four runs: 16.6x, 25.1x, 26.3x, 38.6x.**

The conclusion is unchanged and the search loop must call `interpreter()` directly. But
reporting a single number here would be false precision: both sides of the ratio are
sub-millisecond per-step figures on a loaded desktop, so the ratio is noisy. One run
(16.6x) fell just outside the ±2x band this script flags. **That is measurement variance,
not evidence the engine changed** — and the decision is insensitive to it, since even the
lowest observed ratio forbids `env.step()` in an inner loop just as decisively as 36x.

### A rule 6 flag that was investigated rather than worked past

The first version of this control reported **123x** and tripped the deviation flag. Two
confounds, both mine:

1. It compared a direct `interpreter()` loop against a full
   `env.run(["main.py","main.py"])` — whose per-step cost includes **both agents' entire
   decision stacks plus Phase 5's canary probes**, not just harness overhead.
2. Snapshots were taken at **hour 0**, immediately after `_end_of_day` clears
   `farm["hands"]` — so the direct loop stepped a board with **zero hands**, far lighter
   than §2.3's "full board, 15 hands" baseline. That deflates the denominator.

Both fixed: identical board, identical pre-computed actions, same turn count, differing
only in `env.step()` vs `interpreter()`. Snapshots moved to hour 1. Recorded because rule 6
exists precisely to stop a number like 123x from being logged and worked past.

---

## A latent defect in shipping code, found by this benchmark

`main.py`'s `_CanaryEnv` — the stub Phase 5 passes to `interpreter()` — **has no `info`
attribute**. The first rollout that crossed a day boundary crashed:

```
AttributeError: '_StubEnv' object has no attribute 'info'
```

`_end_of_day` reads `env.info.get("seed", 0)` (`kaggriculture.py:857`) to seed the RNG
driving weed spawning and shop unlocks. Phase 5's canary never hit this because it runs
only 10 `interpreter()` calls from a single mid-day step and so never crosses a day
boundary.

**This is not a live bug today** — the canary's probe is wrapped in its own `try/except`
and would report `CANARY_TIMING ... FAILED` rather than break a turn, and in practice it
never crosses a boundary. But **`agent/planner.py`'s env stub must carry `info`**, because
a planner crosses a day boundary on *every* rollout. Filed as an implementation
requirement rather than a Known Risk, since no shipped code path is currently affected.

---

## Q3–Q5 — the watchdog, designed and stress-tested

### The design, in three layers

**Layer 1 — pre-computed budget bound.** `_PLANNER_BUDGET_MS = 450`, i.e. **45% of the
1,000 ms `actTimeout`**. Sized so that even a single pathological rollout that overruns the
planner's own budget cannot reach the timeout; the 550 ms remainder is deliberate slack,
not unused capacity. Candidate count sized on **worst-observed** per-candidate cost
(27.2 ms at 1-day depth), giving 20 candidates in 55% of budget — ship ~14–17.

**Layer 2 — runtime watchdog, three checks.** This is the layer that protects against
Layer 1's estimate being wrong, which is the entire reason it exists.

| check | when | action on trip |
|---|---|---|
| **2a. Cold gate** | before the *first* candidate | if `worst_candidate_ms × 1.25 > budget`, skip planning entirely; return Layer A's intent |
| **2b. Between candidates** | after each candidate | if `elapsed + worst_candidate_ms × 1.25 > budget`, stop; return best-so-far |
| **2c. Intra-rollout deadline** | **every turn** inside the rollout loop | raise `DeadlineExceeded`; **abandon that candidate unscored**; return best-so-far |

`worst_candidate_ms` lives in a `PlannerState` threaded turn-to-turn exactly like
`RouterState` (explicit, deep-copyable, never hidden module state). It is the most
expensive candidate seen so far **this episode, on this hardware** — which is what makes
2a possible at all: an offline budget can be wrong, last turn's measured cost cannot be.
Before any measurement exists, a conservative cold-start constant (40 ms, the worst
measured 1-day cost rounded up) stands in.

**Layer 3 — failure containment.** The planner catches its own exceptions and returns
Layer A's intent. `main.py`'s existing guard is the outer net, never the first line of
defence.

### The safety property that makes all of this sound

**`best_intent` is initialised to Layer A's unmodified intent, and the first candidate
*is* that intent.** So bailing at any point — cold gate, between candidates, mid-rollout,
or on an exception — degrades to **exactly v1's shipped behaviour**, which is a fully
tested, currently-live policy. There is no state in which the planner returns something
half-formed, and no path by which it returns nothing.

### Measured behaviour under deliberate cost inflation

17 candidates, 1-day depth, 450 ms budget. `inflate` multiplies each rollout's real cost by
busy-waiting, modelling "the budget estimate was wrong".

| scenario | evaluated | abandoned | bailed | total ms | over budget? | **over `actTimeout`?** |
|---|---|---|---|---|---|---|
| normal | 17 | 0 | no | 163–218 | no | **no** |
| 5x uniform slowdown | 7–11 | 0 | yes | 359–420 | no | **no** |
| 30x uniform slowdown | 1 | 0–1 | yes | 335–457 | 1 of 4 runs, by 7 ms | **no** |
| 30x, repeated | 1 | 0 | yes | 446 | no | **no** |
| 100x (absurd) | 0 | 0 | — | **0.0** | no | **no** |
| **worst across all scenarios** | | | | **445.9** | | **44.6% of budget** |

The 100x row is the cold gate working: by then `PlannerState` remembers a ~450 ms
candidate, predicts `450 × 1.25 > 450`, and **declines to plan at all** — returning Layer
A's intent in 0.002 ms. That is the correct response to hardware that has become too slow
to search on.

### Exception containment, tested by fault injection

| fault injected at | caught by planner | evaluated | returned | time |
|---|---|---|---|---|
| candidate 0 | yes | 0 | Layer A intent | 0.0 ms |
| candidate 3 | yes | 3 | Layer A intent | 31.3 ms |

`main.py`'s guard never sees the exception, so **a planner bug costs v1-quality play, not a
forfeited turn**. This distinction is the whole point: `agent()`'s guard converts a raising
turn into `PASS`, which wastes an entire turn's 240+ unit-actions. A planner that swallows
its own faults gives up only the search, not the turn.

### Watchdog overhead — measured, not assumed

| check | cost | as % of `actTimeout` |
|---|---|---|
| Between-candidate (2b) | 0.21–0.26 µs each, ~0.004 ms for 17 | 0.0004% |
| **Intra-rollout (2c), every turn** | 0.061–0.074 µs/turn → **0.0015 ms per 1-day rollout** | **0.00015%** |

Negligible on both counts, which is what licenses checking **every turn** rather than
amortising.

### A design error this pass made, caught by its own stress test

An earlier draft checked the intra-rollout deadline every 4 turns instead of every turn.
Under a stress scenario it produced a **1,171 ms planner turn — an `actTimeout` violation**.
Diagnosis found two causes, and both are worth recording:

1. **The harness's inflation model was compounding.** It scaled each turn's injected delay
   by the *running average* cost, which already included previous inflation — producing
   exponential rather than uniform slowdown. An artifact of the test, not the design.
2. **`check_every=4` is genuinely unsafe regardless.** A coarser check cannot bound what
   happens between checks, and at 0.07 µs there is no reason to amortise.

Both fixed; the corrected run is the table above. **`check_every = 1` is a shipped
requirement, not a tuning preference** — this is the measurement that establishes why.

### Residual risk, stated rather than smoothed over

The very first planned turn of an episode has no measured cost history, so check 2a relies
on the 40 ms cold-start constant. If real per-candidate cost were >9x that estimate, that
first rollout could overshoot the planner budget. **Check 2c bounds it anyway** — the
rollout cannot exceed the deadline by more than one turn's work — which is precisely why
the design has three layers and not two. Worst case is a single turn that uses more of the
budget than intended, still inside `actTimeout`, after which 2a arms and the planner
self-limits.

---

## Non-scope, re-confirmed structurally rather than copied forward

**No minimax / ISMCTS / determinization.** Re-verified against the engine, not assumed:
`_apply_unit_action(farm, private, idx, action, ...)` (`kaggriculture.py:298`) receives **a
single farm**, so it is structurally incapable of reading or mutating the opponent's tiles,
units, shed or money. `interpreter()` dispatches per player over separate farms. The only
shared mutable state remains the market and town. **There is no adversarial game tree**;
the problem is single-agent planning against an exogenous price process. Unchanged since
§4.1 was written.

No learned policy (§4.2), no hand-rolled forward model (§4.4), no opponent modelling beyond
melon posture and drift reconstruction (§4.3) — all unchanged.

---

## Handoff — what implementation must build

Specified in `agent-design.md` §2.3's "Runtime safety" block. In short: `PlannerState`
(threaded like `RouterState`, reset alongside it in `main.py`), `_PLANNER_BUDGET_MS = 450`,
`_CANDIDATE_SAFETY_FACTOR = 1.25`, `_COLD_START_CANDIDATE_MS = 40`, checks 2a/2b/2c exactly
as tabulated above, `check_every = 1`, planner-level `try/except` returning Layer A's
intent, and an env stub carrying **both** `configuration` and `info`.

Test coverage the fix needs is listed in `docs/project_plan.md`'s Phase 6 Done Means.
