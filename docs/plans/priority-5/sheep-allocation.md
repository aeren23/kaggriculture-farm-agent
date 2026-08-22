# Plan — Priority 5: Sheep Allocation Rebalancing

**Created:** 2026-08-19 · **Author:** Claude Code · **Source:** `docs/research/strategic_gap_analysis.md` §3 Priority 5 (and Open Question 9)
**Status:** **CLOSED, 2026-08-20 — Open Question 9 answered, $0 shipped.** P5-0 (record
correction) and P5-1 (feed-gate double-spend characterized, corrected as a candidate,
measured in both directions, NO-GO, reverted) both done. P5-2 phase 2a (the ratio sweep)
run on both the shipped and corrected gate: **NO-GO on both**, for different reasons — the
shipped gate's apparent mirror win is disqualified by a deterministic `pass`-arm health
violation, and the corrected gate shows no win at all once the mechanism producing it is
fixed. Phase 2b and P5-3 not run, both explicitly conditional on 2a moving. **The shipped
2 sheep / 16 cow split is confirmed correct at the current herd size**, on genuine
mechanism-clean evidence rather than the 2026-08-12 measurement this plan superseded.
**Branch:** `master` @ `4b899e2` · **Tree state:** 330 tests pass, `agent/routing.py`
byte-identical to `master` (the P5-1 gate correction was measured then `git checkout`-
reverted), `agent/portfolio.py` carries a comment-only diff on `_SHEEP_TARGET`

> **Rules:** CLAUDE.md rules 1–9 apply in full. Binding hardest here: **rule 9** — the
> prior sheep measurement is stale in exactly the way rule 9 names, and it says so itself
> (§2.1); **rule 7** — the scoping run already shows the two arms **disagreeing in sign**,
> which is the finding, not a thing to average away (§2.3); and **rule 6 as re-learned in
> W2g** — mean, sd, worst seed, every report.
>
> **And one carried forward from P4-4, which cost a shipped-then-reverted constant:**
> a `dataclasses.replace` override of an intent field is **not automatically equivalent**
> to changing the constant that field is derived from. Every measurement in this plan
> patches `portfolio._SHEEP_TARGET` / `constants.COW_TARGET` directly. §3's method box
> makes this mandatory, and §2.3's script asserts the two agree before running.

---

## 1. Verdict up front — this priority is genuinely open, and the naive sweep would ship a defect

Unlike Priorities 3 and 4, **Priority 5's premise survives contact with the evidence.**
The cow/sheep split really is untested at the herd size we now run, and the prior
measurement says so in its own text. But the scoping run turned up something the gap
analysis did not anticipate, and it changes what the work should be:

| finding | status |
|---|---|
| *"Cow/sheep split unmeasured at herd ~10"* | **TRUE and genuinely open.** Open Question 9, raised 2026-08-12, flagged "not acted on" in four separate documents since, never closed. §2.1 |
| *"The sheep ask is inert — 2/4/6/8 all byte-identical"* (the 2026-08-12 finding) | **DEAD.** That was true at herd 5–6. At today's herd ~10 the ask is fully responsive: 0 / 2 / 6 produce genuinely different herds and different money. §2.3 |
| *"Wool holds at $200 base while milk eroded"* (the gap analysis's stated motivation) | **Understated, and it points the right way.** Wool finishes **30–570 units below `I0`** at $218–246 against a $200 base in every arm measured, including at 6 sheep. The wool market is not the constraint and never was. §2.5 |
| **More sheep looks like a win — but the two arms disagree in sign and the winning arm violates the health gate in the other** | mirror **+$2,138** at 6 sheep (3 seeds); `pass` **−$509** *and* `animals_lost_unfed = 2`. §2.3 |
| **The mechanism behind that win is a feed-gate defect, verified** | `feedable_herd_growth`'s headroom is spent **once per species per turn**, not once per turn. A larger sheep target buys extra animals by exploiting this, not by winning a portfolio trade. §2.4 |

**Recommendation:** do **not** run the gap analysis's proposed ratio sweep first. Run
**P5-1** (characterize and decide the per-species gate double-spend) before **P5-2** (the
ratio sweep), because a ratio measured on top of an uncontrolled defect measures the
defect. The sweep is cheap and will happen either way — the ordering is what makes its
answer mean something.

### 1.1 Why the ordering matters concretely

At 6 sheep the herd *grows* (peak 10 → 12 on seed 1) rather than sheep displacing cows
one-for-one. That is not a portfolio effect. It is §2.4's double-spend firing more often
because a second species is competing for the same turn's allowance. **A sweep run without
controlling for this would report "more sheep is worth +$2,138" when the honest statement
is "more species-diversity buys more animals past the feed gate, and the price is 2 dead
animals in the `pass` arm."** That is precisely the shape of error this project has now
logged five times under rule 9 — a number that is real, measured, and attributed to the
wrong mechanism.

---

## 2. What is actually true — verified, not assumed

### 2.1 The prior measurement is stale, and it says so itself

`docs/research/simulation-results-sheep-portfolio.md` (2026-08-12) closed Open Question 8
with *"the shipped 1–2 sheep allocation stands"*, measured across 8 seeds, both arms,
health-gated. **Its conclusion is not in doubt for the configuration it ran under. It is
that configuration that no longer exists.**

Its own reopening box, added the same day the feed-gate top-up landed:

> *"the sheep-vs-cow split is a live question again — but **this document's per-slot
> numbers were measured at a herd of 5–6 and should not be assumed to hold at 10**, and
> the day-4-vs-day-15 sheep start day, explicitly left untested here 'under a fixed gate',
> is now testable. Tracked as Open Question 9."*

**Open Question 9 has never been closed.** `grep -rn "Open Question 9" docs/` returns nine
hits across `project_plan.md`, `state.md`, `agent-design.md`, three research documents and
the log — every one of them recording it as *raised* or *deliberately not acted on*
(Phase 4c's review, Phase 6's scoring pass, and the ladder analysis each declined it
explicitly). This is the opposite of Priorities 3 and 4: the question was not quietly
already answered, it was repeatedly and deliberately deferred.

### 2.2 What the shipped code actually does

| knob | value | where | note |
|---|---|---|---|
| `_SHEEP_TARGET` | **2** | `agent/portfolio.py:74` | **not** in `constants.py` — unlike `COW_TARGET`, it has no rule-7 evidence block and no pinning test |
| `_COW_TARGET` | **16** | `constants.COW_TARGET` | carries a full rule-7 evidence block; asks high deliberately and lets the gate brake it |
| sheep start day | **15** (`_STEADY_STATE_DAY`) | `portfolio.decide` | cows start at **day 4** (`_FIRST_ANIMAL_DAY`) — an 11-day asymmetry that was never itself measured |
| species order | **GOOSE, SHEEP, COW** | `routing._animal_orders` | sheep are served **ahead** of cows |
| feed gate | `shed_wheat // 3 − herd` | `routing.feedable_herd_growth` | whole-herd, **no species term** |
| `_FEED_DAYS_BUFFER` | 3 | `routing.py:128` | measured at 1/2/3/4, 3 wins — closed, do not re-sweep |

**Note the asymmetry in how the two targets are governed.** `COW_TARGET = 16` is an
"ask high, let the gate brake it" target with measured evidence behind it.
`_SHEEP_TARGET = 2` is a literal in `portfolio.py` whose stated justification —
*"section 1.6: 1–2; a third sells wool into the floor"* — is **the standing-oversupply
conflation this project has now named five times**, and which
`simulation-results-sheep-portfolio.md` already refuted in 2026-08-12 (§2.5 below). The
value may still be right; the comment defending it is not.

### 2.3 New scoping measurement — the ask is responsive now, and the arms disagree

`docs/research/sim_priority5_herd_composition.py`, shipped `portfolio.decide` with only
`portfolio._SHEEP_TARGET` patched, **3 seeds** (scoping, not deciding), both arms:

**mirror (decisive)**

| `sheep_target` | mean money | peak herd | peak cows | peak sheep | health |
|---|---|---|---|---|---|
| 0 | $45,011 | 8, 8, 8 | 8, 8, 8 | 0, 0, 0 | 0/0 |
| **2 (SHIPPED)** | **$47,128** | 10, 9, 9 | 8, 7, 7 | 2, 2, 2 | 0/0 |
| 6 | **$49,266 (+$2,138)** | 12, 10, 9 | 8, 7, 6 | 4, 3, 3 | 0/0 |

**`pass`**

| `sheep_target` | mean money | peak herd | peak cows | peak sheep | health |
|---|---|---|---|---|---|
| 0 | $63,829 | 9, 8, 8 | 9, 8, 8 | 0, 0, 0 | 0/0 |
| **2 (SHIPPED)** | **$65,558** | 10, 9, 9 | 8, 7, 7 | 2, 2, 2 | 0/0 |
| 6 | $65,049 (−$509) | 11, 10, 10 | 8, 7, 7 | 3, 3, 3 | **0 / 2 ✗** |

**Validity control, and it passes to the dollar.** The shipped arm returns **$47,128**
mirror on seeds 1–3. The independently-run 8-seed baseline's per-seed figures for those
same seeds are `[50756, 46729, 43898]`, mean **$47,128**. The scoping harness is driving
the real shipping stack, byte-for-byte. (It also asserts, before running, that patching
`portfolio._SHEEP_TARGET` and `dataclasses.replace(intent, sheep_target=…)` produce
identical intents — P4-4's lesson, checked rather than assumed.)

**Three things follow, and all three change the work:**

1. **The 2026-08-12 "inert ask" finding is dead.** Sheep asks now move the herd, the
   composition, and the money. The sweep the gap analysis proposes is measurable for the
   first time.
2. **The arms disagree in sign at 6 sheep** (+$2,138 mirror, −$509 `pass`). Rule 7: that
   is the finding, to be reported and decided on mirror + health — never averaged.
3. **The `pass` arm at 6 sheep breaks the hard gate** (`animals_lost_unfed = 2`). This
   project has attempted to relax that gate three times and reverted three times. A
   candidate that violates it does not ship regardless of its mirror money.

> **Rule 6 note, stated before anyone reads the table as a result:** these are **3 seeds**,
> against an 8-seed mirror sd of **$3,311**. A +$2,138 mean delta on 3 seeds is *well
> inside* that spread and is **not** a finding — it is a reason to look. Nothing in §2.3
> may be cited as a decision. P5-2 exists to measure it properly.

### 2.4 The mechanism — the feed gate is spent once per *species*, not once per turn

Read from `routing._animal_orders` and then **verified empirically**, because this is the
plan's central diagnosis:

`_animal_orders` loops `("GOOSE", …), ("SHEEP", …), ("COW", …)` and calls
`feedable_herd_growth(farm, shed, wanted)` **once per species**, passing the *same*
`farm` and `shed` objects each time. Those objects are never mutated inside the loop — only
`budget[0]` is decremented, and the orders are appended to a queue the engine executes
later. So the gate's headroom (`shed_wheat // 3 − herd`) is recomputed identically for
each species, and **each species may consume it in full.**

Instrumented over a real season (seed 1, shipped stack, counting turns where the total
animals ordered exceeded the headroom computed at the top of that same turn):

| `sheep_target` | turns exceeding the turn's own gate headroom |
|---|---|
| **2 (SHIPPED)** | **4** |
| 6 | **7** |

Every one of them is the same shape — `herd=N, headroom=1, ordered=2, species=['SHEEP','COW']`.

**Two consequences, and the second is the one that shapes this plan:**

- **This is why a bigger sheep target grows the herd instead of trading cows for sheep.**
  A second wanted species creates a second draw on the same allowance, so the herd
  outruns what the feed gate believes it approved. The measured "+$2,138" is substantially
  this, not a wool-versus-milk verdict.
- **The shipped configuration already does this 4 times a season.** So this is *not* a
  clean bug fix — the shipped baseline's own herd size partly depends on it. Correcting it
  is a **behaviour change that must be measured in both directions**, exactly like W2a/W2b
  and P3-2, not a correctness patch that can be assumed safe. That is why it is P5-1 and
  not a footnote.

### 2.5 The wool market is not the constraint — confirmed again, at the new herd size

`simulation-results-sheep-portfolio.md` established in 2026-08-12 that
`SELL_PRICE_FLOORS`-style reasoning about wool's "59 units to the floor" is the
standing-oversupply-vs-season-absorption conflation (wool's season absorption is
**142–394 units, mean 254**, because `SHOPS["YARN_STORE"] = ["WOOL"]` is a single-product
shop draining **2 units per tick**). §2.3's run confirms the conclusion still holds at the
larger herd:

| arm | end-of-season wool inventory vs `I0` | wool price |
|---|---|---|
| mirror, 2 sheep (shipped) | −201, −126, −521 | **$246** vs $200 base |
| mirror, 6 sheep | −110, **+32**, −503 | **$240** |
| `pass`, 6 sheep | −7, −543, −542 | $218 |

**Wool is scarce essentially all season even at 6 sheep**, in both arms — one seed of one
arm barely crosses `I0`. Nothing in the wool market limits the sheep position.
`portfolio.py:74`'s *"a third sells wool into the floor"* comment is measurably false and
should be corrected whichever way P5-2 lands.

One genuine countervailing effect worth carrying into the sweep: **milk gets scarcer and
dearer as cows are traded away.** mirror at 6 sheep finishes milk at −126/−195/−3 against
2 sheep's −90/−60/+3, with the price rising **$242 → $258**. Fewer cows means less milk
supply means a better price on the milk that remains — a partial self-correction that
makes the per-slot trade shallower than a naive revenue comparison suggests.

---

## 3. The work

> **Configuration (rule 7), fixed here so it cannot drift.** Seeds 1–8, 30 days,
> `townCenterSellInterval: 24` (the LIVE value), shipped `portfolio.decide` as Layer A,
> **both arms** — `mirror` **decisive**, `pass` reported. Every report prints **mean, sd,
> worst seed**, plus `plants_lost_unwatered`, `animals_lost_unfed`, `shed_discard_events`,
> `silent_no_ops`, **peak herd, peak cows, peak sheep**.
>
> **Override technique is mandatory, not stylistic (P4-4's lesson).** Patch
> `portfolio._SHEEP_TARGET` and `constants.COW_TARGET` / `portfolio._COW_TARGET`
> **directly**; do not reconstruct `intent` fields with `dataclasses.replace`. Every new
> script asserts the two techniques agree before running, and carries
> `assert hasattr(kg, "MAX_SHOP_INSTANCES")`.
>
> **Baseline to beat:** `pass` **$68,221** (sd $4,874, worst $61,852) · `mirror` **$49,834**
> (sd $3,311, worst $43,898) · health **0/0**.
>
> **The hard gate never relaxes:** `plants_lost_unwatered == 0` **and**
> `animals_lost_unfed == 0`. Three attempts, three reverts.
>
> **Distribution clause (W2g).** A mean improvement is not sufficient. GO additionally
> requires **mirror sd ≤ $5,000** and **mirror worst seed ≥ $43,898** (the baseline's own
> worst seed — tightened from Priority 4's $40,000, because P4-4's near-miss was a
> candidate whose worst seed dipped *below* baseline while its mean rose).

---

### P5-0 — Correct the record (documentation, no code, minutes)

**Change:**

- `docs/research/simulation-results-sheep-portfolio.md` — add a dated box recording that
  its **"byte-identical candidates / one sheep on day 27 / the ask is inert"** finding is
  **no longer true at the shipped herd size** (§2.3). Its per-slot economics and its wool
  absorption correction both still stand; it is specifically the inertness result that
  expired. Leave the original text in place and annotate — this project's practice for a
  superseded measurement (P3-0's precedent).
- `agent/portfolio.py:74` — `_SHEEP_TARGET`'s comment *"section 1.6: 1–2; a third sells
  wool into the floor"* repeats the standing-oversupply conflation that the same
  project's own 2026-08-12 measurement refuted. **Comment only**, value untouched, and it
  should be fixed even if P5-2 ends up confirming 2 — a right answer defended by a wrong
  reason is what sent this priority round twice already.
- `docs/research/strategic_gap_analysis.md` §3 Priority 5 — link this plan; note that the
  stated motivation (*"wool holds at $200 base"*) understates the case (wool realizes
  $218–246 and is scarce all season), and that the real open question is the **feed-gate
  interaction**, not the wool market.

**Done when:** no document presents the sheep ask as inert, and no comment in `agent/`
defends the sheep target on the wool-floor argument.

> **P5-0 DONE, 2026-08-19.** `simulation-results-sheep-portfolio.md` given a dated box
> at the top (original text left unedited below it) recording that the byte-identical /
> inert-ask finding expired at the current herd size, while the wool-absorption
> correction and per-slot method still stand. `agent/portfolio.py:74`'s `_SHEEP_TARGET`
> comment rewritten — no longer cites "a third sells wool into the floor"; states plainly
> that no rule-7 evidence block exists yet and points at this plan. `strategic_gap_analysis.md`
> §3 Priority 5 rewritten: heading → `[IN PROGRESS — 2026-08-19]`, problem statement
> corrected to the feed-gate finding, this plan linked.

---

### P5-1 — Characterize and decide the per-species gate double-spend (**blocks P5-2**)

**This is the load-bearing workstream and it is not what the gap analysis proposed.**
§2.4 established that `feedable_herd_growth`'s headroom is consumed once per species per
turn. The shipped baseline already relies on this 4 times a season; a bigger sheep target
raises it to 7. **Any ratio measured without controlling for this is measuring the
double-spend.**

**Step 1 — characterize (measurement only, no change).** Extend §2.4's instrumentation to
8 seeds, both arms, at the shipped targets. Report: turns exceeding headroom, by how much,
on which days, and — the question that decides whether this is benign — **whether the
animals bought past the gate are the ones that later starve.** Cross-reference
over-approval turns against `animals_lost_unfed` events.

**Step 2 — implement the correction as a candidate, not as a fix.** Thread the remaining
headroom through `_animal_orders`' species loop so the gate is spent once per turn total.
Small and local; the risk is not the code, it is that the shipped baseline's herd depends
on the current behaviour.

**Measure it in both directions, and expect it may lose.** This is the W2a/W2b/P3-2
pattern: an obviously-correct-looking change to a mechanism the baseline has quietly been
exploiting. **If correcting the gate loses money at the shipped targets, that is a
finding, not a reason to abandon the correction** — record it, and carry the corrected
gate as a *fixed control* into P5-2 rather than shipping it, so the ratio sweep at least
runs on a clean substrate.

**GO (ship the correction) if:** mirror neutral-or-better **and** health 0/0 **and**
mirror sd ≤ $5,000 **and** mirror worst seed ≥ $43,898.
**NO-GO:** do not ship it, but **still run P5-2 under both** the shipped gate and the
corrected gate. If the ratio's answer differs between them, that difference is the most
important result this priority can produce.

> **P5-1 RESULT, 2026-08-19/20 — step 1 characterized, step 2 implemented, measured,
> NO-GO, reverted (not shipped).**
>
> **Step 1** (`docs/research/sim_priority5_gate_double_spend.py`, 8 seeds, both arms,
> shipped targets): the double-spend is real but small at the shipped scale — **exactly 2
> over-approval events per seed, in all 16 episodes (both arms), always `headroom=1,
> ordered=2, species=(SHEEP, COW)`, always in the narrow window days 15–20** (right after
> sheep-buying starts at day 15, before the herd is large enough for headroom to go
> naturally slack). **`animals_lost_unfed = 0` in all 16 episodes.** No correlation could
> be computed (loss counts are uniformly zero), which is itself the answer: at 2
> sheep / 16 cow, over-approving by 1 animal twice a season never manifests as a death.
> This matches §2.4's earlier single-seed trace (4 events) closely enough (2 when
> filtered to player 0 only, vs. 4 counting both mirror seats) to confirm the mechanism,
> not a new number.
>
> **Step 2** (`agent/routing.py::_animal_orders` patched to spend the gate once per turn,
> shared across species, via a single `feedable_herd_growth` call decremented as each
> species buys from it — implemented directly in the shipped file, measured, then
> reverted with `git checkout`). 8 seeds, both arms, shipped targets, corrected gate vs.
> the real shipped gate:
>
> | | mean | sd | worst | health |
> |---|---|---|---|---|
> | mirror, shipped gate | $49,834 | $3,311 | $43,898 | 0/0 |
> | **mirror, corrected gate** | **$47,653 (−$2,181)** | $2,863 | **$43,372** ✗ | 0/0 |
> | `pass`, shipped gate | $68,221 | $4,874 | $61,852 | 0/0 |
> | **`pass`, corrected gate** | **$64,911 (−$3,310)** | — | $57,156 | 0/0 |
>
> **Fails the GO bar on both the mean and the worst-seed clause — NO-GO, not shipped.**
> `git checkout -- agent/routing.py` confirmed clean (`git status` shows no diff). This is
> exactly the W2a/W2b/P3-2 shape anticipated: the shipped baseline's herd size at 2 sheep
> / 16 cow already leans on those 2 over-approved animals per season, and removing the
> slack costs money without buying back any safety margin it wasn't threatening at this
> scale. **Not evidence the correction is wrong — evidence the shipped baseline quietly
> depends on it at the current targets.**
>
> **Carried forward as a controllable substrate for P5-2**, per this box's own
> instruction: `docs/research/sim_priority5_gate_correction.py` keeps the corrected
> `_animal_orders` as an importable, monkeypatchable function (`apply(routing)` /
> `revert(routing)`) rather than a diff — P4-4's lesson (monkeypatch a callable/attribute
> directly; never reconstruct behaviour with `dataclasses.replace`) applied to a function,
> not just a constant. P5-2 must run each ratio cell under **both** substrates, since
> §2.4/step 1 predict the double-spend's severity scales with the sheep ask (7
> events/season at `sheep_target=6` in the earlier 3-seed scoping run, correlated with
> that run's only health-gate violation) — so a ratio winner found only under the shipped
> (leaky) gate might not survive the correction, and that divergence would itself be the
> more important result.

---

### P5-2 — The cow/sheep ratio sweep (the gap analysis's actual proposal)

**Run after P5-1, on a substrate whose gate behaviour is known.**

**Change:** patch `portfolio._SHEEP_TARGET` and the cow target directly. The gap analysis
proposes `16/2 (shipped) vs 12/6, 10/8, 8/8, 7/7`. **Amend that design in one way, for a
reason §2.2 makes concrete:** `COW_TARGET = 16` is an *ask-high-and-let-the-gate-brake-it*
target, and the achievable herd tops out near 10 — so `16/2` and `12/6` do not differ by
"4 cows", they differ only in where the gate happens to bind. Lowering the cow target
below the achievable herd (10/8, 8/8, 7/7) is a genuinely different kind of change from
raising the sheep target, and mixing both axes in one sweep makes a sign unattributable
(W2g's ordering lesson).

| phase | axis | cells |
|---|---|---|
| **2a** | sheep only, cow target held at 16 | **2 (shipped)** / 4 / 6 / 8 |
| **2b** | cow target, at whichever sheep value 2a picks | **16 (shipped)** / 12 / 10 / 8 |
| 2c *(only if 2a and 2b both move)* | the joint cell, confirmed | winner vs shipped |

**Report peak cows and peak sheep alongside money in every cell** — §2.3 shows the
*realized* composition tracks the ask loosely and non-linearly (asking 6 yields 3–4), and
a cell whose realized herd is identical to another's is not an independent data point.
This is the byte-identical-candidates pitfall the 2026-08-12 pass had to diagnose after
the fact; catch it during, not after.

**GO if:** mirror mean improves **and** health 0/0 **and** mirror sd ≤ $5,000 **and**
mirror worst seed ≥ $43,898. Then promote to a real `agent/portfolio.py` change **and give
`_SHEEP_TARGET` a rule-7 evidence block** — it currently has none, which is part of why
this question went round twice.
**If the arms disagree in sign** (§2.3 says at 6 sheep they already do at 3 seeds): report
it, decide on mirror + health, do not average. **NO-GO:** record it; with the ask now
responsive, a null here is a real closure of the axis rather than the inert-ask artifact
the 2026-08-12 pass got.

> **P5-2 PHASE 2a RESULT, 2026-08-20 — NO-GO on both substrates, for two different
> reasons. Phase 2b not run — see below for why.**
>
> `docs/research/sim_priority5_ratio_sweep.py`, 8 seeds, both arms, sheep_target
> 2/4/6/8, cow_target held at the shipped 16, run under **both** the shipped and the
> P5-1-corrected gate:
>
> | substrate | arm | sheep=2 (shipped) | sheep=4 | sheep=6 | sheep=8 | health at sheep>2 |
> |---|---|---|---|---|---|---|
> | shipped gate | **mirror** | $49,834 (sd $3,311, worst $43,898) | $50,281 (+$447) | $50,281 | $50,281 | 0/0 |
> | shipped gate | `pass` | $68,221 (sd $4,874, worst $61,852) | $66,857 (−$1,364) | $66,857 | $66,857 | **`alost=3`, every seed-batch, all three cells** |
> | corrected gate | **mirror** | $47,653 (sd $2,863, worst $43,372) | $47,414 (−$239) | $47,390 (−$263) | $47,390 | 0/0 |
> | corrected gate | `pass` | $64,911 (sd $4,374, worst $57,156) | $64,846 (−$65) | $64,846 | $64,846 | 0/0 |
>
> **Reading the two substrates together is the actual result, not either row alone.**
>
> - **Shipped gate:** mirror looks like a clean win (+$447, tighter sd, better worst
>   seed) — but every non-shipped sheep target produces `animals_lost_unfed = 3` in the
>   `pass` arm, deterministically (all three cells realize the identical herd: 3 sheep,
>   cows unchanged, up from the shipped 2/no-growth). This is the hard gate, and it does
>   not relax for a good mirror number. **Disqualified outright**, independent of mirror.
> - **Corrected gate:** the hard gate holds throughout (0/0, every cell, both arms) —
>   but mirror money is flat-to-slightly-down (−$239 to −$263) and `pass` is
>   flat (−$65, inside noise). **No win to disqualify — there simply isn't one.**
> - **Composition confirms *why* the two substrates disagree.** Shipped-gate mirror at
>   sheep≥4 shows peak herd **growing** (9→10, cows unchanged at ~7, sheep rising 2→3) —
>   the extra value comes from a bigger herd, not a better mix. Corrected-gate mirror at
>   sheep≥4 shows peak herd **flat at 8**, cows and sheep trading roughly one-for-one
>   (6/2 → ~4/4) — a genuine portfolio substitution, and it does not pay.
> - **This is exactly what §1.1 predicted before either substrate ran:** *"more
>   species-diversity buys more animals past the feed gate... and the price is 2 dead
>   animals."* The shipped-gate "win" was the double-spend wearing a portfolio costume.
>   Once the mechanism producing it is corrected, the win evaporates and the trade is
>   revealed as roughly neutral — consistent with `simulation-results-sheep-portfolio.md`'s
>   2026-08-12 per-slot analytic estimate (wool-season ≈$8.2k vs. milk-season ≈$9.7k,
>   close enough that ordering and start-day decide it), now confirmed at the current herd
>   size rather than merely carried forward from herd 5–6 on faith.
> - **Byte-identical-candidate pattern reproduced exactly as anticipated.** sheep=6 and
>   sheep=8 are byte-identical to each other in **every** substrate/arm combination (and
>   to sheep=4 as well under the shipped gate) — the realized composition plateaus well
>   below the ask in all four combinations, matching the 2026-08-12 pass's own diagnosed
>   pitfall. Caught by reporting peak cows/sheep per cell, as the plan required, not
>   discovered after the fact.
>
> **Phase 2b (cow-target axis) is NOT run.** It was explicitly conditional on 2a
> producing a sheep value worth pairing a cow adjustment with (§P5-2's own phase table:
> *"cow target, at whichever sheep value 2a picks"*). 2a picked nothing — the shipped
> value (2) is confirmed as the winner among the four tested, on both substrates, for
> different but equally decisive reasons. Running 2b against a cow target of 16 paired
> with a sheep target 2a already rejected would not answer a live question.
>
> **Priority 5 is CLOSED. $0 shipped — same shape of outcome as Priorities 2, 3 and 4.**
> Open Question 9 (cow/sheep split at herd ~10, raised 2026-08-12, referenced in four
> documents since) is answered: **the shipped 2 sheep / 16 cow split is confirmed
> correct at the current herd size**, not merely un-revisited. Unlike the 2026-08-12
> answer, this one rests on a mechanism-correct measurement rather than one contaminated
> by an undiagnosed feed-gate defect.

---

### P5-3 — Sheep start day (**conditional on P5-2 moving, explicitly not automatic**)

Sheep are first asked for at day 15; cows from day 4 (§2.2). The 11-day asymmetry has one
prior measurement — "2 sheep from d4" at +$106 on 4/8 seeds, a coin flip — and that was
taken *under the old gate at herd 5–6*, which the source document flags as the exact
condition making it untestable at the time.

**Do not start this unless P5-2 ships a change.** If the sheep target stays at 2, the
start day is a second-order knob on a settled quantity and Priority 6 is a better use of
the remaining runway.

**GO / NO-GO:** same bar as P5-2.

> **P5-3 NOT RUN, 2026-08-20.** P5-2 shipped nothing (sheep target stays at 2). Per this
> workstream's own condition, it does not start. Priority 6 (or whatever the next
> gap-analysis item is) is the better use of remaining runway.

---

## 4. What NOT to do

| temptation | why not |
|---|---|
| Run the ratio sweep first, as the gap analysis proposes | §2.4. The gate's headroom is spent once per species; more sheep buys animals past the gate. A ratio measured on that substrate reports the defect as a portfolio result. |
| Read §2.3's +$2,138 as a result | **3 seeds against an 8-seed mirror sd of $3,311.** It is scoping evidence for whether to look, explicitly not a decision. Stated in §2.3 before the table. |
| Cite the 2026-08-12 doc's "the ask is inert" finding | §2.3. True at herd 5–6, dead at herd ~10. That document's wool-absorption correction and per-slot method **do** still stand — cite those. |
| Defend `_SHEEP_TARGET = 2` with "a third sells wool into the floor" | §2.5. Wool finishes 30–570 units **below** `I0` at $218–246, in every arm, even at 6 sheep. The comment is the standing-oversupply conflation, refuted by this project in 2026-08-12. |
| Ship a candidate with `animals_lost_unfed > 0` because its mirror money is good | §2.3's `pass` arm at 6 sheep is exactly this trap. Three prior attempts to relax that gate, three reverts. |
| Use `dataclasses.replace` to override the sheep or cow target | P4-4 shipped and reverted a constant on exactly that. Patch the module attribute; assert the two agree first. |
| Re-sweep `_FEED_DAYS_BUFFER` | Measured at 1/2/3/4 with 3 winning (feed-gate pass, 2026-08-12). Closed in both directions. |
| Treat the gate correction in P5-1 as an obvious bug fix | §2.4. The shipped baseline already double-spends 4×/season; correcting it is a behaviour change, and W2a/W2b/P3-2 are three precedents where the obvious-looking fix had to be measured before it could be trusted. |
| Ship anything on a mean | W2g. Mean, sd, worst seed — and this plan tightens the worst-seed floor to the baseline's own $43,898 after P4-4's near-miss. |

---

## 5. Risks

| # | risk | mitigation |
|---|---|---|
| R1 | §2.3's 3-seed scoping is thin, and its headline delta sits inside the 8-seed sd | Stated explicitly in §2.3 and in §4. P5-2 measures at 8 seeds, both arms; §2.3 is used only qualitatively ("the ask responds at all"), which the composition columns support independently of money. |
| R2 | P5-1's gate correction loses money because the baseline depends on the double-spend | Anticipated, not discovered: P5-1's NO-GO branch already says to carry the corrected gate as a *control* for P5-2 rather than shipping it. The W2a/W2b precedent is that an inert-or-negative safety change can still be the right thing to understand. |
| R3 | The ratio sweep produces cells with identical realized herds, read as independent nulls | P5-2 requires peak cows / peak sheep reported per cell. This is the 2026-08-12 pass's own diagnosed pitfall, caught during rather than after. |
| R4 | Sign disagreement between arms goes unresolved and stalls the decision | §2.3 shows it is already likely at 6 sheep. Rule 7's resolution is pre-committed in §3: decide on mirror + health, report the disagreement, never average. |
| R5 | Fixing the gate raises the herd, and animal *placement* throughput becomes the new binding constraint | Known and already characterized: the feed-gate pass found placement (`_fetch_animal_from_shed`, farmer-only) binds above herd ~10, and Priority 1 already moved `ANIMAL_FETCHERS` 1 → 2 for ~$750. If P5-1 lifts the herd, report peak herd — a candidate that raises the *ask* without raising the *realized* herd is inert and must be labelled so. |
| R6 | Runway — entry deadline **2026-09-23**, final **2026-09-30** | P5-0 is minutes; P5-1 step 1 is hours; P5-2's 2a/2b are the real cost. P5-3 is explicitly conditional. If P5-1 shows the double-spend is benign and P5-2's 2a returns a null, close the priority there rather than running 2b/2c out of completeness. |
| R7 | Sunk-cost pull toward shipping something, after Priorities 2, 3 and 4 all closed at $0 | Four consecutive documented NO-GOs would be an unwelcome but legitimate outcome. P5-0's record correction and P5-1's mechanism finding are real output regardless of whether any constant moves. |

---

## 6. Closeout (rule 8)

- [x] `docs/research/simulation-results-sheep-portfolio.md` — dated box added recording
      that the "inert ask" finding expired at the new herd size (P5-0), original text
      left in place below it
- [x] `agent/portfolio.py` — `_SHEEP_TARGET`'s wool-floor comment corrected (comment-only;
      P5-2 did not ship a value change, so no rule-7 evidence block was owed by this
      workstream's own bar — added anyway, below, since Open Question 9 going round a
      third time is exactly what an undocumented value invites)
- [x] `docs/research/strategic_gap_analysis.md` — Priority 5 entry updated with the real
      open question (feed-gate interaction, not the wool market), then updated again to
      `[CLOSED — 2026-08-20]` with the final result, this plan linked throughout
- [x] `docs/state.md` — overwritten to post-decision status
- [x] `docs/project_log.md` — appended per `docs/rules/logging-standards.md`: one entry
      for the plan itself, one for P5-0/P5-1, one for P5-2/closeout
- [x] Every workstream's result recorded **inline in this plan's own result boxes**
      (§P5-0/P5-1/P5-2/P5-3 above) rather than a separate `simulation-results-*.md` —
      matching `docs/plans/priority-3/opening-sequence.md`'s pattern, not Priority 4's.
      Both scripts verified re-runnable, not merely cited (rule 7's corollary; P4-4 is
      the precedent for why "cited" is not enough): `sim_priority5_gate_correction.py`
      reproduced its own documented table to the dollar after `agent/routing.py` was
      reverted, and `sim_priority5_ratio_sweep.py`'s `sheep=2` cells reproduced both
      P5-1's numbers and the original 8-seed baseline exactly, in every substrate/arm
      combination, as a running validity control throughout the sweep
- [x] Scripts under `docs/research/`: `sim_priority5_herd_composition.py` (scoping),
      `sim_priority5_gate_double_spend.py` (P5-1 step 1), `sim_priority5_gate_correction.py`
      (P5-1 step 2, kept as a monkeypatchable substrate), `sim_priority5_ratio_sweep.py`
      (P5-2)
- [x] `agent/routing.py` — **not changed.** P5-1's correction was measured and reverted;
      the species-ordering comment on `_animal_orders` is accurate for the code as it
      actually ships (it does not claim the gate is spent once per turn), so it did not
      need rewriting — only the correction attempt itself was reverted, cleanly, via
      `git checkout`

**Checked:** `docs/project_plan.md` has no Priority-5 row (`grep -n "Priority 5"` returns
nothing) — same as Priorities 2, 3 and 4. This line is tracked through
`docs/plans/priority-5/` alone; **no `project_plan.md` Priority-5 row is needed.**
`project_plan.md` **does** track Open Question 9 by name (three lines: 1975, 2045, 2246) —
those three should be updated to record the answer above, since that question, not a
gap-analysis priority number, is `project_plan.md`'s own handle on this work.

---

## Appendix — anchors

| what | where |
|---|---|
| scoping measurement (§2.3) + override-equivalence control | `docs/research/sim_priority5_herd_composition.py` |
| prior sheep measurement, and its own staleness box | `docs/research/simulation-results-sheep-portfolio.md` |
| Open Question 9, raised and repeatedly deferred | `docs/project_log.md` (feed-gate entry), `docs/project_plan.md:2246`, `docs/architecture/agent-design.md:1213` |
| the feed gate | `agent/routing.py::feedable_herd_growth` |
| species loop and the double-spend (§2.4) | `agent/routing.py::_animal_orders` |
| sheep/cow targets and start days | `agent/portfolio.py:64,74` (`_FIRST_ANIMAL_DAY`, `_SHEEP_TARGET`), `agent/constants.py::COW_TARGET` |
| wool absorption correction (142–394 units/season) | `docs/research/sim_wool_absorption.py`, results doc §"The reason §1.6 gives is wrong" |
| feed-gate top-up that raised the herd to ~10 | `docs/research/simulation-results-feed-gate.md`, `agent-design.md` §6.9 |
| placement throughput as the next constraint (R5) | `docs/research/simulation-results-animal-fetchers.md`, `constants.ANIMAL_FETCHERS` |
| override-technique lesson (patch, don't `replace`) | `docs/research/sim_priority4_liquidation_day.py` docstring; `docs/plans/priority-4/sell-timing.md` P4-4 result box |
| baseline to beat | `pass` $68,221 (sd $4,874, worst $61,852) · `mirror` $49,834 (sd $3,311, worst $43,898), 8 seeds, health 0/0 |
