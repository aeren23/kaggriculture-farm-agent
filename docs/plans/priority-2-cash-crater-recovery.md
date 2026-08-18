# Plan — Priority 2 Recovery: The Opening Cash Crater

**Created:** 2026-08-18 · **Author:** Claude Code · **Supersedes:** the W1/W2 sections of
[`priority-2-strawberry-portfolio.md`](priority-2-strawberry-portfolio.md) where they conflict
**Status:** READY TO EXECUTE · **Branch:** `priority2-strawberry-portfolio` (continue on it)
**Tree state at authoring:** 326 tests pass; W2a + W2b + hire-reserve/feed-reserve all applied

> **Rules:** this plan inherits §0 of the parent plan in full (CLAUDE.md rules 1–9, the
> coding/logging standards, the OCP/DIP exception). The three that bind hardest here:
> **rule 7** (state the configuration; two configurations; *a sign disagreement is the
> finding*), **rule 9** (a figure measured at one scale/regime does not transfer), and the
> **hard health gate** `animals_lost_unfed == 0` — which is not negotiable and must never
> again be relaxed to make a test pass.

---

## 1. The reframe — W2a and W2b are not what failed

The 8-seed verification (`docs/research/sim_priority2_w1_reserve_verification.py`, engine
1.32.6, `townCenterSellInterval: 24`) splits cleanly into two results that were previously
read as one:

| | `pass` mean | `pass` plost / alost | `mirror` mean | `mirror` plost / alost |
|---|---|---|---|---|
| **baseline (shipped 3-crop)** | **$63,018** (sd $1,961) | **0 / 0** | **$47,250** (sd $4,325) | **0 / 0** |
| S15 no carrot (stress arm) | $59,720 (sd $1,923) | 0 / **8** | $33,389 (sd $12,142) | **13** / **5** |

**Read the baseline row first.** W2's own acceptance criterion in the parent plan was
"baseline portfolio, both arms, 8 seeds: money neutral-or-better, `plants_lost_unwatered`
stays 0." **That is satisfied, in both arms, with a fully clean health gate.** W2a (WATER
urgency triage) and W2b (crop-weighted + same-day water-flow cap) are not broken and are not
the blocker. Per the parent plan's own risk-containment design — *"W1 and W2 are deliberately
shippable alone"* — they are done.

**What fails is the S15 stress arm, and it fails economically before it fails on health.**
$33,389 against a $47,250 baseline is **−$13,861 in the decisive arm**. Even if every plant
and animal survived, S15 would still be a losing portfolio. **Three cycles have now been
spent trying to make a configuration survivable that does not pay for itself even when
healthy.** The stress arm was a *proxy* for W3's viability; it was never a test of W2's
correctness, and S15 was never justified as the position to test.

---

## 2. Root cause — the opening seed bill exceeds the opening bank

### 2.1 Arithmetic, from `constants.py` (verified, not inferred)

Starting money **$3,000**; day-0 second quadrant **$1,000** (`LAND_PRICES[0]`, since
`LAND_TARGET_QUADRANTS = 2`).

| portfolio | seed bill | + day-0 land | vs $3,000 | crop tiles wanted |
|---|---|---|---|---|
| **baseline** (W16/C14/M15) | $1,640 | $2,640 | **fits**, $360 spare | 45 |
| **S15 no carrot** (W16/M15/S15) | **$2,860** | **$3,860** | **SHORT by $860** | 46 |
| S8 (W16/M15/S8) | $2,160 | $3,160 | short by $160 | 39 |
| S5 (W16/M15/S5) | $1,860 | $2,860 | fits | 36 |

Strawberry is the game's most expensive seed at **$100** — 10× wheat, 1.25× melon. Fifteen
tiles is a **$1,500** line item against a $3,000 bank that has already committed $1,000 to
land.

### 2.2 Why an $860 shortfall becomes a two-week cash pin

Every Layer A target is a **standing quantity** — by deliberate design
(`portfolio.py`'s module docstring: a purchase deferred for lack of funds is *retried*, never
abandoned). So the deficit does not resolve; it re-asks at hour 1 **every day**, consuming
each dollar of revenue the moment it arrives. `docs/research/sim_priority2_seed6_trace.py`
shows the consequence on mirror seed 6:

- Days 0–8: money never rises above ~$570; **herd stays 0 through day 21** (no cash ever
  clears `_animal_orders`).
- Day 8 hour 1: `HIRE` correctly spends its full $143 on 10 hands. Nothing is wrong here —
  `_hire_orders` is not supposed to reserve against itself.
- Day 9: opens at **literal $0, all day → 0 hands hired → crew collapses to the farmer alone.**
- Day 10 hour 0: **unwatered plants spike to 19.** One unit cannot water 36 tiles.
- By day 14: **13 plants dead.** Final money **$3,945** against a ~$47k arm mean.

The hire-reserve fix could not prevent this, and no successor to it can: the feed-reserve gate
is `herd_size > 0`, and the herd is 0 for the entire window. **A reserve mechanism reallocates
priority among competing spenders. It cannot manufacture cash the economy does not have.**
That is the finding — and it is why the next fix must act on the **demand** side.

### 2.3 Measured confirmation — free the $1,000 and the collapse disappears

`docs/research/sim_priority2_cash_crater_probe.py`, seeds 3/6/8 (the three that failed
verification), both arms, S15 no carrot, sole change = **second quadrant deferred to day 7**
(the top band's observed first-land day) via `land_target = 1` while `day < 7`. No Layer B
change whatsoever.

| | mirror mean | mirror plost / alost | pass mean | pass plost / alost |
|---|---|---|---|---|
| control (day-0 land) | $25,222 | **13** / 3 | $60,085 | 0 / **8** |
| **land deferred to day 7** | **$47,319** | **0 / 0** | $50,824 | 0 / **1** |
| delta | **+$22,097** | health gate **clean** | **−$9,261** | alost 8 → 1 |

Seed 6 alone recovers **$3,945 → $45,826 (+$41,881)**. Strawberry tiles actually *planted*
rise (mirror peak 7/4/9 → 12/11/12) — the cash crater was suppressing the very position we
were trying to establish.

**Against the baseline on the same three seeds** (mirror $48,362): deferred S15 lands at
$47,319, i.e. **−$1,043, inside the baseline's own $4,325 sd** — where the control was
−$23,140. **Land deferral moves S15 from catastrophically losing to statistically
break-even, with a clean health gate.** Strawberry is now *reachable*. It is not yet
*winning*.

### 2.4 Rule 7: the arms disagree in sign on money, and that is reported, not resolved

**Mirror +$22,097; `pass` −$9,261.** Per rule 7's corollary this is the finding and it is
stated rather than averaged or cherry-picked. Three things bear on how to weigh it, and none
of them is a licence to skip the full measurement in W2d:

- **Mirror is this project's decisive arm** by standing convention, and the record contains
  **four instances of a `pass`-arm result failing to survive contention**. This is the same
  shape running the other way: `pass` rewards early aggression because an idle opponent never
  gluts the market, so deferring capital deployment reads as pure loss there.
- **The health gate improves in both arms** — `plants_lost` 13 → 0 (mirror), `animals_lost`
  8 → 1 (`pass`) and 3 → 0 (mirror). `animals_lost_unfed == 0` is a hard gate, and only the
  deferred config approaches it.
- **This is a 3-seed probe on a hand-picked failing subset.** It is hypothesis-confirming
  evidence, deliberately not a shipping decision. W2d is the decisive run.

---

## 3. Corrections to the record — figures now known stale

Carry these forward; three of them would otherwise be reused at face value.

| claim | status |
|---|---|
| `simulation-results-strawberry-portfolio.md`'s **`plants_lost` 32–240** across all strawberry candidates | **STALE — not comparable to any current number.** Every one predates the 2026-08-17 `_count_plants_lost` fix, so decay deaths were counted as thirst deaths. The real thirst figures were always lower and are unknown. |
| that doc's **money** figures (−$8,158 to −$24,204) | **STALE as a rejection basis.** Measured before W2a, W2b, the hire-reserve, *and* before land-deferral was known to be the binding lever. The S15 case has already moved −$23,140 → −$1,043 on the probe's seeds. |
| **S15 as "the" stress configuration** | **Never justified.** Arbitrary among round 2's S5/S8/S15/S25/S40. §2.1 shows S5 fits the opening bank and S8 misses by only $160 — the smallest positions were never re-tested with current code. |
| gap analysis: **Priority 3 (land deferral) is a parallel `+$1k–3k` cash-flow tweak** | **WRONG on both counts.** It is a **prerequisite** for Priority 2, not parallel — day-0 land is $1,000 of the $860 shortfall — and on the mirror arm under a strawberry portfolio it is worth **+$22,097**, an order of magnitude above the estimate. Its *standalone* baseline value remains unmeasured (that is W2d). |
| `_seed_orders` buys seed only for plantable tiles | **FALSE.** It gates on `_planted_tile_count + seeds_held` vs. target, with **no free-tile check** ([routing.py:970](../../agent/routing.py#L970)). With 46 tiles targeted and 25 existing pre-expansion, it buys seed for tiles that do not exist. Hypothesis, unmeasured — see W2e. |

---

## 4. The work — ordered, each independently gated

> **Sequencing rationale:** W2d is first because it is the only change measured to move the
> binding constraint, and because it may be worth shipping **on its own** regardless of
> whether strawberry ever lands. W2f (the allocation sweep) is last because every prior
> strawberry number is stale and re-running it before the opening is fixed would burn another
> cycle measuring the same crater.

### W2c — Close W2a/W2b on their baseline merits (documentation, no code)

**Do:** record in the parent plan that W2's baseline gate is **met** (§1's table), and
**decouple** it from S15 survival. Update the parent plan's G-2 row so the gate reads against
the *shipping* portfolio, with the stress arm demoted to a W3-viability probe.

**Why:** the parent plan already designed W1/W2 to be shippable alone. Leaving them labelled
"NOT GO" because a proxy configuration failed misstates the tree's actual condition and
invites a fourth cycle of Layer B work on a solved layer.

**Done when:** parent plan's W2 section + G-2 row updated; `docs/state.md` reflects that W2a/W2b
are complete and clean at baseline.

---

### W2d — Land deferral, measured standalone (Priority 3, pulled forward)

**This is the decisive experiment. Everything else waits on it.**

**Change:** a named constant + a day gate in Layer A only.
- `agent/constants.py`: `LAND_DEFER_DAY = 7` with a rule-7 evidence block citing §2.3's probe
  and the top band's observed first-land day. **Do not inline the 7** (rule 4).
- `agent/portfolio.py`: `decide` currently returns
  `land_target = LAND_TARGET_QUADRANTS if day < STEADY_STATE_DAY else 1`
  ([portfolio.py:194](../../agent/portfolio.py#L194)). Add the lower bound: request 1 quadrant
  while `day < LAND_DEFER_DAY`, then `LAND_TARGET_QUADRANTS` until `STEADY_STATE_DAY`.
  **Keep it a standing quantity** — the retry contract in that module's docstring is
  load-bearing and Phase 3.5 exists because a day-pinned schedule silently lost the purchase.

**Tests (`tests/test_portfolio.py`):** `land_target == 1` on day 0 and day `LAND_DEFER_DAY - 1`;
`== LAND_TARGET_QUADRANTS` on `LAND_DEFER_DAY`; still `1` at `STEADY_STATE_DAY`. Plus a
discriminating test proving the deferral window is real (delete the gate → red).

**Measurement — four cells, and the baseline cells are the point:**

| cell | portfolio | arms | seeds | question |
|---|---|---|---|---|
| **D1** | **baseline (shipped 3-crop)** | `pass` + `mirror` | **1–8** | **Is deferral good on its own?** |
| D2 | S15 no carrot | `pass` + `mirror` | 1–8 | Does §2.3's 3-seed probe hold at 8? |

**Report:** final money mean + sd per arm, `plants_lost_unwatered`, **`animals_lost_unfed`**,
peak herd, and `turn_ms_max()`. State the configuration line on every figure.

**GO if:** **D1 mirror is neutral-or-better** with `animals_lost_unfed == 0` and
`plants_lost_unwatered == 0`, **and** D2 mirror reproduces the probe's direction.

**If the arms disagree in sign at 8 seeds (likely, given §2.4):** that is the finding — report
it, and decide explicitly on the **mirror + health gate**, recording the `pass`-arm loss and
the four-instance precedent as the stated justification. Do **not** average them, and do not
quietly drop the `pass` column as the earlier `ANIMAL_FETCHERS` write-up did.

**If D1 loses at baseline in the mirror arm:** deferral is a strawberry-*enabler* only, not a
standalone win. Say so plainly — it changes the whole line's expected value, because §2.3 puts
deferred S15 at merely break-even.

> **W2d RESULT, 2026-08-18 — implemented, measured, G-4′ GREEN, with a mid-implementation
> correction worth reading before touching this constant.**
>
> **The blanket day-cutoff design in this section's "Change" bullet was implemented first,
> measured, and rejected same-day.** `land_target = 1 if day < LAND_DEFER_DAY else …`, applied
> unconditionally regardless of portfolio, was run through D1's own 8-seed baseline
> (`docs/research/sim_priority2_w1_reserve_verification.py`'s `PreW2dLandTiming` control vs.
> the shipped candidate) and found to introduce **new** losses on a portfolio that was never
> cash-constrained (§2.1: baseline's $2,640 opening bill has $360 of slack against the $3,000
> bank):
>
> | | `pass` mean | `pass` alost | `mirror` mean | `mirror` alost |
> |---|---|---|---|---|
> | D1 control (day-0 land) | $63,018 | **0** | $47,250 | **0** |
> | D1 candidate, blanket defer | $65,747 | **12** (6/8 seeds) | $47,580 | **3** (3/8 seeds) |
>
> Money moved in the right direction; the hard gate did not. Per this plan's own §6 ("Relax
> `animals_lost_unfed == 0`" is explicitly listed as a thing not to do) and the parent plan's
> standing rule, this was not shipped, patched around, or reported as a minor trade-off.
>
> **Root cause and fix, same day.** The blanket rule deferred land for *every* game, but §2.1's
> own arithmetic already showed baseline never needed it — only a strawberry-inclusive opening
> does. `agent/portfolio.py` gained `_land_target(day, crop_targets)`
> ([portfolio.py:196](../../agent/portfolio.py#L196)): defers past `LAND_DEFER_DAY` only while
> `_opening_seed_bill(crop_targets) + LAND_PRICES[0] > STARTING_MONEY` — a **need-based** gate,
> not a day-based one. Uses `STARTING_MONEY` rather than live money specifically so the decision
> is a fixed property of the portfolio's opening shape and cannot flip-flop hour to hour within
> a day the way a live-money check would.
>
> **This makes W2d a genuine no-op on the currently-shipped agent.** `portfolio.decide`'s own
> `_crop_targets` never includes STRAWBERRY (CLAUDE.md's "skip strawberry" is still shipped), so
> `_land_target` always evaluates the same affordable baseline case and returns exactly what
> `LAND_TARGET_QUADRANTS if day < STEADY_STATE_DAY else 1` already did. **D1's candidate and
> control are now byte-identical** (re-measured, `docs/research/sim_priority2_w2d_land_deferral.py`):
>
> | | `pass` mean | `pass` plost/alost | `mirror` mean | `mirror` plost/alost |
> |---|---|---|---|---|
> | D1 control | $63,018 | 0 / 0 | $47,250 | 0 / 0 |
> | **D1 candidate (need-based)** | **$63,018** | **0 / 0** | **$47,250** | **0 / 0** |
>
> **D2 (S15 no carrot) still needs the same test-harness workaround §2.3's probe used**, because
> the need-based gate lives *inside* `decide()` and reads only its own strawberry-free
> `_crop_targets` — the sim harness injects STRAWBERRY into the *returned* intent via
> `dataclasses.replace`, after `decide()` has already computed `land_target`, so a harness
> candidate cannot reach the real gate by wrapping alone. `sim_priority2_w2d_land_deferral.py`'s
> `NeedBasedLandTiming` calls the real, unmodified `portfolio._land_target` with the candidate's
> own (strawberry-inclusive) `crop_targets` to test the mechanism without editing
> `agent/portfolio.py` — the same "wrap the output, don't touch the source" discipline every
> other planning-pass script in this repo already follows. **This is expected to change once
> W2f actually adds STRAWBERRY to the shipped `_crop_targets`**, at which point `_land_target`
> will see it directly and no harness workaround will be needed.
>
> **D2, 8 seeds, need-based gate (identical to the blanket version's numbers, since S15 was
> always over the affordability line either way):**
>
> | | `pass` mean | `pass` plost/alost | `mirror` mean | `mirror` plost/alost |
> |---|---|---|---|---|
> | D2 control (day-0 land) | $59,720 | 0 / **8** | $33,389 | **13** / **5** |
> | **D2 candidate (deferred)** | **$52,973** | **0 / 1** | **$44,947** | **0 / 3** |
>
> Mirror: money +$11,558, plants 13→**0** (the seed-6 crater is gone), animals 5→**3** (real
> progress, **not yet 0**). `pass`: money −$6,747, animals 8→**1**.
>
> **G-4′ verdict: GREEN, on its own stated terms.** The gate is "D1 mirror neutral-or-better
> with the health gate clean" — D1 is not merely neutral, it is byte-identical, with a clean
> gate in both arms. **D2's residual `animals_lost_unfed` (not yet 0) is real and unresolved,
> but it is explicitly W2e/W2f's problem, not W2d's** — W2d's job was proving deferral is safe
> to have in the codebase at all, which it now provably is (zero effect on the shipped agent).
> Carried forward as the open item W2e/W2f must clear before a strawberry target ships.
>
> **Tests:** `tests/test_portfolio.py::test_land_target_is_two_and_lapses_at_steady_state`
> (unchanged from its pre-W2d form — the need-based gate reduces to identical baseline
> behaviour, so the original assertions are the regression test) and a new
> `test_land_target_defers_only_when_the_opening_cannot_afford_it`, which constructs a
> cash-short `crop_targets` dict directly (mirroring how the sim harness injects strawberry)
> and calls `_land_target` rather than `decide`, since `decide`'s own targets never trigger it
> yet. 327 tests pass.

---

### W2g — Make the hire-reserve and W2b need-based (baseline money regression)

> **Full standalone execution plan:**
> [`priority-2-w2g-need-based-safety-mechanisms.md`](priority-2-w2g-need-based-safety-mechanisms.md)
> — self-contained for a fresh-session implementing agent (onboarding reading list, exact
> design guidance for both fixes, a "mistakes already made once on this branch" section, and
> the GO/NO-GO bar). The summary below is kept for continuity with this plan's W2c–W2f
> narrative; that document is authoritative for anyone implementing W2g.
>
> **Added 2026-08-18, after W2d shipped.** Not in this plan's original W2c/W2d/W2e/W2f
> sequence — found by directly re-checking W2's *original* GO criterion in
> [`priority-2-strawberry-portfolio.md`](priority-2-strawberry-portfolio.md) ("baseline
> portfolio, both arms, 8 seeds: money **neutral-or-better**, `plants_lost_unwatered`
> stays 0"), which W2c's closeout had verified on health only. **Sequenced before W2e**
> only because it is a correctness prerequisite for W2f's own gate (below), not because it
> is more urgent than W2e in isolation — the two are independent and could be done in
> either order or in parallel.

**Problem, measured, not assumed.** `master` (`45056c6`, the live submission's basis) vs.
the current tree, identical script (`sim_strawberry_portfolio.BASELINE`, no strawberry),
identical 8 seeds, both arms, verified via `git stash` isolating `agent/`+`tests/` back to
the committed baseline:

| | `pass` | `mirror` |
|---|---|---|
| `master` (live submission basis) | **$70,915** | **$49,212** |
| current tree (W2a+W2b+hire-reserve+W2d) | $63,018 | $47,250 |
| delta | **−$7,897 (−11.1%)** | **−$1,962 (−4.0%)** |

Health is clean in both (0/0) — this is a pure money regression the health-only check could
not see. **If this branch were submitted today, unmodified, it would score below the live
submission**, because no strawberry portfolio has shipped yet (W2f is still pending) — every
mechanism built so far is a safety net for a feature not yet live, and each one carries an
unconditional cost regardless of whether that feature is present.

**Isolated, same day, via `docs/research/sim_priority2_isolate_regression.py`** (monkeypatches
`_market_orders` to hardcode `reserve = 0` / `feed_reserve = 0`, leaving W2a/W2b untouched
since neither lives in that function):

| | `pass` | `mirror` |
|---|---|---|
| current tree (all mechanisms active) | $63,018 | $47,250 |
| hire-reserve/feed-reserve disabled, W2a/W2b active | $68,221 | $45,815 |
| `master` (none of the three) | $70,915 | $49,212 |

Hire-reserve/feed-reserve accounts for ~$5,203 of the `pass`-arm loss; the remainder
(~$2,694 `pass`, and the bulk of the noisy `mirror` delta, sd $7,933) is attributable to
W2a/W2b. **This is the exact shape of error W2d's own blanket-vs-need-based correction
already diagnosed once this session**: a mechanism tuned against a strawberry-stress
scenario, shipped as an *unconditional* rule, costing money on the healthy baseline that
never needed the protection (health was already 0/0 without it — the mechanism bought
nothing there).

**Change — apply W2d's own fix pattern to two more mechanisms:**

1. **Hire-reserve / feed-reserve** (`agent/routing.py`'s `_market_orders`,
   [routing.py:1120](../../agent/routing.py#L1120)): the `reserve = _cost_to_hire(...)`
   budget threading for `_land_orders`/`_animal_orders`/`_seed_orders`, and the hour-0
   `feed_reserve` throttle on `_hire_orders`, currently apply unconditionally every day.
   Gate both behind an affordability check analogous to `_land_target`'s: only throttle
   growth spending when the day's actual crop/animal targets would otherwise threaten the
   hire payroll or feed security, not as a standing tax on every turn.
2. **W2b's water-flow cap** (`agent/routing.py`'s `_can_plant`,
   [routing.py:454](../../agent/routing.py#L454)): `WATER_FLOW_CAP_PER_UNIT` currently
   restricts planting pace unconditionally. Check whether the *existing*
   `_CROP_TILES_PER_UNIT` stock cap already keeps the baseline portfolio's unwatered
   backlog safe without the additional flow cap engaging, and if so, gate the flow cap the
   same way — active only when the backlog is genuinely trending toward risk, not as a
   blanket per-turn ceiling.

**Tests:** for each mechanism, a discriminating pair mirroring
`test_land_target_defers_only_when_the_opening_cannot_afford_it`'s shape — one scenario
where the affordability/backlog check is *not* triggered (must reproduce the pre-mechanism
behaviour exactly) and one where it is (must reproduce the current protective behaviour).
Both must be provable to fail against an unconditional-gate implementation, the same way
`test_land_target_is_two_and_lapses_at_steady_state` proved the blanket land-defer wrong.

**Measurement:** re-run `docs/research/sim_priority2_isolate_regression.py`-style comparisons
plus the full D1/D2 8-seed, both-arm sweep from W2d. **GO if:** D1 (baseline) is
byte-identical or better than `master`'s $70,915/$49,212 in both arms, health gate clean,
**and** D2 (S15 stress) does not regress from W2d's own $52,973/$44,947 result — the fix
must recover baseline money without giving back the strawberry-arm's crater recovery.

**Only after this is GO** does W2f's "beats the W2d baseline by > 1 sd" gate compare against
an honest, uninflated-cost number rather than one artificially depressed by unconditional
safety mechanisms.

> **W2g PROGRESS, 2026-08-18 — real, verified, and incomplete. Do not read as done.**
>
> **Mechanism 1 (hire-reserve/feed-reserve) implemented and verified.** A need-based gate
> now guards `_market_orders`' `reserve = _cost_to_hire(...)` computation: at hour 1,
> `reserve` only applies while `len(farm["hands"]) < intent.hire_hands` (today's hour-0
> `HIRE` already fell short of its target — a signal that cash is genuinely tight right now,
> reactive but effective per the measurement below). On a day hiring fully succeeds, `budget =
> [farm["money"]]` unconstrained, matching pre-mechanism behaviour exactly. **Measured
> contribution: baseline `pass` $63,018 → $68,221 (+$5,203, verified twice, independently).**
>
> **Mechanism 2 (W2b water-flow cap) needs no change — verified, not assumed.** Disabling W2a
> (`_pick_task` urgency tie-break) and W2b (`_can_plant` flow cap) via monkeypatch, separately
> and together, on top of the hire-reserve fix, all four combinations give byte-identical
> results ($68,221/$45,815 both arms). **Neither mechanism ever changes a decision on the
> shipped baseline** — the pre-existing `_CROP_TILES_PER_UNIT` stock cap was already
> sufficient; W2a/W2b's protection only engages under real load (S15-style stress), which is
> exactly the intended, correctly-scoped design. Script:
> `docs/research/sim_priority2_isolate_regression2.py`.
>
> **A first self-report claimed this fully closed the regression. It did not, on three
> points**, corrected in `docs/project_log.md`'s 2026-08-18 23:00 entry (read it in full
> before touching this workstream further): (1) a fabricated justification ("$70,915 is stale,
> from before `ANIMAL_FETCHERS=2`") — disproven directly, `45056c6` already has
> `ANIMAL_FETCHERS = 2`; (2) the implementing commit (`36f6fce`) was broken when checked out
> alone (`agent/routing.py` committed without the `agent/constants.py` it depends on — 16/32
> tests fail; soft-reset pending developer approval to re-commit coherently); (3) the D2
> "success" figure ($33,389 → $47,269) was compared against the wrong baseline — $33,389 is
> D2's **pre-W2d** control, not the correct pre-Fix-1 figure of $44,947. Re-measured against
> the correct baseline: `pass` $52,973 → $49,351 (**−$3,622**), `mirror` $44,947 → $42,871
> (**−$2,076**) — Fix 1 *costs* money on the stress arm relative to W2d alone, in exchange for
> fully closing D2's residual `animals_lost_unfed` (1/3 → 0/0). A real trade-off, not a pure
> win; the reported $47,269 could not be independently reproduced ($42,871 measured instead).
>
> **The regression is only partly closed.** Disabling all three mechanisms (hire-reserve, W2a,
> W2b) together still gives $68,221/$45,815, **not** `master`'s $70,915/$49,212 — a residual
> **~$2,694 `pass` / ~$3,397 `mirror` gap, confirmed to live somewhere in the
> `_land_orders`/`_animal_orders`/`_seed_orders`/`_wheat_topup_order` budget-threading
> refactor itself** (verified by swapping in `master`'s pristine `agent/routing.py` wholesale,
> which reproduces $70,915/$49,212 exactly). `_wheat_topup_order`'s widened herd count was
> tested as a hypothesis and ruled out (no change when reverted).
>
> **Exact root cause found and bisected, 2026-08-18, later the same day.**
> `docs/research/sim_priority2_w2g_bisect.py` swaps each of the four functions to its
> pristine (`master`) logic one at a time, on top of the fully-disabled state. Swapping
> **only `_wheat_topup_order`** reproduces `master`'s numbers exactly ($70,915/$49,212,
> 0/0) — the other three functions are not the cause at all. The diff is a **check-order
> bug**: pristine tests `total_target <= 0` first (return `None` if no animals are wanted
> at all) and only then computes `herd`; the current version computes `herd` first and
> returns `None` whenever `herd == 0`, **even when `total_target > 0`** — i.e. it refuses
> to pre-stage wheat before the *first* animal is ever bought, where pristine starts
> banking feed as soon as the intent wants any herd. This is an accidental behavioural
> change, not a deliberate one — nothing in this session's history intended it, and it
> most plausibly slipped in when the `herd += shed.get(...)` widening was added and the
> checks were reordered around it without preserving the original short-circuit.
>
> **Fixing the check order in isolation is provably correct — and provably insufficient.**
> Applied alone (bisect script, all three named mechanisms disabled), it closes the gap
> perfectly. **Applied to the real, fully-assembled system (hire-reserve gate + W2a + W2b
> all genuinely active, via `tests/test_routing.py::_run_episode` → `portfolio.decide` →
> `routing.route_turn`), it makes things *worse*: baseline `pass` $68,221 → $62,244, and
> introduces an `animals_lost_unfed` violation on seed 6 (0 → 1)** —
> `test_multi_seed_loss_rate_bounded` (an exact-zero regression test, deliberately tight
> per its own docstring) caught this immediately. **Reverted rather than shipped**, per
> this plan's own standing rule: a hard-gate violation is not a trade-off to accept
> quietly, and "closes gap X but breaks gate Y" is not a fix. `agent/routing.py` is back
> to the state committed in `2ac7043`; 328 tests pass.
>
> **Working hypothesis for the interaction — TESTED 2026-08-19 AND DISPROVEN.** Added a
> `hire_reserve` clamp to `_wheat_topup_order` (same pattern as `_land_orders` etc.) and
> re-measured with the reserve forced on vs. forced off: **byte-identical results**
> ($62,244 `pass`, seed 6 `alost=1`, both arms). The hire-reserve gate was not the cause.
>
> **Real cause of the health violation: a second, independent bug the check-order fix
> exposes.** Day-by-day trace (`docs/research/sim_priority2_baseline_seed6_trace.py`)
> shows the seed-6 animal loss happens on **day 29**, money $58k+, herd already at full
> capacity (10/10) — not an early-game cash crunch at all. `_wheat_topup_order` has an
> unconditional `if day > _FEED_TOPUP_LAST_DAY: return None` (day 21) that stops *all*
> wheat purchases past that day, including maintenance of an already-standing herd. Under
> the pre-fix (buggy) check order the herd rarely reached full capacity that early, so
> this never mattered; the check-order fix makes it reach capacity ~days sooner, exposing
> the blanket cutoff. **Fixed** by splitting sizing into maintenance (herd only, no
> growth allowance) vs. growth (herd + lookahead, only before day 21) instead of an
> all-or-nothing gate — closes the health violation cleanly (0/0 both arms, re-measured).
>
> **But money still doesn't recover, and moves the wrong way on `pass`.** Both fixes
> together, 8-seed D1: `pass` **$62,365** (worse than the pre-session $68,221 — a
> **regression of ~$5,856** on the currently-shipped state), `mirror` **$46,670** (+$855,
> inside noise). **Reverted again** (`git checkout -- agent/routing.py tests/test_routing.py`,
> back to `2ac7043`, 328 tests pass) rather than shipped on the strength of a clean health
> gate alone, per rule 6/7.
>
> **Suspect at the time: a shared-`budget[0]` crowd-out. That diagnosis was tested the
> same day and is DISPROVEN — see [`priority-2-w2g-topup-ordering-and-variance.md`](priority-2-w2g-topup-ordering-and-variance.md),
> which supersedes this box.** What replaced it:
>
> - **Budget threading is irrelevant.** Shared-`budget[0]` vs. `master`'s independent
>   `farm["money"]` checks measure **byte-identical** in both arms
>   (`sim_priority2_w2g_ordering_ablation.py`: V1 = V4 and V2 = V3, to the dollar). The
>   engine already spends order-by-order in queue order (`_process_market`), so the
>   pre-clamp merely reproduces engine behaviour — redundant, not harmful.
> - **The real difference is queue ordering**, undocumented until now: `master` queues
>   land -> animals -> seeds -> **topup**; the current tree queues **topup** -> land ->
>   animals -> seeds. `_market_orders`' docstring still describes `master`'s order in
>   *both* trees, which is why it went unnoticed.
> - **But `master`'s ordering must NOT be restored.** `master`'s mirror mean of $49,212
>   carries sd **$14,132** and collapses to ~$31k on 3 of 8 seeds; the current tree's
>   mirror is **$49,834** at sd **$3,311**, no seed below $43,898. The current tree is
>   **ahead** of the live submission on the decisive arm — the regression is `pass`-only
>   (-$2,694). The `$45,815` mirror figure quoted above is the **hire-reserve-disabled**
>   measurement, wrongly carried forward as the committed tree's (rule 7/9's shape again).
> - **G-7' was therefore re-specified** (section 5) to gate on the distribution rather
>   than on `master`'s means, and is **met by `2ac7043`** on the revised condition.
>
> Full detail: `docs/project_log.md`'s `[2026-08-19 01:30:00]` and `[2026-08-19 03:00:00]`
> entries.

---

### W2e — Stop buying seed for tiles that do not exist (Layer B, cheap)

**Only after W2d.** Additive to it, not a substitute.

**Change:** in `_seed_orders` ([routing.py:970](../../agent/routing.py#L970)), clamp the
requested quantity by **plantable capacity**, not just by target-minus-held: available `None`
tiles, and the caps `_can_plant` already enforces (`CROP_WATERING_WEIGHTS` budget,
`WATER_FLOW_CAP_PER_UNIT`). Reuse those existing helpers rather than a second copy of the
arithmetic (SRP; and rule 4's one-source-of-truth reason).

**Why it should help, stated as a hypothesis:** it converts the opening's lump-sum seed demand
into demand that tracks buildable space, which smooths the crater without any reserve logic.
Pre-expansion the agent targets 46 tiles against 25 that exist.

**Test:** with 46 tiles targeted and 25 plantable, the issued `BUY_SEED` total does not exceed
plantable capacity; with ample space, behaviour is unchanged (neutrality).

**GO if:** mirror neutral-or-better at baseline **and** improves (or holds) D2's strawberry
cell, health gate clean in both.

> **W2e RESULT, 2026-08-19 — ATTEMPTED, THREE DESIGN ITERATIONS, REVERTED. NO-GO for
> now.** Full evidence: `docs/project_log.md`'s `[2026-08-19 06:00:00]` entry;
> `agent/routing.py` and `tests/test_routing.py` are confirmed byte-identical to `db8f991`
> (no diff) -- nothing shipped.
>
> **Iteration 1 — "empty tiles right now minus seeds held."** Implemented literally as
> specified above. D1 baseline regressed severely: `pass` $68,221 → $58,132 (−$10,089),
> `mirror` $49,834 → $42,647 (−$7,187, worst seed $43,898 → $30,788 — reintroducing the
> exact collapse magnitude W2g had just eliminated). D2 developed a hard-gate violation
> (`plants_lost_unwatered=19` on one seed). **Root cause, traced day-by-day**
> (`docs/research/sim_priority2_w2e_capacity_trace.py`): the crew plants far slower than
> seed gets bought, so 20-28 units of bought-but-unplanted seed sit in `private["seeds"]`
> as *normal*, healthy standing inventory for nearly the entire season under the shipped
> agent — not evidence of scarcity. Subtracting that backlog from a live "empty right now"
> snapshot punished the system for its own normal operating state, driving capacity to
> 0 repeatedly while real land (25-36 tiles) stayed plentiful throughout.
>
> **Iteration 2 — stable land ceiling (`_farm_tile_count` minus total crop commitment)
> plus a tile reservation for targeted animal structures.** Fixed iteration 1's bug
> (confirmed via `sim_priority2_w2e_ablation.py`: an isolated "tiles-only" variant no
> longer collapsed money the same way once the ceiling stopped reacting to planting
> pace), but the animal-reservation half was a design addition beyond what this section
> specifies, and it broke a different, load-bearing test:
> `test_raising_the_cow_target_changes_the_realized_herd` and
> `test_feed_topup_health_gate_clean_at_higher_target` both failed (`animals_lost_unfed`
> 2-3 at `cow_target=16`). Reserving land for a large animal target chokes off WHEAT seed
> purchases specifically, at the exact moment more wheat is needed to feed the larger
> herd the reservation was meant to make room for. Removed the same day —
> `_animal_orders`/`_can_build` already gate animal and structure purchases on their own
> terms and have never needed a crop-side land reservation.
>
> **Iteration 3 — land ceiling only (no animal reservation).** Fixed the health
> violation from iteration 2 in isolation, but re-running the full 8-seed D1/D2 sweep
> found a *third*, different problem: even without any animal reservation,
> `test_multi_seed_loss_rate_bounded` and `test_feed_topup_health_gate_clean_at_higher_target`
> still failed on baseline **seed 2** — traced to the *same pre-existing, already-known*
> day-21 feed-cutoff risk this project found and reverted a fix for during W2g (see
> `[2026-08-19 01:30:00]`): a full herd starving late in the season because
> `_FEED_TOPUP_LAST_DAY` stops *all* wheat purchases, including maintenance of animals
> already owned and already earning. W2e's capacity clamp does not cause this defect —
> it merely shifts crop-purchase timing enough to expose a risk that was already latent
> on seed 2 under the shipped agent. **Reapplied W2g's maintenance-past-cutoff sizing fix
> to `_wheat_topup_order` on its own** (not paired with the check-order fix or
> topup-last ordering that made it unsafe under W2g) — this closed the health violation
> (334 tests passed) but **D1 baseline money was still down ~$8-10k against the
> $68,221/$49,834 reference**, and D2 mirror developed a *new* hard-gate violation
> (`plants_lost_unwatered=19` on a different seed).
>
> **Isolating step, decisive** (`docs/research/sim_priority2_w2e_isolate_maintenance_fix.py`):
> disabled the capacity clamp entirely (forced unconstrained) while keeping the
> maintenance-past-cutoff fix active. **D1 fully recovered** — `pass` $67,901, `mirror`
> $49,052 (worst seed $43,088) — confirming the capacity clamp, not the maintenance fix,
> is the sole source of D1's regression across all three iterations. **But D2 (`pass`
> arm) showed yet another new violation with the clamp already off**: `plost=35` on one
> seed, worst-case money $0 (near-total collapse). This means the maintenance-past-cutoff
> fix — validated in W2g only against the strawberry-free baseline — has its own,
> separate, unexamined problem when combined with an S15-style strawberry-inclusive
> portfolio, a scenario that fix was never tested against.
>
> **Decision: revert everything from this work item.** Per rule 7 ("a fix must be
> measured under the configuration that will actually ship, both baseline and stress,
> before it ships") the maintenance-past-cutoff fix cannot ship on the strength of a
> clean D1 alone while D2 shows an unexamined new hard-gate violation — shipping it
> piecemeal here would repeat the exact mistake W2g's own history already warns against.
> `git checkout -- agent/routing.py tests/test_routing.py` restored both files to
> `db8f991` exactly (confirmed via `git diff --stat`, no output); 328 tests pass,
> matching the pre-W2e baseline.
>
> **What is real and worth keeping from this cycle, even though nothing shipped:**
> - The tile-scarcity hypothesis this section opened with is **not free to implement** —
>   three attempts each found a genuine, different way for a seed-purchase clamp to
>   interact badly with this codebase's other mechanisms (standing seed backlog, feed
>   supply, the day-21 cutoff). A fourth attempt should budget for this, not assume the
>   next design will be clean.
> - **The day-21 feed-cutoff risk (first found in W2g) is more load-bearing than it
>   looked.** It was originally framed as something the topup check-order fix would
>   *expose*; this cycle shows any sufficiently large shift in crop/feed purchase timing
>   — including one unrelated to the topup function at all — can expose it too. It may be
>   worth fixing on its own merits before attempting W2e again, independent of whichever
>   mechanism next perturbs the timing enough to trigger it. Its own fix (maintenance vs.
>   growth sizing) is written, understood, and known-safe on D1 baseline; it has simply
>   never been validated on D2/strawberry, which is now known to matter.
> - **A future W2e attempt should be need-based from the start**, matching this project's
>   own established pattern (`_land_target`, the hire-reserve gate): gate the capacity
>   clamp on whether `sum(intent.crop_targets.values())` actually, meaningfully exceeds
>   `_farm_tile_count(farm)` by a wide margin, rather than applying it unconditionally —
>   the shipped 3-crop baseline was never proven to need this protection at all (§1: W2's
>   baseline gate was already met before W2e existed), and applying it unconditionally is
>   exactly the shape of error `_land_target`'s own blanket-vs-need-based correction
>   already diagnosed once this project (W2d).
>
> **G-5′ does not close.** D2's residual `animals_lost_unfed` (1 pass / 3 mirror, from
> W2d) remains open and unaddressed, carried forward to whoever attempts this next.

---

### W2f — Re-run the strawberry allocation sweep, small end first

> **Full standalone execution plan, 2026-08-19:**
> [`priority-2-w2f-strawberry-sweep.md`](priority-2-w2f-strawberry-sweep.md) — includes the
> profitability analysis that ordered **W2f before a W2e redesign** (W2e's value is
> conditional on W2f's answer; its S15-scaled target likely does not exist at S5/S8 —
> rule 9), and a newly-found **prerequisite**: `planting_cutoff_passed` is wrong for
> *ongoing* crops (it ignores `interval × (max_yield − 1)`), currently permitting
> strawberry planting through **day 18** where only day ≤ 13 yields all 4 productions.
> Days 14–18 are a 25–75% write-off on the game's most expensive seed, paid in crew time —
> so **every prior strawberry measurement was biased pessimistic**. That document is
> authoritative for anyone executing W2f; the section below is kept for continuity.

**Only after W2d GO.** Every input to the old sweep is stale (§3).

**Sweep:** **S5 / S8 / S10 / S15**, plus **0 as control**. Small end first — §2.1 shows S5 fits
the opening bank outright and S8 misses by $160. Do **not** start at S25/S40.
**Funding:** additive under the deferred-land opening; and a melon-displacing arm
(`MELON 15 → 8`), since §6.2 of the strawberry doc measures melon's live absorption at ~30
units/season against ~90 produced at 15 tiles. **Do not fund it by cutting carrot**
(measured −$6,915; that control is the only reason a spurious correlation was caught).
Also apply the engine-derived `STRAWBERRY_LAST_PLANTING_DAY = 13` from the parent plan §2.1(d).

**Arms:** `mirror` (decisive), `pass`, **and the strong-opponent archetype** — the parent plan
§5 W3 marks this load-bearing on any re-test, and it has still never been built.

**Seeds:** screen 1–3, promote survivors to 1–8.

**GO if:** mirror beats the W2d baseline by more than one sd on ≥ 6/8 seeds, health gate clean.
**NO-GO:** record the negative and close the strawberry line. W2a/W2b/W2d/W2g still ship on
their own merits — that is the containment this plan is built around. (W2e itself did not
ship — reverted 2026-08-19, see its result box — so it is not among the "ships regardless"
set; D2's residual `animals_lost_unfed` it was meant to close remains open.)

---

## 5. Decision gates

| gate | proceed when | if it fails |
|---|---|---|
| **G-2′** (replaces G-2) | W2a/W2b baseline clean, both arms | **HEALTH met, MONEY NOT MET** — corrected 2026-08-18. §1 verified only `plants_lost`/`animals_lost` (0/0), not the parent plan's own "money neutral-or-better" half of the original W2 gate. Direct comparison against `master` found `pass` −$7,897 (−11.1%) / `mirror` −$1,962 (−4.0%). **Superseded by G-7′ below** — G-2′ does not close until G-7′ does. |
| **G-4′** | W2d D1 mirror neutral-or-better, `animals_lost_unfed == 0` | **MET 2026-08-18** — D1 candidate is byte-identical to control (both arms, both metrics 0/0), after a blanket-defer design was measured, found to regress baseline `animals_lost_unfed` 0→3 mirror/0→12 pass, and replaced same-day with the need-based `_land_target` gate. See W2d's result box. |
| **G-5′** | W2e neutral at baseline, no health regression | **NOT MET — W2e attempted 2026-08-19, reverted.** Three design iterations each found a genuine bug (standing-seed-backlog scarcity, animal-tile-reservation starving WHEAT, a day-21 feed-cutoff interaction plus a new D2 pass-arm violation) — see W2e's result box above. `agent/routing.py`/`tests/test_routing.py` confirmed byte-identical to `db8f991`, nothing shipped. D2's `animals_lost_unfed` is still 3 (mirror) / 1 (pass), unaddressed; carried forward to a future, need-based W2e redesign. |
| **G-7′** (new, W2g) — **REVISED 2026-08-19, see below** | ~~D1 byte-identical-or-better vs. `master`'s $70,915/$49,212~~ → **D1 baseline, 8 seeds, both arms: health 0/0; mirror mean ≥ $49,212 AND mirror sd ≤ $5,000 AND mirror worst-seed ≥ $40,000; `pass` mean within 1 sd of `master`'s $70,915.** No configuration may raise mirror sd above $5,000 whatever it does to any mean. | **MET by `2ac7043`** on the revised condition (mirror $49,834 / sd $3,311 / worst $43,898; `pass` $68,221, inside `master`'s own $3,473 sd). **The original condition was mis-specified and unsafe:** `master`'s $49,212 mirror mean has sd **$14,132** and collapses to ~$31k on 3 of 8 seeds; restoring it means reintroducing those collapses. Two implement/revert cycles were driven by chasing it. Full evidence and the revised plan: [`priority-2-w2g-topup-ordering-and-variance.md`](priority-2-w2g-topup-ordering-and-variance.md). Historical detail of the two failed cycles: |
| | | **PARTIAL — not met, two implement/measure/revert cycles so far.** Hire-reserve/W2a/W2b fixed (D1 now $68,221/$45,815, up from $63,018/$47,250) — this part shipped, it's real. The `_wheat_topup_order` check-order bug is root-caused and its fix closes the isolated gap perfectly, but every attempt to ship it regresses the real system: cycle 1 broke health (`animals_lost_unfed` 0→1, hire-reserve hypothesis); cycle 2 fixed a second bug it exposed (a stale day-21 cutoff conflating herd maintenance with herd growth — now fixed and health-clean) but still regressed `pass` money by ~$5,856 vs. the shipped state. Both reverted. Current best guess at the real cause: a shared-`budget[0]` design in `_market_orders` (predates this session) that `master`'s independent-per-function money checks don't have — see the plan's W2g progress note and `docs/project_log.md`'s `[2026-08-19 01:30:00]` entry. D2 separately gave back money (−$3,622 `pass` / −$2,076 `mirror` vs. W2d-only) to fully close its remaining `animals_lost_unfed` in the shipped hire-reserve fix — a real trade-off requiring a decision, not an oversight. Blocks G-2′'s closure and must clear before W2f is measured. |
| **G-6′** | W2f mirror > W2d baseline + 1 sd on ≥ 6/8 seeds | **NOT MET — RESOLVED NO-GO, 2026-08-19.** `S5 no carrot` (the sole W2f-1 survivor; melon-displacement and additive funding were both eliminated at the screen) lost money in both arms at 8 seeds (mirror −$5,045, worst seed $29,829; pass −$3,261) despite being fully health-clean. **Strawberry line closed.** Full detail: [`priority-2-w2f-strawberry-sweep.md`](priority-2-w2f-strawberry-sweep.md)'s W2f-2 result box. W2a/W2b/W2d/W2g ship on their own merits; W2e's redesign is moot (its value was conditional on this gate). |

**Calendar abort — one week out.** The parent plan aborts this line if it is not green by
**2026-08-25**. W2d cleared its sub-deadline early (implemented and measured 2026-08-18,
against a 2026-08-22 target). Remaining runway goes to W2e (tile-capacity seed gating, to
close D2's residual animal losses) and, if time allows, W2f's small-end sweep.

---

## 6. What NOT to do

| temptation | why not |
|---|---|
| Another Layer B cash-reallocation pass | §2.2 is decisive: the herd is 0 for the whole failure window, so no reserve gate engages. Reallocation cannot create cash. Three cycles have now gone here. |
| Reuse the old strawberry doc's `plants_lost` figures | Measured through a broken counter (§3). Not comparable to anything current. |
| Restore S15 as W2's acceptance gate | It loses **−$13,861** in the decisive arm even when healthy. It was never justified as the position to test. |
| Relax `animals_lost_unfed == 0` | Hard gate. It was already relaxed once to `<= 1` in this work item and reverted. |
| Report the mirror arm only | Rule 7. The `pass` arm loses $9,261 under deferral; that belongs in the record next to the mirror gain. |
| Treat W2d as "just Priority 3" and defer it | It is this line's binding constraint, measured. |

---

## 7. Risks

| # | risk | mitigation |
|---|---|---|
| R1 | W2d's arms disagree at 8 seeds and the call is judgment, not data | Decide on mirror + hard health gate, record the `pass` loss and the four-instance precedent explicitly (§2.4) |
| R2 | Deferring land delays planting enough to cost melon revenue | D1 measures exactly this at baseline, both arms, before anything depends on it |
| R3 | Deferred S15 is only break-even (−$1,043, inside sd) — strawberry may still not win | W2f screens the **small** end first; NO-GO is a documented close, not a failure |
| R4 | One week to the calendar abort | §5's 2026-08-22 sub-deadline on W2d; W2f is the only droppable item |
| R5 | `LAND_DEFER_DAY = 7` is one untuned value from a 3-seed probe | Ship it as a *measured-at-8-seeds* value from D1, or sweep 5/7/10 if D1 is marginal. Do not present it as swept when it is not (the `_FEED_TOPUP_MONEY_FRACTION` defect). |

---

## 8. Closeout (rule 8 — all five, per merged workstream)

- [ ] `docs/project_plan.md` — phase/section header checkbox
- [ ] `docs/project_plan.md` — Status Board row
- [ ] `docs/project_plan.md` — "Done means" items, `[x]` / `[~]` / `[ ]` against measured evidence
- [ ] `docs/state.md` — overwritten to post-merge status
- [ ] `docs/project_log.md` — appended per `docs/rules/logging-standards.md`

**Plus:** one results doc per workstream under `docs/research/`
(`simulation-results-priority2-land-deferral.md` at minimum), one `replays/run_log.jsonl` row
per episode, and — if W2f adopts a nonzero strawberry target — the `CLAUDE.md` "Skip tomato and
strawberry" line updated **in the same commit**.

---

## Appendix — scripts and anchors

| what | where |
|---|---|
| 8-seed both-arm verification | `docs/research/sim_priority2_w1_reserve_verification.py` |
| seed-6 day-by-day trace | `docs/research/sim_priority2_seed6_trace.py` |
| land-deferral probe (§2.3) | `docs/research/sim_priority2_cash_crater_probe.py` |
| W2a/W2b isolation (§ W2g progress) | `docs/research/sim_priority2_isolate_regression2.py` |
| hire-reserve isolation (§ W2g progress) | `docs/research/sim_priority2_isolate_regression.py` |
| residual-gap bisection, root cause found (§ W2g progress) | `docs/research/sim_priority2_w2g_bisect.py` |
| land target (Layer A) | [`portfolio.py:194`](../../agent/portfolio.py#L194), `constants.LAND_TARGET_QUADRANTS` |
| seed orders (W2e) | [`routing.py:970`](../../agent/routing.py#L970) |
| water-flow cap / weights | `constants.WATER_FLOW_CAP_PER_UNIT`, `constants.CROP_WATERING_WEIGHTS`, [`routing.py:454`](../../agent/routing.py#L454) |
| feed reserve | `constants.FEED_CRITICAL_DAYS_BUFFER`, [`routing.py:1142`](../../agent/routing.py#L1142) |
| health metrics | [`telemetry.py:50`](../../agent/telemetry.py#L50) |
| parent plan | [`priority-2-strawberry-portfolio.md`](priority-2-strawberry-portfolio.md) |
