# Phase 6 implementation — the planner works, and it loses

**Date:** 2026-08-14
**Scripts:** `docs/research/sim_planner_scoring.py`, `docs/research/sim_phase6_acceptance.py`
**Status:** implemented, measured, **shipped disabled** (`main._PLANNER_ENABLED = False`).

**CLAUDE.md rule 7 — configuration for every figure.** Shipped `agent/portfolio.py` +
`agent/routing.py` as merged at Phase 4c (cow-centric, wheat feed top-up live), real
`interpreter()` on deep-copied state, Layer B as the rollout policy, `PASS` opponent for
the rollout's other side, `townCenterSellInterval: 24` (live), dev machine. Head-to-head
runs both players through the identical stack in one episode and vary **only** whether
`planner.plan` may substitute an intent.

---

## Verdict

**Every mechanical requirement is met. The primary gate is not, and not narrowly.**

| requirement | result | |
|---|---|---|
| `actTimeout` never violated | worst full turn **437.4 ms** of 1,000 ms, across 50 episodes / ~36,000 turns | **PASS** |
| Watchdog under injected cost inflation | worst **360.7 ms**; 100x case declines to plan in 0.0 ms | **PASS** |
| ≥14 candidate evaluations per decision | **14.4** | **PASS** |
| Health: no-ops / plant losses / shed discards | 0 / 0 / 0 | **PASS** |
| Health: animal losses | **68** across 50 episodes (v1 baseline: 0) | **FAIL** |
| **v2 beats v1 in ≥60% of 50+ episodes** | **6W–44L–0T, 12.0%** | **FAIL** |
| Final money ≥ $76,700 vs `starter` | shipped agent is v1 at **$69,208** | **N/A — v2 not enabled** |

**The planner is not broken. Its objective is.** The search faithfully optimises the score
it is given; that score cannot see past the rollout horizon, and this game's economy has
2–10 day production lead times. Recommendation: **do not enable Layer C.** Ship the
machinery, keep the switch off, fix the objective in a v2.1.

---

## The head-to-head, in full

50 episodes, seeds 1–50, v2 as player 0 and v1 as player 1 in the same episode.

| | value |
|---|---|
| Record | **6W–44L–0T** (12.0%) |
| v2 mean / v1 mean | **$48,025** / **$53,721** |
| Mean delta | **−$5,696** (sd $4,646, median −$6,524) |
| Delta range | −$16,001 … +$5,181 |
| Candidates evaluated | 432/episode over 30 planning turns = **14.4/decision** |
| Bails / skips / abandons / faults | 18 / 0 / 0 / 0 |
| Worst plan / worst full turn | 433.6 ms / **437.4 ms** (budget 450, timeout 1,000) |
| Health (v2 side) | 0 no-ops, 0 plant losses, **68 animal losses**, 0 shed discards |

The mean delta is **1.2 sd below zero** and the median is worse than the mean, so this is
not a variance story. v2 wins 6 seeds; it loses 44.

> Both means are far below the ~$69k v1 posts against `starter`, because head-to-head *is*
> mirror self-play and both players contest the same market. That is the intended
> comparison and matches every prior mirror measurement in this project.

---

## Why: the objective cannot see past the horizon

The first implementation scored `money + shed liquidation` over a 1-day rollout. It lost by
**$11,312** over 4 seeds, 0/4. Dumping the chosen adjustment per day showed the mechanism
immediately — **every single choice was a disinvestment**:

```
day 0-14   land_target=1    (do NOT buy the second quadrant)   48 picks
day 8+     hire_hands=8     (hire fewer hands)                 57 picks
day 20+    sheep_target-1   (do NOT buy a sheep)                7 picks
```

Buying land costs $1,000 now and produces nothing inside a 24-turn window, so not buying
scores higher — always, on every seed, regardless of how good the purchase is across the
remaining season. Layer A's `land_target = 2` was validated over *full* seasons (§2.4b).
A 1-day horizon overrides it with a strictly worse answer, and does so confidently.

### Two hypotheses, separated by measurement

| arm | mean (4 seeds) | Δ vs v1 | seeds better | dominant picks |
|---|---|---|---|---|
| **v1 control** | **$68,608** | — | — | — |
| H0: 1-day, money only *(first implementation)* | $57,295 | −$11,312 | 0/4 | `hire_hands=8` ×57, `land_target=1` ×48 |
| H1: 2-day, money only | $56,458 | −$12,150 | 0/4 | `land_target=1` ×52 |
| H1: 3-day, money only | $57,136 | −$11,471 | 0/4 | `land_target=1` ×49 |
| H2: 1-day, capital credited | $60,674 | −$7,933 | 0/4 | `hire_hands=8` ×108 |
| H2: 2-day, capital credited | $62,204 | −$6,404 | 0/4 | `hire_hands=8` ×113 |
| H3: 1-day, capital + standing yield | $50,628 | −$17,979 | 0/4 | `BASELINE` ×52 |
| **H3: 2-day, capital + standing yield** *(shipped config)* | **$70,661** | **+$2,054** | **3/4** | `hire_hands=8` ×88 |

**H1 (horizon) is refuted.** Deeper rollouts with a money-only score are no better and
sometimes worse. Depth alone does not buy foresight.

**H2 (accounting) is confirmed and partial.** Crediting capital at acquisition cost — not
at projected future output — recovers $3.4k–$5.7k and collapses `land_target=1` from 48
picks to 4. It is not a value function (§4.2) or a forward model (§4.4); it is the refusal
to book a $400 loss for a transaction that exchanged $400 of cash for a $400 asset.

**H3 adds the other half of the same correction.** `yield_units` sitting on a tile is
realised production that differs from shed stock only in location; valuing it identically
is the same arithmetic, not a forecast. At 2-day depth this is the only arm that beats v1.

### And then it loses anyway

H3 at 2-day depth was the shipped configuration, and against `PASS` on 4 seeds it measured
**+$2,054, 3/4**. Against a real opponent over 50 episodes it measures **−$5,696, 6/50**.

**This is the fourth time in this project that a `pass`-arm gain has failed to survive
mirror play** — after the cow, sheep and feed-gate passes each recorded the same lesson.
+$2,054 against a sd of $3,893 on 4 seeds was inside noise and should not have been read as
a win; the 50-episode mirror arm is what settles it.

### The residual leak, and why fixing it is out of scope

`hire_hands=8` remains the dominant pick (88 of 120) even in the best arm, and it is the
same myopia one axis over. Hands cost cash *today* and produce goods *days* later. Capital
crediting fixed the asset half; there is no equivalent credit for "work done today that
pays later" short of estimating unharvested future growth — which **is** a value function,
and §4.2 defers those to v3.

The 68 animal losses have the same root: fewer hands means feeding rounds get missed.

---

## What does work, and is worth keeping

The expensive, reusable machinery is correct and independently re-verified **against the
shipped module, not the research prototype**:

| scenario (cost inflation on real rollouts) | evaluated | bail | skip | ms | > timeout? |
|---|---|---|---|---|---|
| normal | 15 | 0 | 0 | 174.1 | no |
| normal (2nd) | 15 | 0 | 0 | 178.4 | no |
| 5x slower | 5 | 1 | 0 | 342.8 | no |
| 30x slower | 1 | 1 | 0 | 360.7 | no |
| 30x again | 0 | 0 | **1** | **0.0** | no |
| 100x absurd | 0 | 0 | **1** | **0.0** | no |

Worst **360.7 ms (36.1% of `actTimeout`)** against the design pass's projected 445.9 ms
(44.6%). The gap is favourable and explained: deduplication trims the set to 15 candidates
from 17, and the cold gate arms one turn earlier. Well inside rule 6's tolerance, in the
safe direction.

**All three checkpoints and both containment guards were proven to discriminate** by
deleting each in turn and confirming its test goes red:

| guard removed | its test |
|---|---|
| cold gate | **FAILED (good)** |
| between-candidate check | **FAILED (good)** |
| intra-rollout deadline | **FAILED (good)** |
| exception containment | **FAILED (good)** |
| candidate deduplication | **FAILED (good)** |
| *(all restored)* | suite green |

> The between-candidate test **did not** discriminate on the first attempt: with that check
> deleted, the intra-rollout deadline caught the overrun instead and every assertion still
> passed. The two guards are indistinguishable by outcome — they differ only in that the
> intra-rollout path *abandons a partly-run candidate*. Asserting `candidates_abandoned
> == 0` pins the bail to the between-candidate check specifically. Recorded because a test
> that passes for the wrong reason is this project's most expensive recurring failure.

---

## Defects and surprises found along the way

**`main.py`'s `_CanaryEnv` was missing `info`** — `_end_of_day` reads
`env.info.get("seed", 0)` (`kaggriculture.py:857`). Fixed in both the canary stub and the
planner's own. Flagged as latent by the design pass; confirmed real here.

**The agent was discarding the live configuration.** `agent(obs)` declared one parameter,
and the harness truncates its argument list to the function's `co_argcount`
(`kaggle_environments/agent.py`), so `configuration` was silently dropped. Rollouts built
from `constants.py` would have run `townCenterSellInterval: 12` against a live game of 24
— **double melon absorption inside the search**, mis-scoring every melon candidate.
`agent(obs, configuration=None)` now receives it, with `constants` as documented fallback.

**A contained fault masqueraded as a clean null.** An early diagnostic harness had an
infinite recursion; the planner's broad `except Exception` caught it, returned Layer A's
intent, and every arm reported identical, plausible numbers. Only `fault_events` revealed
it. **This is the cost of the guard that makes the planner safe**, and it is why every
table above reports the fault counter alongside the money column.

**A test encoded a false premise and was right to fail.** The drift test asserted that all
products floor at extreme inventory. WHEAT and EGG do not — they use `above_func: log` and
are documented un-crashable (§1.3). The planner was correct; the test was rewritten.

---

## Implementation-time decisions the design pass did not specify

Flagged rather than decided silently, per Phase 6's own instruction. **Each needs review.**

1. **Candidate deduplication.** Perturbations can collide with the baseline
   (`cow_target−4` when the target is already 0; `land_target=2` when Layer A asks for 2).
   Evaluating a byte-identical candidate wastes a rollout re-deriving a known score.
   Deduped; trims 17 offered to ~14–15 live.
2. **Hour-0-only search with adjustment replay.** Searching all 24 hours would spend 24x
   the budget re-deciding a daily quantity. Caching the *adjustment* rather than a finished
   intent preserves Layer A's within-day adaptation (§1.8's melon posture).
3. **`_ROLLOUT_DAYS = 2`, overriding Phase 6's Non-scope.** That item said "no 2-day-or-
   deeper rollouts in v2.0" on the reasoning that depth halves the candidate set and should
   be *measured*, not assumed. It was measured: 1-day loses by $11,312 and 2-day is the
   only configuration that beats v1 on any arm. Overriding a Non-scope line is a decision
   only a review should ratify.
4. **Terminal score extended** with capital and standing-yield terms (H2/H3). Both are
   accounting corrections rather than predictions, but the design pass specified only
   "Δ(money + shed liquidation value)".
5. **Drift window = 24 turns, applied per rolled turn.** The design pass specified "a
   trailing window" and the floored-product fallback but never swept the length, and its
   reference rollout omitted drift entirely. Unmeasured.
6. **`main._PLANNER_ENABLED = False`.** The disable switch itself is an implementation-time
   decision, taken because the measured result forbids enabling it.

---

## Recommended follow-ups

- **The objective, not the search, is what a v2.1 must fix.** Any horizon short enough to
  fit the budget is shorter than this game's production lead time. The options are a
  terminal value that estimates unharvested growth (a value function — §4.2 defers this to
  v3), or restricting the search to axes whose payback lands inside the horizon (on the
  evidence here, that may be an empty set).
- **`hire_hands` may deserve its own portfolio measurement.** The planner preferred 8 hands
  over 10 in 88 of 120 picks across every scoring variant. §2.4a already measured the crew
  idling 31.7–41.4%. That is a Layer A constant, testable directly and far more cheaply
  than through a planner — **flagged, not acted on**, exactly as Open Question 9 was.
- **Sweep the drift window** (item 5 above) if Layer C is ever revived.
