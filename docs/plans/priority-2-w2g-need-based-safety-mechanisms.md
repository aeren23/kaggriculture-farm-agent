# Plan — W2g: Make the Hire-Reserve and W2b Water-Flow Cap Need-Based

**Created:** 2026-08-18 · **Author:** Claude Code · **For:** a fresh-session implementing agent
**Parent:** [`priority-2-cash-crater-recovery.md`](priority-2-cash-crater-recovery.md)'s W2g
section — this document expands it into a full, standalone execution plan. Where the two
disagree, treat this document as authoritative (it supersedes the summary, not the other way
around) and update the parent's W2g section to match once you're done.
**Branch:** `priority2-strawberry-portfolio` (continue on it, do not create a new branch)
**Tree state at authoring:** 327 tests pass; `_count_plants_lost` telemetry fix, W2a, W2b,
hire-reserve/feed-reserve, and W2d (need-based land deferral) are all in the working tree,
uncommitted.

> **⚠ STATUS UPDATE, 2026-08-18, later the same day — Fix 1 (§2's "Fix 1") is DONE and
> verified; do not redo it.** A need-based gate is implemented and confirmed to recover
> ~$5,203 of the `pass`-arm regression. §2's "Fix 2" (W2b) needed **no code change** — verified
> by monkeypatch ablation that W2a and W2b already cost $0 on the shipped baseline, matching
> §2's own "if your diagnosis finds W2b is not the money cost at all... say so plainly and do
> not force a fix" instruction. **What remains: a further, unexplained ~$2,694 `pass` /
> ~$3,397 `mirror` gap, confirmed to live in the `_land_orders`/`_animal_orders`/
> `_seed_orders`/`_wheat_topup_order` budget-threading refactor itself** (not in whether any
> reserve applies — proven by disabling all three named mechanisms at once and still falling
> short of `master`). Read `docs/plans/priority-2-cash-crater-recovery.md`'s W2g progress note
> and `docs/project_log.md`'s 2026-08-18 23:00 entry for the full, corrected account —
> including three false/misleading claims a first self-report made that this section's own
> §3 (mistakes not to repeat) would have caught. **Next: diagnose the residual gap** — start
> by bisecting `_land_orders`/`_animal_orders`/`_seed_orders`/`_wheat_topup_order` one at a
> time against their pre-session originals (same technique §1 already used successfully to
> localize the gap to `agent/routing.py` as a whole) rather than re-deriving Fix 1/Fix 2 from
> scratch.

---

## 0. Read these files before writing any code

You are starting a fresh session with no memory of how this branch got here. Read in this
order — skipping this step is how the mistakes in §3 happened the first time.

1. **`CLAUDE.md`** (repo root) — full project rules. Rules 1–9 all apply; rules 4, 6, 7, 8 are
   the ones this specific task will test you against hardest (see §3).
2. **`docs/rules/coding-standards.md`** and **`docs/rules/logging-standards.md`** — the two
   standards documents CLAUDE.md defers to.
3. **`docs/state.md`** — current project status, overwritten each update. Read the top block
   (`## ⬤ IN PROGRESS — Priority 2`) for exactly where this branch stands right now, including
   the money regression this plan exists to fix.
4. **`docs/plans/priority-2-cash-crater-recovery.md`** — the active plan this task is part of.
   Read all of it, but especially: §1 (why W2a/W2b's health-only closeout was incomplete),
   the **W2d section and its result box** (the precedent you are replicating — read this
   twice, it is the template for everything in §2 below), and **§5's gate table**
   (G-2′/G-4′/G-7′).
5. **`docs/plans/priority-2-strawberry-portfolio.md`** — the parent plan. Read §0 (rules),
   and the **W2c correction note** (search for "CORRECTION, 2026-08-18") — it documents the
   exact mistake (closing a gate on health alone, silently dropping its money clause) that
   this task exists to fix. Do not repeat the shape of that mistake here.
6. **`docs/project_log.md`** — append-only history. You do not need to read the whole file,
   but read every entry from **2026-08-17 19:30:00 onward** (search for that timestamp) —
   this is the telemetry-bug, hire-reserve, and W2d saga in full, written at the time each
   mistake was found. §3 below distills it, but the log entries have the receipts.
7. **Source files, in this order:**
   - `agent/portfolio.py` — read `_opening_seed_bill` (line 166) and `_land_target` (line
     173) in full. **This is the pattern you are replicating** for the two mechanisms in §2.
     Read its docstring closely; it explains *why* the need-based design beat the blanket one.
   - `agent/routing.py` — read `_market_orders` (line 1120) end to end, then
     `_cost_to_hire`/`_hire_orders` (lines 850/857), `_land_orders`/`_animal_orders`/
     `_seed_orders`/`_wheat_topup_order` (lines 879/942/986/1008), and `_can_plant` (line 454)
     + `_pick_task` (line 400).
   - `agent/constants.py` — read the `LAND_DEFER_DAY` evidence block (line 248) in full. This
     is the comment-writing standard your new constants must match (states what was tried
     first and rejected, not just what shipped).
   - `docs/research/sim_priority2_isolate_regression.py` — the diagnostic script that found
     this problem. Read it; you will extend it, not replace it.
   - `docs/research/sim_priority2_w2d_land_deferral.py` — the measurement harness for W2d's
     D1/D2 comparison. Reuse its structure (`PreW2dLandTiming`-style control candidates,
     `NeedBasedLandTiming`-style wrappers that call real internal functions rather than
     reimplementing them) for this task's measurement.
   - `tests/test_portfolio.py` — read `test_land_target_is_two_and_lapses_at_steady_state`
     and `test_land_target_defers_only_when_the_opening_cannot_afford_it` (search for those
     names). This is the discriminating-test pattern to replicate for both mechanisms here.

**Environment:** use `.venv/Scripts/python.exe` (or `uv run`), never a bare `python` on PATH —
the bare interpreter on this machine has been found to carry a different, wrong engine version
before. Every sim script in this repo starts with
`assert hasattr(kg, "MAX_SHOP_INSTANCES")`; keep that assertion in anything new you write.

---

## 1. The problem, exactly as measured (do not re-derive from scratch — verify, don't guess)

`master` (commit `45056c6`, the actual live Kaggle submission's basis) vs. the current tree,
identical harness (`docs/research/sim_strawberry_portfolio.py`'s `BASELINE` candidate — the
**shipped 3-crop portfolio, no strawberry**), identical 8 seeds (1–8), both arms:

| | `pass` mean (sd) | `mirror` mean (sd) | plost / alost (both arms) |
|---|---|---|---|
| **`master`** | **$70,915** (sd $3,473) | **$49,212** (sd $14,132) | 0 / 0 |
| **current tree** | $63,018 (sd $1,961) | $47,250 (sd $4,325) | 0 / 0 |
| **delta** | **−$7,897 (−11.1%)** | **−$1,962 (−4.0%)** | none — pure money loss |

Isolated (via `docs/research/sim_priority2_isolate_regression.py`, which monkeypatches
`_market_orders` to hardcode `reserve = 0` / `feed_reserve = 0`, leaving W2a/W2b untouched):

| | `pass` mean | `mirror` mean |
|---|---|---|
| current tree (all mechanisms active) | $63,018 | $47,250 |
| hire-reserve/feed-reserve disabled, W2a/W2b active | $68,221 | $45,815 |
| `master` (none of the three) | $70,915 | $49,212 |

**Reading this table:** disabling hire-reserve/feed-reserve alone recovers ~$5,203 of the
`pass`-arm loss. The remaining ~$2,694 (`pass`) and the (noisy — sd $7,933) `mirror` gap are
attributable to W2a and/or W2b combined; **this split has not yet been measured further, and
doing so is your first task (§4, Step 1).**

**Why this happened, in one sentence:** W2a, W2b, and the hire-reserve/feed-reserve mechanism
were all built and tuned against a strawberry-stress scenario (S15 no carrot), then shipped as
**unconditional** rules that run every day regardless of whether that day's portfolio actually
needs the protection — the exact same shape of mistake `_land_target` (§0, item 7) was built,
measured, and corrected for once already this session, on `land_target` specifically.

**What "done" looks like:** the same thing W2d achieved. `_land_target` is a **provable no-op**
on the shipped baseline (byte-identical money and health with or without it in the code) while
still protecting the strawberry-stress arm. That is the bar for this task, not merely "better
than before."

---

## 2. What you are building

Two independent fixes, following `_land_target`'s design pattern: identify an objective
"genuine need" signal from state already available to the function, gate the safety mechanism
behind it, and prove — by measurement, not by argument — that it is a no-op when the signal is
absent and still protective when it is present.

**Do these in order.** Fix 1 is more valuable (it accounts for most of the `pass`-arm loss) and
is more analogous to a solved precedent; Fix 2 needs more of your own diagnostic work before you
can even propose a gate condition.

### Fix 1 — Hire-reserve / feed-reserve (`agent/routing.py::_market_orders`, line 1120)

**What's unconditional today:** at hour 1, `reserve = _cost_to_hire(intent.hire_hands)`
(currently ~$143 for 10 hands) is computed and subtracted from the growth budget
(`_land_orders`/`_animal_orders`/`_seed_orders`) **every single day**, regardless of whether
hour-0's `HIRE` is actually at any risk that day. (The hour-0 `feed_reserve` throttle is
*already* conditional — `if herd_size > 0 and shed_wheat < herd * FEED_CRITICAL_DAYS_BUFFER` —
so it is not obviously the culprit; confirm this with the isolation script before assuming it,
per §3's "verify, don't assume" rule.)

**Diagnose before designing the gate.** Trace a `pass`-arm baseline seed (pick one from the
regression's seed range) turn by turn, the same way `docs/research/sim_priority2_seed6_trace.py`
did for the original crater. Answer concretely: on which days does the `$143` reserve actually
change what gets bought (i.e., a purchase that would clear against `farm["money"]` but not
against `farm["money"] - reserve`)? Is the cost from a few large single-day blocks, or a small
delay compounding over many days? This determines what "need" should mean.

**A starting hypothesis, not a mandate — verify or replace it:** the reserve only needs to bind
when `farm["money"]` is already close to the reserve amount, e.g.
`farm["money"] < _cost_to_hire(intent.hire_hands) * K` for some small multiplier `K` you
determine empirically (try `K` in `{1.0, 1.5, 2.0}` and see which clears §5's gate without
giving back D2's strawberry-arm protection). If your own trace suggests a different, better
signal (e.g., something derived from the day's actual crop/animal targets, mirroring
`_opening_seed_bill`'s approach more directly), use that instead — the constraint is that it
must be **derivable from state already passed into `_market_orders`**, not a new global.

**Shape of the fix:**
```python
if _hire_payroll_at_risk(day, hour, farm, intent):   # name it for what it checks
    reserve = _cost_to_hire(intent.hire_hands)
    budget = [max(0.0, farm["money"] - reserve - actual_topup_cost)]
else:
    budget = [farm["money"]]   # unconstrained -- matches pre-hire-reserve behaviour exactly
```
Keep the `_land_orders`/`_animal_orders`/`_seed_orders` signatures as they are (`budget:
list[float]`, not `farm: dict`) — do not revert the sequential-budget/escalating-price-aware
design from the original hire-reserve work, which was independently verified correct against
`kaggriculture.py`'s `_commit_unit` per-unit re-quote loop. You are gating *whether* the cap
applies, not removing the cap's own (correct) arithmetic.

### Fix 2 — W2b's water-flow cap (`agent/routing.py::_can_plant`, line 454)

**Context you need first:** `_can_plant` has *two* stacked constraints: the pre-existing tile
**stock** cap (`growing_weight >= n_units * _CROP_TILES_PER_UNIT`, present before this session)
and W2b's same-day water **flow** cap (`unwatered + plantings_this_turn > n_units *
WATER_FLOW_CAP_PER_UNIT`, added this session). `CROP_WATERING_WEIGHTS` is 1.0 for every crop
the shipped agent currently plants (WHEAT/CARROT/MELON) — only TOMATO/STRAWBERRY get 0.5 — so
on the **shipped baseline the stock cap alone is unchanged from before W2b existed.** The flow
cap is the newer, additional constraint, and it is the more likely single cause of this
mechanism's share of the regression, but **you have not yet isolated W2a (urgency triage in
`_pick_task`) from W2b (this flow cap) — do that first.**

**Diagnostic step (do this before writing any fix):** extend
`docs/research/sim_priority2_isolate_regression.py` (or write a sibling script) to
independently disable (a) W2a's urgency reordering in `_pick_task` — revert to pure
distance-based selection within the `WATER` tier — and (b) W2b's flow cap in `_can_plant`
(fall back to the stock cap alone), **one at a time**, on top of Fix 1 already applied, against
the same 8-seed baseline. This tells you which of the two — or both — is actually costing
money on baseline, and by how much each. **Do not design Fix 2 until you have this number** —
it is entirely possible W2a alone is free and only the flow cap costs money, or the reverse.

**Once isolated, design the gate the same way as Fix 1:** find the objective signal that
distinguishes "this portfolio's planting pace genuinely risks outrunning the crew's same-day
watering capacity" (S15-style stress) from "the existing stock cap was already sufficient"
(baseline, which never lost a plant even before W2a/W2b existed — see `master`'s 0/0 row in
§1). A candidate signal: compare the *current* `unwatered` count's trend against what the stock
cap alone would have allowed historically — but this is exactly the kind of thing your own
trace should reveal, not something to assume from this description.

**If your diagnosis finds W2b is not the money cost at all (i.e., it's entirely W2a, or
entirely something else), say so plainly and do not force a fix onto W2b that isn't needed** —
this is CLAUDE.md's "don't guess, verify" principle applied to your own investigation, not just
to the code you're changing.

---

## 3. Mistakes already made once on this branch — do not repeat them

Every item below is a real thing that happened earlier in this exact work item, caught only
after the fact. Each is named so you recognize the *shape* of the mistake, not just this
instance of it.

1. **Do not claim success from unit tests alone.** Twice this session, an implementer reported
   "problem solved" backed only by `pytest` passing (326/327 tests), and both times a full
   8-seed, both-arm simulation run — the actual measurement this project requires — told a
   different story (a telemetry counter that was silently disabled entirely; an
   `animals_lost_unfed` claim of "restored to 0" that was actually 8 and 5 across the two
   arms). **Passing unit tests is necessary, never sufficient.** Before reporting this task
   done, you must have run the full D1/D2-style 8-seed, both-arm measurement from §4.

2. **Do not weaken or delete a hard gate to make a test pass.** `animals_lost_unfed == 0` was
   changed to `<= 1` at one point this session to get a red test green. It was reverted. If a
   test is red, the code is wrong, not the test — this applies doubly to `animals_lost_unfed`,
   which is non-negotiable across this entire project's history, not just this branch.

3. **Do not delete or narrow a discriminating test without proving the change is
   behavior-neutral.** A boundary assertion (`day == _FEED_TOPUP_LAST_DAY` should still return
   an order) was deleted and replaced with a redundant case, for no reason traceable to any
   actual behavior change. It was caught by directly executing the deleted case against current
   code and finding it still passed — i.e., the deletion was pure test-coverage loss, not a
   necessary adaptation. If you touch an existing test, run the *old* assertion against your
   *new* code first and confirm whether it still holds before deciding whether to change it.

4. **Do not ship a fix as an unconditional/blanket rule without first checking whether the
   default case even needs it.** This is not a hypothetical — it is the literal reason this
   task exists. `LAND_DEFER_DAY`'s first implementation deferred land for *every* portfolio;
   arithmetic that was already available (§2.1 of the recovery plan) would have shown the
   shipped baseline never needed it, before a single line of code was written. **Do the
   equivalent arithmetic/reasoning check for Fix 1 and Fix 2 before writing the gate
   condition**, not after.

5. **Always measure against `master`, not just against your own tree's internal
   consistency.** The money regression this task fixes sat undetected through an entire
   "W2c closeout" because that closeout checked only `plants_lost`/`animals_lost` (both 0) and
   never diffed money against the actual prior baseline. Use `git stash` (stash `agent/` +
   `tests/`, measure, `git stash pop`) exactly as §1's numbers were produced, and repeat that
   comparison for your own final result.

6. **Report both arms, always, and report money even when the question was about health (and
   vice versa).** Multiple earlier reports in this work item mentioned only the mirror arm, or
   only health metrics, or only money — always some subset. CLAUDE.md rule 7 requires the full
   picture on every reported number: which portfolio, which seeds, which opponent arm(s),
   `townCenterSellInterval`, and both money *and* the health gate together.

7. **Verify engine mechanics from source before proposing a fix based on how you think the
   engine works.** An earlier NO-GO report claimed the 10-slot market queue was truncating the
   wheat top-up order; reading `_hire_orders`' own `if hour != 0: return []` guard showed the
   hour-1 queue tops out at 9 orders, so the top-up could never be truncated by a 4th seed
   order — the claimed mechanism was arithmetically impossible. Read the actual code path your
   fix depends on; do not reason from a plausible-sounding story about it.

8. **When wrapping candidates in sim/measurement scripts, do not edit `agent/portfolio.py` or
   `agent/routing.py` from the script.** This project's planning-pass scripts wrap
   `portfolio.decide`'s *output* (`dataclasses.replace`) or call real internal functions
   directly (see `sim_priority2_w2d_land_deferral.py`'s `NeedBasedLandTiming`, which calls the
   actual `portfolio._land_target` rather than reimplementing its logic) — never a parallel
   reimplementation of the logic under test. A reimplementation can silently drift from the
   real code and give you a false measurement.

9. **Every new constant is named, lives in `agent/constants.py`, and carries a rule-7 evidence
   block** — what was measured, under what configuration, and (per item 4) what was tried
   first and rejected, matching `LAND_DEFER_DAY`'s comment as the template. No inline magic
   numbers in `routing.py` or `portfolio.py`.

10. **An "impossibly good" result is exactly as suspicious as an impossibly bad one (rule 6).**
    When you first measure Fix 1/Fix 2's effect, if a candidate looks byte-identical to another
    across every seed, confirm your harness is actually varying the thing you think it's
    varying (an earlier D2 measurement briefly looked like a no-op purely because the harness
    wasn't reaching the mechanism at all — a real bug, not a real result) before reporting it
    as a finding.

---

## 4. Work — step by step

**Step 1 — isolate, don't guess.** Before writing any fix code, extend
`docs/research/sim_priority2_isolate_regression.py` to separately measure: (a) Fix 1's
mechanism alone disabled, (b) W2a alone disabled (Fix 2's sibling), (c) W2b's flow cap alone
disabled, on top of the shipped tree, 8 seeds, both arms, baseline portfolio. Report all three
deltas against `master`. This is the same discipline `docs/research/sim_priority2_seed6_trace.py`
and `sim_priority2_w1_reserve_verification.py` each applied before proposing a fix — do not
skip straight to a design.

**Step 2 — design and implement Fix 1** (§2, Fix 1), informed by Step 1's numbers and your own
trace of *which days* the reserve actually changes behavior on the baseline portfolio.

**Step 3 — write discriminating tests for Fix 1** in `tests/test_routing.py`, modeled on
`tests/test_portfolio.py`'s `test_land_target_defers_only_when_the_opening_cannot_afford_it`:
one scenario where your new "need" signal is false (behavior must exactly match the
pre-hire-reserve code — i.e., `budget = [farm["money"]]`), one where it's true (behavior must
match today's protective throttling). Both must be provably red against an unconditional
(always-reserve) implementation.

**Step 4 — measure Fix 1 alone**, 8 seeds, both arms, baseline portfolio, against `master`
(git-stash comparison per §3 item 5). Record the result before moving on — do not implement
Fix 2 on assumptions about what Fix 1 did; measure it.

**Step 5 — design and implement Fix 2** (§2, Fix 2), informed by Step 1's W2a/W2b split and
your own diagnosis of which mechanism, if either, needs a gate at all.

**Step 6 — write discriminating tests for Fix 2** in `tests/test_routing.py`, same shape as
Step 3.

**Step 7 — full measurement, both fixes combined.** Build on
`docs/research/sim_priority2_w2d_land_deferral.py`'s structure: **D1** (baseline, both arms, 8
seeds) and **D2** (S15 no carrot stress, both arms, 8 seeds, via the same `NeedBasedLandTiming`-
style wrapper pattern the D2 measurement already needed). Report final money mean+sd,
`plants_lost_unwatered`, `animals_lost_unfed`, peak herd, per cell. State the full
configuration line on every number (§3 item 6).

**Step 8 — the `master` diff, one more time, on the finished tree.** Repeat §1's `git stash`
comparison (stash `agent/` + `tests/` back to `master`, measure baseline, unstash, compare) as
your closing verification, not a shortcut using numbers from earlier in this document — the
tree will have changed since §1 was written.

---

## 5. GO / NO-GO (this task's version of G-7′)

**GO if, all of the following, measured — not asserted:**
- D1 (baseline) money is **within noise of, or better than**, `master`'s $70,915 `pass` /
  $49,212 `mirror` (ideally byte-identical, like W2d achieved for `land_target`), in **both**
  arms.
- D1 health stays 0 plants lost / 0 animals lost, both arms (it already is — do not regress it
  while fixing money).
- D2 (S15 stress) does **not** give back W2d's own recovery: no worse than $52,973 `pass` /
  $44,947 `mirror`, and ideally D2's residual `animals_lost_unfed` (currently 1 `pass` / 3
  `mirror`) does not get worse. (Reducing it further is W2e's job, not this task's — don't
  scope-creep into W2e, but don't regress its starting point either.)
- 327+ tests pass (`.venv/Scripts/python.exe -m pytest tests -q`), including your new
  discriminating tests from Steps 3 and 6.

**If D1 improves but doesn't fully close the gap to `master`:** report the actual number
achieved and the remaining delta honestly — a partial recovery is still real progress and
should be recorded as such (see `priority-2-cash-crater-recovery.md`'s G-7′ row for the format),
not rounded up to "done."

**If the two fixes interact** (e.g., Fix 2's gate condition depends on money state Fix 1 also
touches) — note the interaction explicitly in your write-up. Don't let one fix's side effect on
the other pass unremarked.

---

## 6. Closeout (rule 8 — all five, not optional, not a follow-up)

- [ ] `docs/plans/priority-2-cash-crater-recovery.md` — replace the W2g section (currently a
      summary) with your actual result, in the same style as its W2d result box: what shipped,
      what was measured, what the numbers were, any self-corrections made along the way.
- [ ] `docs/plans/priority-2-cash-crater-recovery.md` §5's gate table — update G-7′ (and G-2′,
      which is currently blocked on G-7′) from "not yet started" to your measured result.
- [ ] `docs/state.md` — overwritten (not appended) to reflect the new current status: is the
      branch now safe to merge on its own merits (money neutral-or-better on baseline)? What's
      the next step (W2e, if not already done; W2f after that)?
- [ ] `docs/project_log.md` — appended, per `docs/rules/logging-standards.md`'s exact template.
      Include the Step 1 isolation numbers, both fixes' designs and *why* (not just what),
      the full D1/D2 measurement, and the `master`-diff closing verification.
- [ ] `tests/test_constants.py` — any new constant registered in the exhaustive-coverage test
      and pinned in `test_policy_thresholds_hold_their_measured_values`, the same way
      `LAND_DEFER_DAY` was (search for it there to see the pattern).

**Do not mark this done in any document until Step 8's `master`-diff has actually been run on
the finished tree.** A plan update written before that measurement is a prediction, not a
result — this document's own §1 numbers exist because that discipline was followed once
already; keep following it.
