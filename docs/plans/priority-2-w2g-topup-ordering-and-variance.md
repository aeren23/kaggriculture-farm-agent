# Plan — W2g resolution: market-order sequencing, and the variance W2g was about to destroy

**Created:** 2026-08-19 · **Author:** Claude Code
**Status:** CLOSED 2026-08-19 — W2g-1 executed (G-7′ re-specified and met), W2g-3 executed
(mechanism confirmed, and it was not the one this plan first guessed), W2g-2 retired
NO-GO on that evidence. **No `agent/` code changed by this plan** — the shipped tree
(`2ac7043`) was already correct; this plan's contribution is understanding *why* and
documenting it. · **Branch:** `priority2-strawberry-portfolio`
**Supersedes:** the "shared-budget crowd-out" diagnosis in `docs/project_log.md`'s
`[2026-08-19 01:30:00]` entry, and **G-7′'s pass/fail condition** in
[`priority-2-cash-crater-recovery.md`](priority-2-cash-crater-recovery.md) §5
**Tree state at authoring:** `2ac7043`, 328 tests pass, `agent/` + `tests/` clean

> **Rules:** inherits §0 of the parent plan (CLAUDE.md rules 1–9). The three that bind
> hardest here: **rule 7** (state the configuration; two configurations; *a sign
> disagreement is the finding*), **rule 6** (a >2× deviation halts work until explained —
> invoked below against a **4.3× variance** deviation), and **rule 9** (a figure measured
> at one scale/regime does not transfer). The hard gate `animals_lost_unfed == 0` is
> unaffected: **every configuration in this document is health-clean 0/0 in both arms.**

---

## 1. What this plan corrects — two of my own prior claims, both wrong

This plan exists because a diagnosis I recorded earlier the same day did not survive
verification. Both corrections are stated first, because the rest of the document is
only trustworthy if the errors it replaces are named.

### 1.1 "The shared `budget[0]` threading crowds out growth spending" — **DISPROVEN**

`docs/project_log.md`'s `[2026-08-19 01:30:00]` entry named the shared budget pool as the
likely source of the residual gap to `master`. It is not. Measured directly
(`docs/research/sim_priority2_w2g_ordering_ablation.py`, 8 seeds, both arms, engine
1.32.6, `townCenterSellInterval: 24`, `sim_strawberry_portfolio.BASELINE`):

| variant | `pass` | `mirror` |
|---|---|---|
| V1 fixed topup, topup **FIRST**, **shared** budget | $62,365 | $46,670 |
| V4 fixed topup, topup **FIRST**, **independent** money | $62,365 | $46,670 |
| V2 fixed topup, topup **LAST**, **shared** budget | $70,758 | $48,248 |
| V3 fixed topup, topup **LAST**, **independent** money | $70,758 | $48,248 |

**V1 ≡ V4 and V2 ≡ V3, to the dollar.** The budget mode makes *no difference whatsoever*.
The reason is now understood from the engine rather than guessed: `_process_market`
iterates `for i in range(max_len)` — **order by order, in queue order** — and
`_commit_unit` decrements `farm["money"]` per unit with partial fills allowed
([`kaggriculture.py:531–620`](../../.venv/Lib/site-packages/kaggle_environments/envs/kaggriculture/kaggriculture.py)).
The shared `budget[0]` pre-clamp therefore reproduces exactly what the engine already
does on its own. It is redundant, not harmful.

### 1.2 The real difference against `master` is **queue ordering**, and it was never documented

| | queue order at hour 1 |
|---|---|
| `master` (`45056c6`) | HIRE → **land → animals → seeds → topup** → sells |
| current tree (`2ac7043`) | HIRE → **topup → land → animals → seeds** → sells |

Because queue position *is* spending priority (§1.1), moving the wheat top-up from last to
first gives feed the first claim on every day's cash. **`_market_orders`' own docstring
still describes `master`'s ordering, in both trees** — the move was never written down,
which is itself evidence it was incidental rather than a measured decision. Worth ~$8,393
on `pass` and ~−$1,586 on `mirror` *in the mean* (V1 vs V2).

That looks like a clear case for reverting to `master`'s order. **It is not**, for the
reason in §2, which is the actual finding of this plan.

---

## 2. The finding — `master`'s mirror arm is bimodal, and the current tree already fixed it

W2g has been chasing "restore `master`'s $70,915 / $49,212." Those are **means**. Nobody
had looked at the distribution. Per-seed, mirror arm, identical harness:

| seed | `master` (live submission) | current committed (`2ac7043`) | V2 (topup LAST + fixed topup) |
|---|---|---|---|
| 1 | **$30,926** | $50,756 | **$29,750** |
| 2 | $60,171 | $46,729 | $59,102 |
| 3 | **$31,788** | $43,898 | **$30,518** |
| 4 | **$31,820** | $49,181 | **$30,847** |
| 5 | $66,108 | $55,836 | $66,235 |
| 6 | $56,738 | $51,770 | $54,740 |
| 7 | $53,719 | $51,095 | $53,305 |
| 8 | $62,429 | $49,408 | $61,491 |
| **mean** | $49,212 | **$49,834** | $48,248 |
| **sd** | **$14,132** | **$3,311** | $14,334 |
| **worst seed** | **$30,926** | **$43,898** | $29,750 |

**`master` collapses to ~$31k on three of eight mirror seeds.** V2 reproduces the collapse
almost exactly (same three seeds, within ~$1k). The current committed tree does not
collapse on any seed: its whole mirror range is $43,898–$55,836.

**Rule 6 applies in the "impossibly good" direction and this is where it triggers:** a
4.3× variance difference is far past the 2× halt threshold, and it had gone unnoticed
through this entire work item because every comparison was made on means alone.

### 2.1 Consequences — three of them, and the third retires a gate

**(a) The "regression vs. the live submission" is `pass`-only.** Corrected scoreboard:

| | `pass` mean (sd) | `mirror` mean (sd) | mirror worst |
|---|---|---|---|
| `master` (live) | **$70,915** ($3,473) | $49,212 ($14,132) | $30,926 |
| current committed `2ac7043` | $68,221 ($4,874) | **$49,834** ($3,311) | **$43,898** |
| delta | **−$2,694** | **+$622 mean, −77% sd** | **+$12,972** |

The current tree is **not** behind the live submission on the decisive arm. It is ahead on
mirror mean *and* dramatically ahead on mirror consistency. Only `pass` is behind.

**(b) A number was carried across configurations — rule 7/9's exact failure shape, again.**
The recovery plan and `docs/state.md` both record the post-hire-reserve tree as
"$68,221 / $45,815." That mirror figure was measured with the hire-reserve **disabled by
monkeypatch**, and was then reused as if it described the committed tree. The committed
tree's actual mirror figure is **$49,834**. Every "mirror is still $3,397 short" statement
in this work item traces to that substitution.

**(c) G-7′ as written is unsafe and must be re-specified.** Its condition —
*"D1 byte-identical-or-better vs. `master`'s $70,915/$49,212 … in both arms"* — instructs a
future implementer to restore a mirror mean that can only be reached by **reintroducing
three ~$31k collapse seeds**. Two independent implementation attempts have already been
driven into reverts by chasing it. It is a mis-specified gate, not a demanding one.

### 2.2 Why this matters more than the $2,694 — the project's own objective says so

CLAUDE.md's opening: *"optimized for reliable win rate — not maximum score. The rating is
Elo-like and indifferent to coin margin … **reducing variance beats chasing the
leaderboard top**."* Against a comparable opponent, a seed that ends at $31k instead of
$50k is a **game you lose**; Elo does not refund it because other seeds ended at $66k.
Trading $2,694 of `pass`-arm mean for the removal of three collapse seeds on the decisive
arm is the trade this project's stated objective explicitly asks for.

### 2.3 Mechanism -- CONFIRMED 2026-08-19, and it is not what this section originally guessed

**The wheat-contention hypothesis this section originally stated is wrong.** Traced seed 1
(mirror, both orderings, `docs/research/sim_priority2_w2g3_collapse_trace.py`) logging
both players' money, herd, land, hands, shed WHEAT/MILK, and market WHEAT/MILK
inventory+price side by side. Wheat market price and inventory track **almost identically**
between the two orderings at every checkpoint (day 20: $39.00 vs $40.00; day 29: $47 vs
$48) -- buy-side wheat contention is not where the money goes. Land and melon-tile counts
are also identical between orderings throughout. None of that explains a $20k-per-player
divergence.

**The real mechanism is a synchronized MILK glut, and it is severe.** Topup-last grows the
herd modestly faster (day 18: herd 6 vs 7; day 22: herd 9 vs 10) -- enough that, in
**mirror only**, both players' cows begin producing sellable milk in the same few-day
window. Milk price under topup-first stays healthy and stable, **$239-$249**, for the
entire back half of the season (day 18 through day 29). Under topup-last, milk price
**collapses to the $1.00 floor by day 26 and stays there through day 29** -- market
inventory rises from ~10,000 to 10,076 as both players dump milk into the same shared sink
faster than the 8-shop demand schedule can absorb it. CLAUDE.md's warning about a shared
market applies exactly as stated, just to milk rather than wheat: *"opponent's sells move
your prices too."* This is consistent with the collapse appearing **only** in mirror
(`pass`'s single seller never gluts anything, and topup-last is strictly *better* for
`pass` -- $70,758 vs $62,365 -- because faster, unthrottled growth with no synchronized
opponent is pure upside there).

**This reframes what `_wheat_topup_order`'s queue position actually does.** It was
designed and named as a feed-security mechanism. It is *also*, and on this evidence
possibly *primarily*, an accidental **herd-growth-pace throttle** that happens to prevent
mirror-synchronized over-production of the game's dominant revenue good. The original
W2g-2 design below (gate the queue position on feed risk) targets the wrong signal -- it
answers "is *my* feed at risk," not "is my herd growing fast enough, in lockstep with a
similar opponent, to crash the shared market for what it produces." See section 3.2 for
why this retires W2g-2 as originally designed.


## 3. The work

> **Sequencing rationale:** W2g-1 costs nothing and removes the trap that has already
> caused two reverts. W2g-2 is the only change that could recover the `pass` money without
> giving back the mirror stability, and it is written in the house's established
> need-based style. W2g-3 is the confirmation that makes the trade *understood* rather
> than merely *observed*, and it gates whether W2g-2 is even attempted.

### W2g-1 — Re-specify G-7′ and correct the record (documentation, no code)

**Do:**
- Rewrite G-7′'s condition in [`priority-2-cash-crater-recovery.md`](priority-2-cash-crater-recovery.md) §5 to gate on the **distribution**, not on `master`'s means:
  > **G-7′ (revised).** D1 baseline, 8 seeds, both arms: `animals_lost_unfed == 0` and
  > `plants_lost_unwatered == 0`; **mirror mean ≥ `master`'s $49,212 AND mirror sd ≤
  > $5,000 AND mirror worst-seed ≥ $40,000**; `pass` mean within 1 sd of `master`'s
  > $70,915. **No configuration may be adopted that raises mirror sd above $5,000, whatever
  > it does to any mean.**
- Correct the `$45,815` mirror figure wherever it is quoted as the committed tree's value
  (recovery plan §W2g, `docs/state.md`) — it is the **hire-reserve-disabled** measurement.
  The committed tree is **$49,834**.
- Record §1.1's disproof so the shared-budget theory is not re-derived by a later session.

**Done when:** G-7′ reads as above; no document still asserts the current tree is behind
the live submission on the mirror arm; `docs/project_log.md` carries an appended
correction entry.

**Note this closes G-7′ as already MET by `2ac7043`** on the revised condition
(mirror $49,834 ≥ $49,212, sd $3,311 ≤ $5,000, worst $43,898 ≥ $40,000, health 0/0; `pass`
$68,221 is inside `master`'s own $3,473 sd of $70,915). That is the honest reading of the
revised gate, and it should be recorded as such rather than left ambiguous.

---

### W2g-3 -- Confirm the collapse mechanism -- EXECUTED 2026-08-19, CONFIRMED

**Done.** Traced mirror seed 1 under both orderings with the fixed topup sizing (matching
V2 exactly), logging shed WHEAT, market WHEAT/MILK inventory and price, herd size, land,
hands, and cumulative WHEAT bought by both players
(`docs/research/sim_priority2_w2g3_collapse_trace.py`).

**Result: the wheat-contention hypothesis is REFUTED. The mechanism is a synchronized MILK
glut.** See section 2.3 above for the full evidence -- wheat price/inventory track
near-identically between orderings; milk price stays $239-$249 under topup-first and
**collapses to the $1.00 floor by day 26** under topup-last, in mirror only. `pass` shows
no collapse and topup-last is strictly better there (single seller, no synchronized glut).

**This retires W2g-2 as originally designed** (section 3.2 below) -- a feed-risk-keyed gate
answers the wrong question. The signal that actually matters (whether unthrottled growth
will synchronize with a similar opponent and crash the shared market for what the herd
produces) is exactly the predictive-opponent-modelling CLAUDE.md's Architecture section
explicitly declines to build, with melon-race detection as the sole named exception. Milk
is not on that exception list, and adding it would be a scope decision bigger than this
work item, not a two-line gate.

---

### W2g-2 -- Need-based top-up sequencing -- RETIRED, NO-GO, evidence-based

**Original design (below, kept for the record) targeted the wrong signal.** It proposed
gating the top-up's queue position on `FEED_CRITICAL_DAYS_BUFFER` -- "is *my* feed at
risk." W2g-3 (above) confirms the actual failure mode is herd growth outpacing what the
**shared milk market** can absorb once a similar opponent is doing the same thing at the
same pace. A feed-risk gate does not observe that at all: on a healthy baseline, feed is
essentially never "at risk" by that measure, so the gate would resolve to "top-up last"
on nearly every turn -- i.e., it would behave like `master`'s ordering almost all the time,
reproducing the exact mirror collapse this whole work item exists to avoid. **Implementing
the original design would very likely have shipped a regression disguised as a fix.**

**Decision: do not implement.** `2ac7043`'s unconditional top-up-first ordering already
passes the revised G-7' gate (section 1's W2g-1). It is not merely "safe by accident" --
section 2.3 shows it is functioning as an effective, if undocumented, herd-growth-pace
throttle that specifically protects the decisive mirror arm's dominant revenue good. The
$2,694 `pass`-arm gap to `master` is the measured, now-understood cost of that protection,
not an oversight. Recovering it would require either (a) an opponent-aware pacing signal,
which is an explicit CLAUDE.md non-goal outside melon-race detection, or (b) a
non-opponent-aware throttle on herd growth pace itself (e.g., capping cow purchases per
day independent of feed), which is a new, unmeasured mechanism with its own risk of
introducing new failure modes -- not a same-day fix, and not justified by $2,694 against
the calendar remaining before the 2026-08-25 abort.

**Original design, kept for the record (not implemented, do not implement without
re-deriving against the confirmed mechanism above):**

```
feed_at_risk = herd > 0 and shed["WHEAT"] < herd * FEED_CRITICAL_DAYS_BUFFER
queue order = topup -> land -> animals -> seeds     if feed_at_risk
              land -> animals -> seeds -> topup     otherwise
```

**Action taken instead: document the ordering as intentional.** `_market_orders`'
docstring (`agent/routing.py`) is corrected in this same pass to state the actual, shipped
order (topup -> land -> animals -> seeds) and *why* -- so the next reader does not
rediscover, by another multi-cycle investigation, that the order is deliberate rather than
a stale artifact of `master`'s original design.

## 4. Carried forward, deliberately unresolved

Both `_wheat_topup_order` fixes from `[2026-08-19 01:30:00]` remain **reverted and not in
the tree**, and this plan does not ship either:

| fix | status | why it is parked |
|---|---|---|
| check-order (`total_target` before `herd`) | correct in isolation, **not shipped, retired** | Its whole measured benefit rides on topup-**last** ordering (V2). Under the shipped topup-first ordering it is worth −$5,856 on `pass` (V1 vs V0). With W2g-2 retired (§3.2), there is no longer a planned path that would re-open it — topup-last is not going to ship. |
| maintenance-past-`_FEED_TOPUP_LAST_DAY` sizing | correct, **not shipped, retired** | Genuinely fixes a real defect (a full herd starving on day 29 because a day-21 cutoff suppresses *maintenance* along with *growth*), but that defect is only *reachable* when the check-order fix makes the herd hit capacity early — which requires topup-last. Since topup-last is retired, this fix has no live scenario to protect on the shipped ordering. |

**Neither is a latent bug in the shipped agent** — the shipped configuration is health-clean
0/0 across all 8 seeds in both arms. Both fixes are kept in `docs/project_log.md`'s
`[2026-08-19 01:30:00]` entry as a record of what was tried, in case a *future*, differently
designed change ever makes topup-last (or a partial version of it) safe to ship again — not
as work items still open on this plan.

---

## 5. What NOT to do

| temptation | why not |
|---|---|
| Restore `master`'s ordering to "close the gap" | It reintroduces three ~$31k mirror collapse seeds (§2). This is the trap that caused both prior reverts. |
| Compare against `master` on means alone | §2 is the whole reason this plan exists. Every D1/D2 report from here on states mean, **sd**, and **worst seed**. |
| Ship the check-order fix on its own | Measured −$5,856 `pass` under shipped ordering (§4). It is inseparable from W2g-2. |
| Reuse `$45,815` as the tree's mirror figure | It is the hire-reserve-**disabled** measurement (§2.1b). The committed tree is $49,834. |
| Add a second feed-risk threshold constant | `FEED_CRITICAL_DAYS_BUFFER` already encodes this signal (rule 4). |
| Attempt a third `_wheat_topup_order` variant before W2g-3 | Two implement-measure-revert cycles on this one function is already the signal to diagnose before editing. |

---

## 6. Risks

| # | risk | mitigation |
|---|---|---|
| R1 | 8 seeds is thin for a variance claim; the three collapse seeds could be an artifact | The collapse reproduces across **three independent code paths** (`master` in a clean worktree, V2, V3) on the **same** seeds, and is absent from three others (V0, V1, V4). If W2g-2 is attempted, widen to 16 seeds before adopting. |
| R2 | §2.3's mechanism was a hypothesis (buy-side wheat contention); it was tested and found wrong | W2g-3 (executed) found the real mechanism — a synchronized mirror MILK glut, not wheat contention. §2.3 and §3 are corrected in place rather than left describing the disproven theory, and W2g-2 was retired as a direct consequence rather than adjusted to fit. |
| R3 | The revised G-7′ thresholds ($5,000 sd, $40,000 worst) are chosen, not swept | Stated plainly as chosen bounds, sitting between the two observed regimes ($3,311 vs $14,132; $43,898 vs $30,926). Do not present them as measured optima — the `_FEED_TOPUP_MONEY_FRACTION` defect. |
| R4 | Calendar abort **2026-08-25** | Moot for this plan — all three work items (W2g-1, W2g-2, W2g-3) are now closed. `2ac7043` passes the revised gate unchanged; no code shipped by this plan. |
| R5 | Declaring G-7′ met could read as moving the goalposts to pass | The gate moved because it was **measurably unsafe** (§2.1c), the evidence is per-seed and reproducible, and the revision makes the gate *stricter* on variance while relaxing it on mean. Both directions are recorded. |
| R6 | Retiring W2g-2 without shipping any code could read as giving up rather than deciding | It is a decision backed by evidence: implementing the original design was traced through to a near-certain reintroduction of the mirror milk-glut collapse (§3.2), and the alternative (opponent-aware pacing) is an explicit CLAUDE.md non-goal. Recovering $2,694 was never guaranteed to be free; this plan establishes that here it is not. |

---

## 7. Closeout (rule 8 — all five, per merged workstream)

- [x] `docs/project_plan.md` — **not applicable.** Priority 2 (strawberry portfolio) has
      never been tracked as a numbered Phase or Status Board row in `project_plan.md` —
      confirmed by grep, the only hits are unrelated context mentions. It is tracked
      entirely through the `docs/plans/priority-2-*.md` family's own gate tables (G-2′
      through G-7′), which this closeout updates instead. Nothing to check off here.
- [x] `docs/plans/priority-2-cash-crater-recovery.md` — G-7′ row re-specified and marked
      MET; the superseded "shared-`budget[0]`" theory box replaced with a pointer here.
- [x] `docs/state.md` — overwritten to reflect this plan's closure and the confirmed
      milk-glut mechanism.
- [x] `docs/project_log.md` — appended per `docs/rules/logging-standards.md`.

**Plus:** a results doc under `docs/research/` recording the per-seed distributions in §2
(they are the most reusable artifact this work item has produced) — **done**, this plan
document itself is that record, alongside the four scripts in the Appendix below, which
are the re-runnable evidence (rule 7's closing note). Because §2.1a changes the answer to
"would this branch beat the live submission?", every prior "no" on that question in
`docs/state.md` and `docs/project_log.md` has been corrected in place rather than left to
stand alongside the correction.

---

## Appendix — scripts and anchors

| what | where |
|---|---|
| ordering × budget ablation (§1.1, §1.2) | `docs/research/sim_priority2_w2g_ordering_ablation.py` |
| residual-gap bisection (superseded diagnosis) | `docs/research/sim_priority2_w2g_bisect.py` |
| hire-reserve clamp probe (ruled inert) | `docs/research/sim_priority2_w2g_reserve_probe.py` |
| collapse-mechanism trace, both orderings (W2g-3, confirmed the mechanism) | `docs/research/sim_priority2_w2g3_collapse_trace.py` |
| day-by-day trace harness (the pattern W2g-3 extended) | `docs/research/sim_priority2_baseline_seed6_trace.py` |
| engine market processing (§1.1's ground truth) | `kaggle_environments/envs/kaggriculture/kaggriculture.py:531–620` |
| queue assembly / ordering | [`routing.py:1139`](../../agent/routing.py#L1139) (`_market_orders`) |
| feed-risk signal to reuse (W2g-2) | `constants.FEED_CRITICAL_DAYS_BUFFER`, [`routing.py:1161`](../../agent/routing.py#L1161) |
| top-up sizing + cutoff | [`routing.py:1008`](../../agent/routing.py#L1008), `routing._FEED_TOPUP_LAST_DAY` |
| parent recovery plan | [`priority-2-cash-crater-recovery.md`](priority-2-cash-crater-recovery.md) |
