# Plan — W2f: the strawberry decision, and why it comes before W2e

**Created:** 2026-08-19 · **Author:** Claude Code
**Status:** READY TO EXECUTE · **Branch:** `priority2-strawberry-portfolio` (continue on it)
**Tree state at authoring:** `be948e1`, 328 tests pass, `agent/` clean
**Answers:** "redesign W2e need-based, or go to W2f?" — **W2f, with one cheap prerequisite
that is neither of those two things.**

> **Rules:** inherits §0 of the parent plan (CLAUDE.md rules 1–9). Binding hardest here:
> **rule 9** (a figure measured at one scale does not transfer to a decision at another —
> this is the core of the verdict below), **rule 7** (state the configuration; both arms;
> a sign disagreement is the finding), and **rule 6** as re-learned in W2g (**never judge
> on a mean alone — sd and worst-seed are part of every report**).

---

## 1. Verdict

**Go to W2f. Do not redesign W2e yet.** Two independent reasons, one of which is decisive
on its own:

1. **W2e's value is *conditional* on W2f's answer; W2f's value is unconditional.** W2e
   exists only to clean up `animals_lost_unfed` on strawberry-inclusive portfolios — it was
   measured three times to *cost* money on the shipped baseline and never to help it. If
   W2f returns NO-GO, every hour spent on W2e is worth exactly zero. If W2f returns GO, W2e
   is still there to do, now with a known target. **Doing conditional remediation before
   the conditioning information is the classic ordering error**, and here it costs a third
   of the remaining runway.
2. **W2e is very likely solving a problem that does not exist at the scale W2f will
   ship.** This is rule 9, precisely. See §2.

And a third finding that changes what W2f itself should look like: **W2f cannot be measured
honestly today** — there is an engine-derived planting-cutoff defect that silently
handicaps strawberry. It is cheap, provably baseline-safe, and must land first. See §3.

---

## 2. Why W2e is probably moot — rule 9, on the residual it targets

W2e's entire justification is D2's residual `animals_lost_unfed`: **1 (`pass`) / 3
(`mirror`)**. That figure was measured at **S15** — the *largest* allocation in W2f's
sweep. Its root cause is documented in this line's own recovery plan §2.1: the opening seed
bill exceeding the opening bank, pinning cash near $0 for two weeks.

| portfolio | seed bill | + day-0 land | vs $3,000 opening bank |
|---|---|---|---|
| baseline (W16/C14/M15) | $1,640 | $2,640 | **fits**, $360 spare |
| **S5** (W16/M15/S5) | $1,860 | $2,860 | **fits**, $140 spare |
| **S8** (W16/M15/S8) | $2,160 | $3,160 | short by $160 |
| S15 no carrot | $2,860 | $3,860 | **short by $860** |

**S5 fits the opening bank outright. S8 misses by $160 — and W2d's land deferral already
covers exactly that case.** The cash crater that produced the animal losses is an S15
phenomenon. Redesigning W2e now means building a fix, sized against S15's failure, for a
configuration W2f may well never recommend — the same substitution this project has now
made five times and named as rule 9.

**W2f's screen tests this for free.** If S5/S8 come back health-clean, W2e is not merely
deprioritized — it is *unnecessary for anything we would ship*, and that is a result worth
having before spending a day on it.

### 2.1 The cost side, calibrated by measurement rather than optimism

W2e's cost estimate must be revised up, not carried forward from the plan's original
"Layer B, cheap" framing. **Three iterations were built and measured on 2026-08-19; each
found a genuine and *different* defect** (`docs/project_log.md`'s `[2026-08-19 06:00:00]`):

| iteration | design | what it hit |
|---|---|---|
| 1 | empty-tiles-now − seeds held | Punished the agent's *normal* 20–28-unit standing seed backlog as scarcity. D1 `pass` −$10,089, mirror worst-seed → $30,788. |
| 2 | stable land ceiling + animal-tile reservation | Reserving land for `cow_target=16` choked WHEAT purchases *at the moment the herd needed feed*. 3 tests red. |
| 3 | land ceiling only | Exposed the pre-existing day-21 feed-cutoff risk on a new seed; the fix for *that* then broke D2 `pass` (`plost=35`, one seed → $0). |

Three-for-three on "a plausible design meets a real, previously-invisible interaction."
A fourth attempt should be budgeted at **≥1 day with a real chance of a fifth**, not as a
quick win. Against a **2026-08-25** abort that is a material fraction of what is left.

---

## 3. The prerequisite — a planting cutoff that is wrong for ongoing crops

**Verified against `agent/constants.py` and `agent/routing.py`, not assumed.**
`planting_cutoff_passed` computes `day > _SEASON_DAYS − first_yield_day − _DELIVERY_BUFFER_DAYS`.
That formula is correct for a one-shot crop, which yields once and is done. **Strawberry is
`ongoing`: it yields at `planted_day + 10, +12, +14, +16`** (parent plan §2.1a, engine
`_daily_refresh_plants`). The formula ignores every production after the first.

Measured directly (season ends day 29):

| planting day | strawberry yields realized | of 4 |
|---|---|---|
| ≤ 13 | e.g. day 13 → 23, 25, 27, 29 | **4 of 4** |
| 14 | 24, 26, 28 | 3 of 4 |
| 15 | 25, 27, 29 | 3 of 4 |
| 16 | 26, 28 | 2 of 4 |
| 17 | 27, 29 | 2 of 4 |
| **18 (currently still allowed)** | 28 | **1 of 4** |

**The current cutoff permits strawberry planting through day 18.** A day-18 tile costs the
full $100 seed, occupies ground for 11 days, demands watering every other day for all of
them — and returns **one** unit. Days 14–18 are a standing 25–75% write-off on the most
expensive seed in the game, paid in the exact currency CLAUDE.md names as strawberry's
binding constraint: **crew throughput** ("the prize is real and we cannot currently reach
it — it needs Layer B throughput").

**Every prior strawberry measurement in this project's history ran with this defect.** The
recovery plan §3 already lists the old sweep's −$8,158 to −$24,204 figures as stale for
other reasons; this is one more, and it points the same direction — those numbers were
**pessimistic**, not neutral.

**This fix is a provable no-op on the shipped agent, by the same argument that made W2d
safe.** Only `TOMATO` and `STRAWBERRY` carry `ongoing: True`; `portfolio._crop_targets`
contains neither (verified). A cutoff correction scoped to ongoing crops therefore cannot
change a single decision the shipped baseline makes — zero regression risk, and no D1
re-measurement needed to prove it beyond a byte-identical check.

---

## 4. The work

### W2f-0 — Correct the ongoing-crop planting cutoff (prerequisite, cheap, baseline-safe)

**Change** — `agent/routing.py::planting_cutoff_passed`. An ongoing crop must complete
`(max_yield − 1) × interval` extra days beyond `first_yield_day`:

```
effective_lead = first_yield_day + ((max_yield - 1) * interval if ongoing else 0)
return day > _SEASON_DAYS - effective_lead - _DELIVERY_BUFFER_DAYS
```

- Derive it from `constants.CROPS` — **do not hardcode `STRAWBERRY_LAST_PLANTING_DAY = 13`**
  as a magic number (rule 4). The formula reproduces 13 for strawberry on its own; assert
  that in the test rather than asserting the constant.
- Note the parent plan §5 quotes `13`; the formula above gives `30 − 16 − 2 = 12`. **The
  one-day gap is real and must be resolved explicitly, not split.** 13 assumes the final
  day-29 production can be harvested *and* sold the same turn — which CLAUDE.md's mechanics
  summary says works ("Same-turn `HARVEST` → `DROP`/`PLACE` → `SELL` works"). 12 keeps
  `_DELIVERY_BUFFER_DAYS`' margin. **Ship 12** (the buffer exists for the routing latency
  the endgame trace already demonstrated), and record 13 as the measured alternative to
  sweep if W2f is marginal.

**Tests:** strawberry's last allowed planting day is 12 and day 13 is refused; **wheat,
carrot and melon's cutoffs are byte-identical to today's** (26/26/18) — the discriminating
half, proving the change cannot touch the shipped portfolio.

**Verification, not measurement:** run the 8-seed D1 baseline once and confirm it is
**byte-identical** to `be948e1`'s $68,221 / $49,834. It must be, by §3's argument; if it is
not, something is wrong with the scoping and the change stops there.

**Done when:** tests pass, D1 byte-identical, no constant added to `constants.py`.

> **W2f-0 RESULT, 2026-08-19 — DONE.** Implemented exactly as specified above, shipping
> **12** as the last allowed strawberry planting day. `test_strawberry_cutoff_accounts_for_all_four_productions`
> and `test_one_shot_crop_cutoffs_are_unchanged_by_the_ongoing_crop_fix` added; 330 tests
> pass. **D1 confirmed byte-identical** to the `be948e1` reference on every seed: `pass`
> $68,221 (sd $4,874), `mirror` $49,834 (sd $3,311, worst $43,898) — no drift anywhere.
> No constant added; the formula derives the cutoff from `constants.CROPS` directly. Full
> account: `docs/project_log.md`'s `[2026-08-19 07:00:00]` entry. **Proceed to W2f-1.**

---

### W2f-1 — Screen the small end (seeds 1–3, cheap, decides what gets 8 seeds)

**The harness is already built** — `docs/research/sim_strawberry_portfolio.py`'s `ROUND2`
already contains exactly the right candidate set, unchanged since it was written:

| candidate | funding shape |
|---|---|
| `BASELINE` | control |
| `S5 add` | additive under W2d's deferred-land opening |
| `S8 add` | additive |
| `S5 no carrot` | carrot-displacing |
| `S8 <- melon(7)` | melon-displacing (like-for-like: melon shares `first_yield_day` 10) |
| `S15 <- melon(0)` | melon-displacing, large |

Run `--round2` at seeds 1–3, **both arms**. Report mean, **sd**, **worst seed**,
`plants_lost_unwatered`, `animals_lost_unfed`, peak herd.

**Promote to W2f-2 only** candidates that, on the mirror arm, are within one baseline sd of
control or better, **and** are health-clean. Kill the rest. Do not promote on `pass`-arm
strength alone — four instances in this project's record of a `pass` result failing to
survive contention, plus W2g's finding that `pass` actively rewards the un-throttled
growth that crashes mirror.

> **W2f-1 RESULT, 2026-08-19 — DONE.** `sim_strawberry_portfolio.py --round2 --quick`
> (seeds 1–3, both arms). Full table in `docs/project_log.md`'s `[2026-08-19 08:00:00]`
> entry; summary:
>
> | candidate | straw planted | mirror | pass | health |
> |---|---|---|---|---|
> | `S5 add` / `S8 add` | **0.0** (never planted — additive funding does not work once land/crew is saturated, confirming the known finding) | n/a | n/a | clean, but not a real strawberry test |
> | `S5 no carrot` | 4.0 (matches target) | mixed, within noise | positive | **clean, both arms** |
> | `S8 <- melon(7)` | 6.0 | **−$24,145**, 0/3 | **−$42,048**, 0/3 | **plants_lost=12, both arms** |
> | `S15 <- melon(0)` | 10–11.7 | **−$3,441**, 0/3 | **−$21,481**, animals_lost=3 | violated |
>
> **`S5 no carrot` is the sole survivor.** Melon-displacement is not a viable funding
> mechanism at either scale tested here — both variants are catastrophic, not merely
> unprofitable, contradicting the plan's original funding hypothesis (§6.2 of the
> strawberry doc). **Promoted to W2f-2.**

---

### W2f-2 — Promote survivors to 8 seeds, both arms

**GO if, on the mirror arm:** beats the `be948e1` baseline ($49,834) by **more than one sd
on ≥ 6/8 seeds**, **and** `animals_lost_unfed == 0`, `plants_lost_unwatered == 0`, **and**
— carried forward from W2g, non-negotiable — **sd ≤ $5,000 and worst seed ≥ $40,000.**

> **The distribution clause is not boilerplate.** W2g proved `master`'s own higher mirror
> *mean* concealed a 3-of-8-seed collapse to ~$31k at sd $14,132. A strawberry allocation
> that wins on the mean while widening the distribution is a **losing** change under
> CLAUDE.md's stated objective ("reducing variance beats chasing the leaderboard top"), and
> must be reported as such rather than accepted.

**If GO:** *then* W2e becomes worth designing — need-based from the start, against the
specific allocation that won, with the residual measured at *that* scale rather than S15's.
Update CLAUDE.md's "Skip tomato and strawberry" line in the same commit (parent plan §8).

**If NO-GO:** record the negative and **close the strawberry line**. W2a/W2b/W2d/W2g ship
on their own merits — that is the containment this whole plan family was built around — and
the remaining runway goes to merging and to gap-analysis Priorities 3+.

> **W2f-2 RESULT, 2026-08-19 — DONE. NO-GO.** `sim_strawberry_portfolio.py`, `S5 no
> carrot` vs. `BASELINE`, 8 seeds, both arms, W2f-0's corrected cutoff active. Per-seed
> detail: `docs/research/sim_priority2_w2f2_s5_perseed.py`'s output, recorded in
> `docs/project_log.md`'s `[2026-08-19 08:00:00]` entry.
>
> | | mean | sd | worst seed | health |
> |---|---|---|---|---|
> | baseline, mirror | $49,834 | $3,311 | $43,898 | 0/0 |
> | **S5 no carrot, mirror** | **$44,789** (−$5,045) | **$8,847** | $29,829 | **0/0** |
> | baseline, pass | $68,221 | $4,874 | $61,852 | 0/0 |
> | **S5 no carrot, pass** | **$64,960** (−$3,261) | $5,472 | $51,432 | **0/0** |
>
> **Health is clean in both arms, zero exceptions across all 16 episodes — the cutoff fix
> (W2f-0) genuinely closed the correctness risk.** But money **loses** on both arms rather
> than beating baseline, mirror's loss (−$5,045) exceeds baseline's own sd, and mirror
> variance more than doubles (sd $8,847 vs. $3,311) — failing the GO bar on every count
> (does not beat baseline; sd $8,847 > $5,000; worst seed $29,829 < $40,000). Per-seed
> detail shows most seeds close or mixed (three of eight even beat baseline outright:
> seeds 3, 4, 8) but **seeds 2 and 6 collapse** ($30,404 and $29,829 against baseline's
> $46,729 and $51,770 on those same seeds) — those two seeds alone explain essentially all
> of the sd increase and the mean loss. Not investigated further: the plan's own NO-GO
> branch is to record and close, not diagnose every losing seed, and S5 is already the
> smallest, most cash-conservative allocation in the sweep — a worse outcome at any larger
> allocation was already the expectation set by §2's arithmetic.
>
> **Verdict: NO-GO. The strawberry line is closed.** W2a/W2b/W2d/W2g ship on their own
> merits, independently verified throughout this plan family. W2e's redesign is now moot
> (§1: its value was always conditional on this answer). Remaining runway goes to merging
> `be948e1`+`5619bcc` and to gap-analysis Priorities 3+, per §5 below and this document's
> §6/§8.

---

### W2f-3 (conditional, only if W2f-2 is marginal) — the strong-opponent archetype

The parent plan §5 marks this load-bearing on any strawberry re-test and it has **still
never been built**. Do not build it speculatively: it only changes a decision if W2f-2
lands close to its threshold, where `mirror` self-play may be flattering a strategy that a
differently-shaped opponent would punish. If W2f-2 is decisive in either direction, skip.

> **SKIPPED, 2026-08-19 — a deliberate scope decision, not an oversight.** W2f-2's result
> was decisive: `S5 no carrot` lost money in *both* arms, missed every clause of the GO bar
> (not merely the mean), and mirror self-play — the arm a strong-opponent archetype would
> most plausibly overturn — was itself one of the two arms that lost. There is no plausible
> way a harder opponent makes a losing allocation win. Building the archetype now would
> spend runway confirming a conclusion the data already settles. If the strawberry line is
> ever reopened (a materially different funding mechanism or allocation shape — see the
> parent plan's "Do not" table), the archetype becomes load-bearing again at that point, not
> before.

---

## 5. Recommended alongside: merge what is already won

Independent of W2f, and worth doing early rather than at the abort date. `be948e1` is
**ahead of the live submission on the decisive arm** — mirror $49,834 at sd $3,311 (worst
$43,898) against `master`'s $49,212 at sd **$14,132** (worst **$30,926**) — for a −$2,694
`pass`-arm cost that sits inside `master`'s own $3,473 sd. W2a/W2b/W2d/W2g are all closed
and independently verified.

**Holding that behind an uncertain strawberry result is the risk, not the reward.** Merging
first also means a NO-GO on W2f costs nothing at all.

---

## 6. What NOT to do

| temptation | why not |
|---|---|
| Redesign W2e first "to unblock W2f" | It does not block W2f. W2f's control and candidates carry the same residual, so the *comparison* stays valid; and at S5/S8 the residual's root cause (§2) likely never occurs. |
| Hardcode `STRAWBERRY_LAST_PLANTING_DAY = 13` | Rule 4, and it hides the ongoing-crop formula that is the actual fix. Derive from `CROPS`; assert the resulting day in a test. |
| Start the sweep at S15/S25/S40 | §2's arithmetic: the large end is where the opening breaks. Small end first, promote upward — the plan has said this since it was written and it has still never been done in that order. |
| Fund strawberry by cutting carrot without the control | Measured −$6,915 standalone; that control is the only reason a spurious correlation was caught once already. `S5 no carrot` is in the set *with* `BASELINE` for exactly this reason. |
| Judge W2f on mean alone | W2g. Every report states mean, sd, worst seed. |
| Read the old −$8,158…−$24,204 sweep as settled evidence | Stale on four counts now: broken plant counter, pre-W2d cash crater, pre-W2g ordering, and §3's cutoff defect — all four biased *against* strawberry. |

---

## 7. Risks

| # | risk | mitigation |
|---|---|---|
| R1 | §2's claim that S5/S8 avoid the animal losses is inference, not measurement | W2f-1's screen measures it directly at 3 seeds. If S5/S8 come back with losses, that is the finding — and *then* W2e's redesign is justified with a correctly-scaled target. |
| R2 | The cutoff fix (W2f-0) changes shipped behaviour despite §3's argument | The D1 byte-identical check is the gate; a non-identical result halts the change rather than being explained away (rule 6). |
| R3 | 12-vs-13 on the cutoff is chosen, not swept | Stated as chosen, with the mechanism for each recorded. Sweep only if W2f-2 is marginal — and say plainly it was not swept otherwise (the `_FEED_TOPUP_MONEY_FRACTION` defect). |
| R4 | **2026-08-25 abort, 6 days out** | W2f-0 is hours; W2f-1 is a 3-seed screen. The decision-producing steps are front-loaded deliberately, and §5's merge means a NO-GO costs nothing. W2f-3 is the only droppable item. |
| R5 | W2f GOs, and W2e turns out to be needed after all | Accepted, and cheaper in that order: W2e would then be designed against the winning allocation's *measured* residual rather than S15's, which is strictly better information than it has today. |

---

## 8. Closeout (rule 8)

- [ ] `docs/plans/priority-2-cash-crater-recovery.md` — G-6′ row resolved GO or NO-GO
- [ ] `docs/state.md` — overwritten to post-decision status
- [ ] `docs/project_log.md` — appended per `docs/rules/logging-standards.md`
- [ ] Results doc under `docs/research/` with the per-seed distributions (mean/sd/worst)
- [ ] **If GO:** `CLAUDE.md`'s "Skip tomato and strawberry" line updated in the same commit

`docs/project_plan.md` has no Priority-2 row (verified in W2g's closeout — the line is
tracked entirely through this `docs/plans/priority-2-*.md` family's gate tables).

---

## Appendix — anchors

| what | where |
|---|---|
| sweep harness, `ROUND2` candidate set | `docs/research/sim_strawberry_portfolio.py` (`--round2`) |
| planting cutoff (W2f-0's target) | [`routing.py`](../../agent/routing.py) `planting_cutoff_passed`, `_DELIVERY_BUFFER_DAYS`, `_SEASON_DAYS` |
| ongoing-crop production schedule | parent plan §2.1a; engine `_daily_refresh_plants` |
| W2e's three failed iterations | `docs/project_log.md` `[2026-08-19 06:00:00]`; recovery plan's W2e result box |
| baseline to beat (`be948e1`) | `pass` $68,221 (sd $4,874) · `mirror` $49,834 (sd $3,311, worst $43,898) |
| distribution gate precedent | `docs/plans/priority-2-w2g-topup-ordering-and-variance.md` §2, G-7′ |
| recovery plan / parent plan | [`priority-2-cash-crater-recovery.md`](priority-2-cash-crater-recovery.md) · [`priority-2-strawberry-portfolio.md`](priority-2-strawberry-portfolio.md) |
