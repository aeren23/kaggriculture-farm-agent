# Plan — Step 2: offline joint search over Layer A (the method-level fix)

**Created:** 2026-08-20 · **Author:** Claude Code · **Source:**
[`docs/analyzes/local-optimum-analysis-2026-08-20.md`](../analyzes/local-optimum-analysis-2026-08-20.md)
§6 Step 2, at the user's direction after a strategic checkpoint ("dur, gözden geçir, sen
karar ver").

**Status: CLOSED, 2026-08-20. Executed. Found no improvement within the searched axis
set — converged back to an already-closed local optimum (P5-2's `sheep_target=4`, still
NO-GO for the same diagnosed reason) — and separately closed one previously-open
candidate decisively (a smaller crew).** No agent code changed, 330 tests pass.

**Branch:** `master` @ `4b899e2` (+ uncommitted docs/research work) · **Live submission:**
`55632617` (569.4 as of this check — both live scores have *dropped* since the prior
check: 575.0→569.4, 600.2→594.3, most likely ladder-settling noise rather than a real
regression signal, but recorded because neither shipped candidate has yet shown a rating
gain)

> **Rules:** CLAUDE.md 1–9 in full. Binding hardest: **rule 9** — this plan exists because
> ~20 single-factor experiments could not see this portfolio's real neighbourhood; **rule
> 6** — the search's screen stage is explicitly provisional and every accepted point is
> re-verified at full 8-seed/2-arm rigour before being trusted, learned directly from
> S-2's 3-seed reversal; **rule 8** — a previously-open item
> (`contested-market-benchmark.md` §4.6, "a smaller crew") is formally closed here with
> its own evidence rather than left dangling.

---

## 1. Why this is different from every prior experiment this project has run

Every NO-GO recorded before today (`docs/plans/step1-unpin-plumbing.md` and its
ancestors — strawberry, sheep ratios, sell timing, the crew ceiling, land, the planting
window, the priority rule, the strawberry reservation) tested **one constant at a time**,
holding every other axis at its shipped value. The local-optimum analysis measured why
that method cannot work here: an interaction term of −$19,221 to +$10,820 across this
project's own factorials, up to 41% of the baseline bank, changing sign between cells.

This plan is the method-level response: **`docs/research/sim_search_layer_a.py`**, a
coordinate-descent search over five Layer A constants **together** — the first systematic
(not hand-picked) search this project has run.

---

## 2. Search design

| axis | module attribute | values (shipped first) | why this range |
|---|---|---|---|
| wheat tiles | `portfolio._WHEAT_TILES` | 16, 12, 20 | the axis every factorial this session touched |
| melon hold-tier tiles | `portfolio._MELON_POSTURE` (rebuilt as a tuple — patching `_MELON_TILES` alone is a no-op, since `_MELON_POSTURE`'s rows bake its value in at definition time; confirmed by reading the source) | 15, 10, 20 | untested since Phase 4's original resolution |
| cow target | `portfolio._COW_TARGET` | 16, 12, 20 | the core revenue engine, never swept jointly with the others |
| sheep target | `portfolio._SHEEP_TARGET` | 2, 0, 4 | P5-2 closed this in isolation; included to test whether joint context changes the verdict, per this project's own thesis |
| hire hands | `portfolio._HIRE_HANDS` | 10, 8, 6 | **only the DOWN direction** — increases are `crew-ceiling.md`'s decisive, catastrophic NO-GO and are not re-run |

**Excluded on purpose:** STRAWBERRY (closed for three independent reasons this session —
`step1-unpin-plumbing.md` §9.3) and `LAND_TARGET_QUADRANTS` (exhaustively closed at 1 and 3
in `priority-3/opening-sequence.md`, and adding it would have tripled the search's runtime
for an axis with no plausible-remaining-value in either direction).

**Method:** coordinate descent from the shipped point. 3^5 = 243 combinations at full
rigour was not affordable in a session, so each axis is tried against its two alternatives
(holding the rest at the current best), on a **5-seed, mirror-only, health-filtered
screen** — cheap, and explicitly provisional. Two full passes to catch order-dependence.
**Every accepted point is re-verified at 8 seeds, both arms, full health gate before being
trusted** — the harness's own docstring states this is not optional, given today's earlier
3-seed reversal (S-2).

**Harness validity check:** the shipped point re-verifies to the recorded baseline exactly
— mirror $49,834/$3,311/$43,898, `pass` $68,221/$4,874/$61,852 — both before and after the
search ran.

---

## 3. Result: no new winner, one known dead end re-found, one open item closed

### 3.1 The descent converged on exactly one change

| axis | screen result | accepted? |
|---|---|---|
| WHEAT_TILES → 12 | $38,776 (worse) | no |
| WHEAT_TILES → 20 | $46,337 (worse) | no |
| MELON_TILES → 10 | $47,642, **health=False** | no |
| MELON_TILES → 20 | $47,409 (worse) | no |
| COW_TARGET → 12 | $49,280 (flat, byte-identical to current) | no |
| COW_TARGET → 20 | $49,280 (flat, byte-identical to current) | no |
| **SHEEP_TARGET → 4** | **$50,585 (best seen)** | **yes** |
| HIRE_HANDS → 8 | $42,713, **health=False** | no |
| HIRE_HANDS → 6 | $40,768, **health=False** | no |

Second pass changed nothing further — converged after one pass.

**`COW_TARGET`'s flatness is itself informative, not a null.** Both 12 and 20 produced
byte-identical money to the shipped 16 at the screen — the realized herd is capped by
something else (the feed pipeline / placement throughput, both already characterized in
`docs/analyzes/local-optimum-analysis-2026-08-20.md` and `ANIMAL_FETCHERS`'s own history)
well below 16, so the *ask* is slack in both directions. Consistent with, not contradicting,
this project's prior findings.

### 3.2 Full verification of the converged point — and it is already closed

| | mirror | `pass` |
|---|---|---|
| shipped (control) | $49,834 / sd $3,311 / worst $43,898 / CLEAN | $68,221 / sd $4,874 / worst $61,852 / CLEAN |
| **sheep=4 (converged)** | $50,281 (+$447) / sd $2,928 / worst $46,326 / CLEAN | $66,857 (−$1,364) / sd $3,664 / worst $62,668 / **VIOLATION alost=3** |

**This is not a new finding.** It reproduces `docs/plans/priority-5/sheep-allocation.md`'s
P5-2 result for `sheep_target=4` under the shipped feed gate **to the dollar** (mirror
$50,281/+$447, `pass` $66,857/−$1,364, `alost=3` in every pass-arm seed-batch — all
identical). P5-2 already diagnosed why: the shipped feed gate double-spends per species,
and the apparent mirror win is that defect wearing a portfolio costume — under the
corrected gate (`sim_priority5_gate_correction.py`) the win evaporates to flat-to-negative
in both arms with health clean throughout. **The hard gate disqualifies this regardless of
mirror's number.** Not shipped, and this plan does not reopen P5-2's closure — it
independently reconfirms it, which is itself the useful result: a systematic 5-axis joint
search, run for the express purpose of finding what one-factor testing missed, reconverges
on the exact same point one-factor testing already found and closed.

### 3.3 A previously-open item is now decisively closed: a smaller crew

`docs/plans/contested-market-benchmark.md` §4.6 named *"a smaller crew"* as a real,
untested, cost-reducing candidate — motivated by W-2's finding that mornings are already
saturated and afternoons are structurally idle regardless of crew size, so a smaller ask
might cost less while losing little. The search screen flagged both `HIRE_HANDS=8` and
`=6` as health-failing; followed up with full 8-seed/both-arm verification
(`docs/research/sim_search_verify_hire.py`):

| hire_hands | mirror mean | mirror worst | mirror health | `pass` mean | `pass` health |
|---:|---:|---:|---|---:|---|
| 10 (shipped) | $49,834 | $43,898 | CLEAN | $68,221 | CLEAN |
| 8 | $45,415 (−$4,419) | $28,957 | **VIOLATION alost=11** | $63,465 (−$4,756) | **VIOLATION alost=8** |
| 6 | $45,458 (−$4,376) | $37,059 | **VIOLATION alost=18** | $51,729 (−$16,492) | **VIOLATION alost=19** |

**Decisive NO-GO, both levels, both arms, severe hard-gate violations** (`alost` 8–19 —
comparable in severity to `crew-ceiling.md`'s worst *increase*-direction failures, now
found in the *decrease* direction too). **The crew-size axis is now bracketed on both
sides**: `hire_hands` above 10 fails via cash craters (`crew-ceiling.md` C-1/C-2, measured
2026-08-20 earlier this session), and below 10 fails via starvation despite the idle
afternoon capacity the hypothesis was built on — apparently because the *morning* window
mornings-are-saturated framing was correct but too optimistic about how tightly the feed
loop is timed: losing even 2 hands measurably increases the animal-death rate, so the
"wasted afternoon capacity" is not actually free to give up. **`hire_hands = 10` is now
confirmed correct from both directions and should not be re-swept without new evidence.**

---

## 4. What this means, stated plainly

**The systematic search — built specifically because one-factor testing was diagnosed as
structurally blind here — found no new winner inside this axis set.** It re-derived a
known, already-closed dead end (sheep=4, a feed-gate artifact) and closed one previously
open question (smaller crew, now a decisive loser in both directions). This is a real,
informative result, not a wasted exercise: it means the shipped point is at or very near a
genuine local optimum **with respect to these five constants at these candidate values**,
under a method built to escape exactly the blindness that produced the earlier NO-GOs.

**What it does not rule out:**

- **A wider or continuous search over the same five axes.** Only three values per axis
  were tried (shipped + two symmetric alternatives). A finer grid or a proper optimizer
  (not coordinate descent, which can miss whole regions a grid this coarse never visits)
  might behave differently — but the cost scales fast, and `COW_TARGET`'s complete
  flatness across 12/16/20 suggests the binding constraint there is a different mechanism
  (feed/placement throughput), not target-value granularity.
- **Axes not included here.** Melon posture's *thresholds* (when "hold" becomes "panic
  sell") rather than its tile count, opening-sequence timing details beyond what
  `priority-3/opening-sequence.md` already closed, or sell-order/timing mechanics beyond
  what `priority-4/sell-timing.md` already closed.
- **A structurally different lever than a Layer A constant at all** — the melon
  cannibalization mechanism found in `step1-unpin-plumbing.md` §9 suggests the real
  remaining question is about *what yields when displaced*, not about *which constant*
  is displaced.

---

## 5. What NOT to do

| temptation | why not |
|---|---|
| Ship `SHEEP_TARGET=4` because the mirror number looks good | §3.2. Already closed by P5-2 for a diagnosed reason (feed-gate double-spend); the hard gate fails in `pass` regardless of mirror. |
| Re-test `hire_hands` in either direction | §3.3. Now bracketed and closed on both sides — above 10 (crew-ceiling.md) and below 10 (this plan). |
| Read "the search found nothing" as "the search was pointless" | §4. It is a real, decision-relevant negative: the shipped point is confirmed near-optimal for this constant set, which is itself the answer to "are we missing an obvious constant tweak." |
| Widen the search without a plan for evaluation cost | §4's three open directions all cost more than this pass (~130 episodes). Scope the next one explicitly before running it. |

---

## 6. Closeout (rule 8)

- [x] `docs/research/sim_search_layer_a.py` — the search harness, reusable for a future
      wider pass.
- [x] `docs/research/sim_search_verify_hire.py` — full verification of the smaller-crew
      finding.
- [x] Results inline in this plan (§3), per the project's established pattern.
- [x] `docs/plans/contested-market-benchmark.md` §4.6 — smaller crew item should be marked
      closed there, pointing here.
- [x] `docs/state.md`, `docs/project_log.md` updated.
- [x] `agent/` — **not changed.**

---

## Appendix — anchors

| what | where |
|---|---|
| the analysis that ordered Step 2 | `docs/analyzes/local-optimum-analysis-2026-08-20.md` §6 |
| the search harness | `docs/research/sim_search_layer_a.py` |
| smaller-crew full verification | `docs/research/sim_search_verify_hire.py` |
| sheep=4's original closure (double-spend diagnosis) | `docs/plans/priority-5/sheep-allocation.md` P5-2 |
| the smaller-crew candidate this closes | `docs/plans/contested-market-benchmark.md` §4.6 |
| crew-ceiling's increase-direction closure | `docs/plans/priority-3-reopened/crew-ceiling.md` |
